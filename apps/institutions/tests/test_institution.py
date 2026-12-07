from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.accounts.models.profiles import University
from apps.institutions.models import Institution

from .helpers import create_user


class InstitutionListViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="student@example.com",
            email="student@example.com",
            password="StrongPassword123!",
            role=Role.STUDENT,
            is_active=True,
        )
        self.url = reverse("institutions:list")

    def test_list_requires_authentication(self):
        response = self.client.get(self.url)

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={self.url}",
        )

    def test_list_displays_institutions(self):
        manager = User.objects.create_user(
            username="manager@example.com",
            email="manager@example.com",
            password="StrongPassword123!",
            role=Role.UNIVERSITY,
            is_active=True,
        )
        institution = Institution.objects.create(
            name="IUT de Nantes",
            website="https://iut-nantes.example.com",
            country="FR",
            city="Nantes",
            address="Nantes",
            manager=manager,
        )
        University.objects.create(
            user=manager,
            organisation_name="Université de Nantes",
            country="FR",
            city="Nantes",
            website="https://univ-nantes.example.com",
        )
        citef = create_user("citef@example.com", Role.CITEF)
        self.client.force_login(citef)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "institutions/institution_list.html",
        )
        self.assertContains(response, "IUT de Nantes")
        self.assertContains(response, "https://iut-nantes.example.com")
        self.assertContains(response, "Université de Nantes")
        self.assertContains(response, "https://univ-nantes.example.com")
        self.assertContains(
            response,
            reverse("institutions:detail", args=[institution.pk]),
        )
        self.assertContains(response, "Nantes")
        self.assertContains(response, reverse("accounts:dashboard"))
        self.assertContains(response, reverse("set_language"))
        self.assertContains(response, 'name="language"')

    def test_list_displays_empty_state(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No institutions to display.")
