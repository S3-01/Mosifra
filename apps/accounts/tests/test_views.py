from django.core import mail, signing
from django.test import TestCase
from django.urls import reverse

from apps.accounts.forms.registration import (
    ProfessionalRegistrationForm,
    StudentRegistrationForm,
    UniversityRegistrationForm,
)
from apps.accounts.models import Professional, Role, Student, University, User
from apps.accounts.services.email_verification_service import EmailVerificationService
from apps.accounts.services.invitation_service import InvitationService

from .helpers import (ORGANISATION_DATA, PASSWORD, create_cohort, create_cohort_student, create_user, token_created_in_the_past)

EMAIL = 'invited@test.com'

REGISTRATIONS = {
    Role.STUDENT: ('accounts:register_student', StudentRegistrationForm, Student, {}),
    Role.UNIVERSITY: ('accounts:register_university', UniversityRegistrationForm, University, ORGANISATION_DATA),
    Role.PROFESSIONAL: ('accounts:register_professional', ProfessionalRegistrationForm, Professional, ORGANISATION_DATA),
}


def registration_url(role, token=None, email=EMAIL):
    token = token or InvitationService.build_token(email, role)
    return reverse(REGISTRATIONS[role][0], args=[token])


def valid_post_data(role, **overrides):
    return {
        'first_name': 'Test',
        'last_name': 'User',
        'password': PASSWORD,
        'password_confirmation': PASSWORD,
        **REGISTRATIONS[role][3],
        **overrides,
    }


class RegistrationAccessTests(TestCase):
    def test_invalid_token_returns_404(self):
        """CARD-ACC-31 — Accès à une inscription sans token valide."""
        for role in REGISTRATIONS:
            with self.subTest(role=role):
                response = self.client.get(registration_url(role, token='no-valid-token'))
                self.assertEqual(response.status_code, 404)

    def test_expired_invitation_returns_404(self):
        """CARD-ACC-32 — Accès avec un token d'invitation expiré."""
        for role in REGISTRATIONS:
            with self.subTest(role=role):
                with token_created_in_the_past(InvitationService.MAX_AGE_SECONDS + 1):
                    token = InvitationService.build_token(EMAIL, role)

                response = self.client.get(registration_url(role, token=token))
                self.assertEqual(response.status_code, 404)

    def test_token_for_another_role_returns_404(self):
        """CARD-ACC-18 / CARD-ACC-33 — Invitation d'un autre rôle."""
        cases = (
            (Role.STUDENT, Role.UNIVERSITY),
            (Role.UNIVERSITY, Role.PROFESSIONAL),
            (Role.PROFESSIONAL, Role.UNIVERSITY),
        )
        for invited_role, visited_role in cases:
            with self.subTest(invited=invited_role, visited=visited_role):
                token = InvitationService.build_token(EMAIL, invited_role)

                response = self.client.get(registration_url(visited_role, token=token))
                self.assertEqual(response.status_code, 404)

    def test_already_registered_email_returns_404(self):
        """CARD-ACC-34 — Inscription avec une adresse email déjà enregistrée."""
        create_user(EMAIL)

        for role in REGISTRATIONS:
            with self.subTest(role=role):
                response = self.client.get(registration_url(role))
                self.assertEqual(response.status_code, 404)


class RegistrationFormViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cohort = create_cohort()
        create_cohort_student(EMAIL, cohort)
        create_cohort_student(f'{Role.STUDENT}@test.com', cohort)

    def test_get_displays_form_with_invited_email(self):
        """CARD-ACC-35 — Affichage du formulaire d'inscription."""
        for role, (_, form_class, _, _) in REGISTRATIONS.items():
            with self.subTest(role=role):
                response = self.client.get(registration_url(role))

                self.assertEqual(response.status_code, 200)
                self.assertIsInstance(response.context['form'], form_class)
                self.assertEqual(response.context['email'], EMAIL)
                self.assertContains(response, EMAIL)

    def test_post_with_invalid_data_redisplays_form(self):
        """CARD-ACC-36 — Inscription avec des données invalides."""
        for role, (_, _, profile_model, _) in REGISTRATIONS.items():
            with self.subTest(role=role):
                data = valid_post_data(role, first_name='', password_confirmation='different')

                response = self.client.post(registration_url(role), data)

                self.assertEqual(response.status_code, 200)
                form = response.context['form']
                self.assertIn('first_name', form.errors)
                self.assertIn('password_confirmation', form.errors)
                self.assertFalse(User.objects.filter(email=EMAIL).exists())
                self.assertFalse(profile_model.objects.filter(user__email=EMAIL).exists())
                self.assertEqual(len(mail.outbox), 0)

    def test_post_with_valid_data_registers_user(self):
        """CARD-ACC-37 — Inscription réussie depuis une invitation."""
        for role, (_, _, profile_model, _) in REGISTRATIONS.items():
            with self.subTest(role=role):
                mail.outbox.clear()
                email = f'{role}@test.com'

                response = self.client.post(
                    registration_url(role, email=email), valid_post_data(role)
                )

                self.assertRedirects(response, reverse('accounts:verify_email'))
                user = User.objects.get(email=email)
                self.assertEqual(user.role, role)
                self.assertFalse(user.is_active)
                self.assertTrue(profile_model.objects.filter(user=user).exists())
                self.assertEqual(len(mail.outbox), 1)
                self.assertEqual(mail.outbox[0].to, [email])
                self.assertEqual(
                    mail.outbox[0].subject, EmailVerificationService.EMAIL_SUBJECT
                )


class EmailVerificationViewTests(TestCase):
    def test_verify_email_page(self):
        """CARD-ACC-38 — Accès à la page de vérification email."""
        response = self.client.get(reverse('accounts:verify_email'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'accounts/verify_email.html')

    def test_confirm_email_with_invalid_token_returns_404(self):
        """CARD-ACC-39 — Confirmation email depuis un lien invalide."""
        response = self.client.get(reverse('accounts:confirm_email', args=['invalid-token']))

        self.assertEqual(response.status_code, 404)

    def test_confirm_email_with_valid_token_activates_user(self):
        """CARD-ACC-40 — Confirmation email réussie depuis un lien."""
        user = create_user('inactive@test.com', is_active=False)
        token = signing.dumps(str(user.pk), salt=EmailVerificationService.SALT)

        response = self.client.get(reverse('accounts:confirm_email', args=[token]))

        self.assertRedirects(
            response, reverse('accounts:login'), fetch_redirect_response=False
        )
        user.refresh_from_db()
        self.assertTrue(user.is_active)

