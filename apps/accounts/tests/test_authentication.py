from django.template import response
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User


class AuthenticationTests(TestCase):
    def setUp(self):
        self.email = "student@example.com"
        self.password = "StrongPassword123!"
        self.user = User.objects.create_user(
            username=self.email,
            email=self.email,
            password=self.password,
            role=Role.STUDENT,
            is_active=True,
            is_email_verified=True,
        )

    def test_login_with_valid_credentials_redirects_to_home(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": self.email, "password": self.password},
        )

        self.assertRedirects(response, reverse("accounts:home"))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_login_with_invalid_password_stays_on_login_page(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": self.email, "password": "WrongPassword123!"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertContains(response, "Please enter a correct")

    def test_remember_me_sets_a_two_day_session(self):
        response = self.client.post(
            reverse("accounts:login"),
            {
                "username": self.email,
                "password": self.password,
                "remember_me": "on",
            },
        )

        self.assertRedirects(response, reverse("accounts:home"))
        self.assertEqual(self.client.session.get_expiry_age(), 60 * 60 * 24 * 2)

    def test_logout_ends_the_session(self):
        self.client.login(username=self.email, password=self.password)

        response = self.client.post(reverse("accounts:logout"))

        self.assertRedirects(response, reverse("home"))
        home_response = self.client.get(reverse("accounts:home"))
        self.assertRedirects(
            home_response,
            f"{reverse('accounts:login')}?next={reverse('accounts:home')}",
        )