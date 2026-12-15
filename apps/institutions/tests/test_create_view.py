from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import Role, University, User
from apps.institutions.models import Institution
from apps.institutions.services.manager_activation_service import ManagerActivationService

from .helpers import PASSWORD, TEST_TEMPLATES, create_user

VALID_DATA = {
    'organisation_name': 'New University',
    'website': 'https://new-university.org',
    'country': 'FR',
    'city': 'Lyon',
    'address': '10 University Road',
    'first_name': 'Jane',
    'last_name': 'Doe',
    'email': 'jane.doe@new-university.org',
}


@override_settings(TEMPLATES=TEST_TEMPLATES)
class InstitutionCreateViewTests(TestCase):
    def setUp(self):
        self.url = reverse('institutions:create')

    def login(self, email, role):
        create_user(email, role)
        self.client.login(username=email, password=PASSWORD)

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(self.url)

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={self.url}",
            fetch_redirect_response=False,
        )

    def test_citef_gets_the_form(self):
        self.login('citef@test.com', Role.CITEF)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_university_manager_is_forbidden(self):
        self.login('manager@test.com', Role.UNIVERSITY)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_student_cannot_post_the_form(self):
        self.login('student@test.com', Role.STUDENT)

        response = self.client.post(self.url, VALID_DATA)

        self.assertEqual(response.status_code, 403)
        self.assertFalse(Institution.objects.exists())

    def test_citef_creates_the_institution_and_its_manager(self):
        self.login('citef@test.com', Role.CITEF)

        response = self.client.post(self.url, VALID_DATA)

        institution = Institution.objects.get()
        self.assertRedirects(
            response,
            reverse('institutions:detail', args=[institution.pk]),
            fetch_redirect_response=False,
        )
        self.assertEqual(institution.name, 'New University')
        self.assertEqual(institution.website, 'https://new-university.org')
        self.assertEqual(institution.country, 'FR')
        self.assertEqual(institution.city, 'Lyon')
        self.assertEqual(institution.address, '10 University Road')

        manager = institution.manager
        self.assertEqual(manager.email, 'jane.doe@new-university.org')
        self.assertEqual(manager.role, Role.UNIVERSITY)
        self.assertEqual(manager.first_name, 'Jane')
        self.assertEqual(manager.last_name, 'Doe')
        self.assertFalse(manager.is_active)
        self.assertFalse(manager.has_usable_password())

        university = University.objects.get(user=manager)
        self.assertEqual(university.organisation_name, 'New University')
        self.assertEqual(university.city, 'Lyon')

    def test_manager_receives_the_activation_email(self):
        self.login('citef@test.com', Role.CITEF)

        self.client.post(self.url, VALID_DATA)

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['jane.doe@new-university.org'])
        self.assertEqual(mail.outbox[0].subject, ManagerActivationService.EMAIL_SUBJECT)

    def test_existing_email_is_refused(self):
        self.login('citef@test.com', Role.CITEF)
        create_user('jane.doe@new-university.org', Role.STUDENT)

        response = self.client.post(self.url, VALID_DATA)

        self.assertEqual(response.status_code, 200)
        self.assertIn('email', response.context['form'].errors)
        self.assertFalse(Institution.objects.exists())

    def test_missing_fields_are_refused(self):
        self.login('citef@test.com', Role.CITEF)

        response = self.client.post(self.url, {'organisation_name': 'New University'})

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Institution.objects.exists())
        self.assertFalse(User.objects.filter(email='jane.doe@new-university.org').exists())