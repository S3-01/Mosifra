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

    def login_url(self):
        return reverse("accounts:login")

    def logout_url(self):
        return reverse("accounts:logout")

    def home_url(self):
        return reverse("accounts:home")

    def login_payload(self, **overrides):
        payload = {
            "username": self.email,
            "password": self.password,
        }
        payload.update(overrides)
        return payload

    def test_login_page_is_available_with_expected_form(self):
        response = self.client.get(self.login_url())

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/login.html")
        self.assertContains(response, 'name="username"')
        self.assertContains(response, 'name="password"')
        self.assertContains(response, 'name="remember_me"')
        self.assertContains(response, 'name="language"')
        self.assertContains(response, "csrfmiddlewaretoken")

    def test_login_form_uses_requested_language_for_labels(self):
        response = self.client.get(self.login_url(), HTTP_ACCEPT_LANGUAGE="fr")

        self.assertContains(response, "Adresse e-mail")
        self.assertContains(response, "Se souvenir de moi")

    def test_login_with_valid_credentials_redirects_to_home(self):
        response = self.client.post(
            self.login_url(),
            self.login_payload(),
        )

        self.assertRedirects(response, self.home_url())
        self.assertTrue(response.wsgi_request.user.is_authenticated)
        self.assertEqual(response.wsgi_request.user, self.user)

    def test_login_with_invalid_password_stays_on_login_page(self):
        response = self.client.post(
            self.login_url(),
            self.login_payload(password="WrongPassword123!"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/login.html")
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertContains(response, "Please enter a correct")

    def test_login_with_unknown_email_stays_on_login_page(self):
        response = self.client.post(
            self.login_url(),
            self.login_payload(username="unknown@example.com"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertContains(response, "Please enter a correct")

    def test_login_with_invalid_email_format_stays_on_login_page(self):
        response = self.client.post(
            self.login_url(),
            self.login_payload(username="not-an-email"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertContains(response, "Enter a valid email address")

    def test_login_without_credentials_stays_on_login_page(self):
        response = self.client.post(self.login_url(), {})

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertContains(response, "This field is required")

    def test_login_with_inactive_user_is_rejected(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])

        response = self.client.post(
            self.login_url(),
            self.login_payload(),
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertContains(response, "Please enter a correct")

    def test_login_redirects_to_safe_next_url(self):
        next_url = self.home_url()
        response = self.client.post(
            f"{self.login_url()}?next={next_url}",
            self.login_payload(),
        )

        self.assertRedirects(response, next_url)

    def test_login_ignores_external_next_url(self):
        response = self.client.post(
            f"{self.login_url()}?next=https://example.com/",
            self.login_payload(),
        )

        self.assertRedirects(response, self.home_url())

    def test_authenticated_user_is_redirected_from_login_page(self):
        self.client.force_login(self.user)

        response = self.client.get(self.login_url())

        self.assertRedirects(response, self.home_url())

    def test_remember_me_sets_a_two_day_session(self):
        response = self.client.post(
            self.login_url(),
            self.login_payload(remember_me="on"),
        )

        self.assertRedirects(response, self.home_url())
        self.assertEqual(self.client.session.get_expiry_age(), 60 * 60 * 24 * 2)

    def test_login_without_remember_me_expires_session_when_browser_closes(self):
        response = self.client.post(
            self.login_url(),
            self.login_payload(),
        )

        self.assertRedirects(response, self.home_url())
        self.assertTrue(self.client.session.get_expire_at_browser_close())

    def test_home_page_requires_authentication(self):
        response = self.client.get(self.home_url())

        self.assertRedirects(
            response,
            f"{self.login_url()}?next={self.home_url()}",
        )

    def test_authenticated_user_can_access_home_page(self):
        self.client.force_login(self.user)

        response = self.client.get(self.home_url())

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/home.html")
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_admin_navigation_and_section_are_translated(self):
        self.user.role = Role.CITEF
        self.user.save()
        self.client.force_login(self.user)

        dashboard_response = self.client.get(
            reverse("accounts:dashboard"),
            HTTP_ACCEPT_LANGUAGE="fr",
        )

        self.assertContains(dashboard_response, "Tableau de bord")
        self.assertContains(dashboard_response, "Étudiants")

        section_response = self.client.get(
            reverse("accounts:admin_section", args=["students"]),
            HTTP_ACCEPT_LANGUAGE="fr",
        )

        self.assertContains(section_response, "<h1>Étudiants</h1>")

    def test_get_logout_page_does_not_end_the_session(self):
        self.client.force_login(self.user)

        response = self.client.get(self.logout_url())

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/logout.html")
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_logout_ends_the_session(self):
        self.client.force_login(self.user)
        session = self.client.session
        session["temporary_value"] = "must be removed"
        session.save()

        response = self.client.post(self.logout_url())

        self.assertRedirects(response, self.login_url())
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertNotIn("temporary_value", self.client.session)
        home_response = self.client.get(self.home_url())
        self.assertRedirects(
            home_response,
            f"{self.login_url()}?next={self.home_url()}",
        )

    def test_logout_works_for_anonymous_user(self):
        response = self.client.post(self.logout_url())

        self.assertRedirects(response, self.login_url())
        self.assertFalse(response.wsgi_request.user.is_authenticated)
