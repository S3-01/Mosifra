from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, University, User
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
        University.objects.create(
            user=manager,
            organisation_name="Université de Nantes",
            country="FR",
            city="Nantes",
            website="https://university.example.com",
        )
        Institution.objects.create(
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

        response = self.client.get(self.url, HTTP_ACCEPT_LANGUAGE="fr")

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "institutions/institution_list.html",
        )
        self.assertContains(response, "<caption>Établissements enregistrés</caption>")
        self.assertContains(response, "IUT de Nantes")
        self.assertContains(response, "Université de Nantes")
        self.assertContains(response, "https://university.example.com")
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

    def test_list_displays_french_empty_state_when_requested(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url, HTTP_ACCEPT_LANGUAGE="fr")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aucune institution à afficher.")

    def test_citef_can_create_institution_from_the_list(self):
        citef = User.objects.create_user(
            username="citef@example.com",
            email="citef@example.com",
            password="StrongPassword123!",
            role=Role.CITEF,
            is_active=True,
        )
        self.client.force_login(citef)

        response = self.client.get(self.url)

        self.assertContains(response, reverse("institutions:create"))
