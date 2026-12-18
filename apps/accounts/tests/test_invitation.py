from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User


class TemporaryInvitationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="professional@example.com",
            email="professional@example.com",
            password="StrongPassword123!",
            role=Role.PROFESSIONAL,
            is_active=True,
        )
        self.url = reverse("accounts:temporary_invitation")

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(self.url)

        self.assertRedirects(response, f"{reverse('accounts:login')}?next={self.url}")

    def test_form_displays_role_choices(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url, HTTP_ACCEPT_LANGUAGE="fr")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="role"')
        self.assertContains(response, "Étudiant")
        self.assertContains(response, "Institution")
        self.assertContains(response, "Professionnel")

    def test_form_generates_student_registration_link(self):
        self.client.force_login(self.user)

        response = self.client.post(
            self.url,
            {"email": "student@example.com", "role": Role.STUDENT},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "/accounts/register/student/")

    def test_form_generates_institution_registration_link(self):
        self.client.force_login(self.user)

        response = self.client.post(
            self.url,
            {"email": "university@example.com", "role": Role.UNIVERSITY},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "/accounts/register/university/")

    def test_form_rejects_unknown_role(self):
        self.client.force_login(self.user)

        response = self.client.post(
            self.url,
            {"email": "user@example.com", "role": "unknown"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Select a valid choice")
