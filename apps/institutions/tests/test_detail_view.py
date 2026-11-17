from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import Role

from .helpers import PASSWORD, TEST_TEMPLATES, create_institution, create_user


@override_settings(TEMPLATES=TEST_TEMPLATES)
class InstitutionDetailViewTests(TestCase):
    def setUp(self):
        self.manager = create_user('manager@test.com', Role.UNIVERSITY)
        self.institution = create_institution('Test University', self.manager)
        self.url = reverse('institutions:detail', args=[self.institution.pk])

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

    def test_citef_sees_the_institution(self):
        self.login('citef@test.com', Role.CITEF)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['institution'], self.institution)
        self.assertContains(response, 'Test University')

    def test_manager_sees_their_own_institution(self):
        self.client.login(username='manager@test.com', password=PASSWORD)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['institution'], self.institution)

    def test_manager_cannot_see_another_institution(self):
        other_manager = create_user('other@test.com', Role.UNIVERSITY)
        other_institution = create_institution('Other University', other_manager)
        self.client.login(username='manager@test.com', password=PASSWORD)

        response = self.client.get(reverse('institutions:detail', args=[other_institution.pk]))

        self.assertEqual(response.status_code, 403)

    def test_student_is_forbidden(self):
        self.login('student@test.com', Role.STUDENT)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_professional_is_forbidden(self):
        self.login('professional@test.com', Role.PROFESSIONAL)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_unknown_institution_returns_404(self):
        self.login('citef@test.com', Role.CITEF)

        response = self.client.get(reverse('institutions:detail', args=[9999]))

        self.assertEqual(response.status_code, 404)
