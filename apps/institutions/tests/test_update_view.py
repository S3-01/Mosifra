from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import Role, University

from .helpers import PASSWORD, TEST_TEMPLATES, create_institution, create_user

VALID_DATA = {
    'name': 'Renamed University',
    'website': 'https://renamed-university.org',
    'country': 'BE',
    'city': 'Brussels',
    'address': '2 New Street',
}


@override_settings(TEMPLATES=TEST_TEMPLATES)
class InstitutionUpdateViewTests(TestCase):
    def setUp(self):
        self.manager = create_user('manager@test.com', Role.UNIVERSITY)
        self.institution = create_institution('Test University', self.manager)
        self.url = reverse('institutions:edit', args=[self.institution.pk])

    def login(self, email, role):
        create_user(email, role)
        self.client.login(username=email, password=PASSWORD)

    def assertInstitutionUpdated(self, response):
        self.assertRedirects(
            response,
            reverse('institutions:detail', args=[self.institution.pk]),
            fetch_redirect_response=False,
        )
        self.institution.refresh_from_db()
        self.assertEqual(self.institution.name, 'Renamed University')
        self.assertEqual(self.institution.website, 'https://renamed-university.org')
        self.assertEqual(self.institution.country, 'BE')
        self.assertEqual(self.institution.city, 'Brussels')
        self.assertEqual(self.institution.address, '2 New Street')

    def assertInstitutionUnchanged(self):
        self.institution.refresh_from_db()
        self.assertEqual(self.institution.name, 'Test University')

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
        self.assertEqual(response.context['form'].instance, self.institution)

    def test_manager_gets_the_form_of_their_own_institution(self):
        self.client.login(username='manager@test.com', password=PASSWORD)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['form'].instance, self.institution)

    def test_manager_cannot_edit_another_institution(self):
        other_manager = create_user('other@test.com', Role.UNIVERSITY)
        other_institution = create_institution('Other University', other_manager)
        self.client.login(username='manager@test.com', password=PASSWORD)

        response = self.client.post(
            reverse('institutions:edit', args=[other_institution.pk]),
            VALID_DATA,
        )

        self.assertEqual(response.status_code, 403)
        other_institution.refresh_from_db()
        self.assertEqual(other_institution.name, 'Other University')

    def test_student_cannot_post_the_form(self):
        self.login('student@test.com', Role.STUDENT)

        response = self.client.post(self.url, VALID_DATA)

        self.assertEqual(response.status_code, 403)
        self.assertInstitutionUnchanged()

    def test_professional_is_forbidden(self):
        self.login('professional@test.com', Role.PROFESSIONAL)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_unknown_institution_returns_404(self):
        self.login('citef@test.com', Role.CITEF)

        response = self.client.get(reverse('institutions:edit', args=[9999]))

        self.assertEqual(response.status_code, 404)

    def test_citef_updates_the_institution(self):
        self.login('citef@test.com', Role.CITEF)

        response = self.client.post(self.url, VALID_DATA)

        self.assertInstitutionUpdated(response)

    def test_manager_updates_their_own_institution(self):
        self.client.login(username='manager@test.com', password=PASSWORD)

        response = self.client.post(self.url, VALID_DATA)

        self.assertInstitutionUpdated(response)

    def test_university_profile_is_updated_with_the_institution(self):
        university = University.objects.create(
            user=self.manager,
            organisation_name='Test University',
            country='FR',
            city='Paris',
        )
        self.login('citef@test.com', Role.CITEF)

        self.client.post(self.url, VALID_DATA)

        university.refresh_from_db()
        self.assertEqual(university.organisation_name, 'Renamed University')
        self.assertEqual(university.country, 'BE')
        self.assertEqual(university.city, 'Brussels')
        self.assertEqual(university.website, 'https://renamed-university.org')

    def test_manager_field_is_ignored(self):
        other_manager = create_user('other@test.com', Role.UNIVERSITY)
        self.login('citef@test.com', Role.CITEF)

        self.client.post(self.url, {**VALID_DATA, 'manager': other_manager.pk})

        self.institution.refresh_from_db()
        self.assertEqual(self.institution.manager, self.manager)

    def test_invalid_data_is_refused(self):
        self.login('citef@test.com', Role.CITEF)

        response = self.client.post(self.url, {
            **VALID_DATA,
            'name': '',
            'website': 'not-a-url',
            'country': 'XX',
        })

        self.assertEqual(response.status_code, 200)
        errors = response.context['form'].errors
        self.assertIn('name', errors)
        self.assertIn('website', errors)
        self.assertIn('country', errors)
        self.assertInstitutionUnchanged()

    def test_name_longer_than_200_characters_is_refused(self):
        self.login('citef@test.com', Role.CITEF)

        response = self.client.post(self.url, {**VALID_DATA, 'name': 'x' * 201})

        self.assertEqual(response.status_code, 200)
        self.assertIn('name', response.context['form'].errors)
        self.assertInstitutionUnchanged()
