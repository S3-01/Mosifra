from django.test import SimpleTestCase
from django.utils.translation import override

from apps.accounts.forms.invitation import TemporaryInvitationForm
from apps.accounts.forms.profile import ProfileEditForm
from apps.accounts.forms.registration import (
    ProfessionalRegistrationForm,
    StudentRegistrationForm,
    UniversityRegistrationForm,
)

from .helpers import ORGANISATION_DATA, PASSWORD

ORGANISATION_FORMS = (UniversityRegistrationForm, ProfessionalRegistrationForm)


def user_data(**overrides):
    return {
        'first_name': 'Test',
        'last_name': 'User',
        'password': PASSWORD,
        'password_confirmation': PASSWORD,
        **overrides,
    }


def organisation_data(**overrides):
    return user_data(**{**ORGANISATION_DATA, **overrides})


class BaseRegistrationFormTests(SimpleTestCase):
    def test_valid_student_form(self):
        form = StudentRegistrationForm(data=user_data())
        self.assertTrue(form.is_valid(), form.errors)

    def test_first_name_is_required(self):
        """CARD-ACC-06 — Prénom obligatoire."""
        form = StudentRegistrationForm(data=user_data(first_name=''))

        self.assertFalse(form.is_valid())
        self.assertIn('first_name', form.errors)
        self.assertEqual(form.errors['first_name'].as_data()[0].code, 'required')

    def test_last_name_is_required(self):
        """CARD-ACC-07 — Nom obligatoire."""
        form = StudentRegistrationForm(data=user_data(last_name=''))

        self.assertFalse(form.is_valid())
        self.assertIn('last_name', form.errors)
        self.assertEqual(form.errors['last_name'].as_data()[0].code, 'required')

    def test_password_confirmation_must_match(self):
        """CARD-ACC-08 — Confirmation du mot de passe incorrecte."""
        form = StudentRegistrationForm(data=user_data(password_confirmation=PASSWORD + '-different'))

        self.assertFalse(form.is_valid())
        self.assertIn('password_confirmation', form.errors)
        self.assertNotIn('password', form.errors)

    def test_password_must_respect_configured_validators(self):
        """CARD-ACC-09 — Mot de passe non conforme (trop court / uniquement numérique)."""
        weak = '123'
        form = StudentRegistrationForm(data=user_data(password=weak, password_confirmation=weak))

        self.assertFalse(form.is_valid())
        self.assertIn('password', form.errors)


class OrganisationRegistrationFormTests(SimpleTestCase):
    def test_valid_organisation_forms(self):
        for form_class in ORGANISATION_FORMS:
            with self.subTest(form=form_class.__name__):
                form = form_class(data=organisation_data())
                self.assertTrue(form.is_valid(), form.errors)

    def test_organisation_name_is_limited_to_200_characters(self):
        """CARD-ACC-10 — Nom d'organisation trop long."""
        for form_class in ORGANISATION_FORMS:
            with self.subTest(form=form_class.__name__):
                form = form_class(data=organisation_data(organisation_name='a' * 201))

                self.assertFalse(form.is_valid())
                self.assertIn('organisation_name', form.errors)
                self.assertEqual(form.errors['organisation_name'].as_data()[0].code, 'max_length')

    def test_country_must_be_valid(self):
        """CARD-ACC-11 — Pays invalide."""
        for form_class in ORGANISATION_FORMS:
            with self.subTest(form=form_class.__name__):
                form = form_class(data=organisation_data(country='not-a-country'))

                self.assertFalse(form.is_valid())
                self.assertIn('country', form.errors)

    def test_website_must_be_a_valid_url(self):
        """CARD-ACC-12 — URL invalide."""
        for form_class in ORGANISATION_FORMS:
            with self.subTest(form=form_class.__name__):
                form = form_class(data=organisation_data(website='not a url'))

                self.assertFalse(form.is_valid())
                self.assertIn('website', form.errors)

    def test_website_is_optional(self):
        """CARD-ACC-13 — Site web facultatif."""
        for form_class in ORGANISATION_FORMS:
            with self.subTest(form=form_class.__name__):
                form = form_class(data=organisation_data(website=''))

                self.assertTrue(form.is_valid(), form.errors)
                self.assertEqual(form.cleaned_data['website'], '')

    def test_name_country_and_city_are_required(self):
        """CARD-ACC-14 — Champs obligatoires d'une organisation."""
        for form_class in ORGANISATION_FORMS:
            for missing in ('organisation_name', 'country', 'city'):
                with self.subTest(form=form_class.__name__, missing=missing):
                    form = form_class(data=organisation_data(**{missing: ''}))

                    self.assertFalse(form.is_valid())
                    self.assertEqual(set(form.errors), {missing})

    def test_all_required_fields_missing_are_reported_together(self):
        """CARD-ACC-14 — plusieurs champs vides en même temps."""
        for form_class in ORGANISATION_FORMS:
            with self.subTest(form=form_class.__name__):
                form = form_class(
                    data=organisation_data(organisation_name='', country='', city='')
                )

                self.assertFalse(form.is_valid())
                self.assertEqual(set(form.errors), {'organisation_name', 'country', 'city'})


class TemporaryInvitationFormTranslationTests(SimpleTestCase):
    def test_labels_and_roles_are_translated_to_french(self):
        with override('fr'):
            form = TemporaryInvitationForm()

            self.assertEqual(str(form.fields['email'].label), 'Adresse e-mail')
            self.assertEqual(str(form.fields['role'].label), 'Rôle')
            self.assertEqual(
                [str(label) for _, label in form.fields['role'].choices],
                ['Étudiant', 'Institution', 'Professionnel'],
            )


class ProfileEditFormTranslationTests(SimpleTestCase):
    def test_profile_field_labels_are_translated_to_french(self):
        with override('fr'):
            labels = ProfileEditForm.base_fields

            self.assertEqual(str(labels['first_name'].label), 'Prénom')
            self.assertEqual(str(labels['last_name'].label), 'Nom')
            self.assertEqual(
                str(labels['organisation_name'].label),
                'Nom de l’organisation',
            )
            self.assertEqual(str(labels['country'].label), 'Pays')
            self.assertEqual(str(labels['city'].label), 'Ville')
            self.assertEqual(str(labels['website'].label), 'Site web')
