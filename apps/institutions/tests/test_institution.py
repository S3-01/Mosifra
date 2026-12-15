from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.institutions.models import Institution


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
        Institution.objects.create(
            name="IUT de Nantes",
            website="https://iut-nantes.example.com",
            country="FR",
            city="Nantes",
            address="Nantes",
            manager=manager,
        )
        self.client.force_login(self.user)

        response = self.client.get(self.url, HTTP_ACCEPT_LANGUAGE="fr")

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "institutions/institution_list.html",
        )
        self.assertContains(response, "<caption>Liste des institutions</caption>")
        self.assertContains(response, "IUT de Nantes")
        self.assertContains(response, "https://iut-nantes.example.com")
        self.assertContains(response, "Nantes")

    def test_list_displays_french_empty_state_when_requested(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url, HTTP_ACCEPT_LANGUAGE="fr")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aucune institution à afficher.")
