from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Professional, Role, University

from .helpers import ORGANISATION_DATA, create_user


class ProfileEditViewTests(TestCase):
    def test_anonymous_user_is_redirected_from_profile_and_edit_pages(self):
        user = create_user("owner@test.com")

        for route_name in ("accounts:user_profile", "accounts:user_profile_edit"):
            with self.subTest(route=route_name):
                url = reverse(route_name, args=[user.pk])
                response = self.client.get(url)

                self.assertRedirects(
                    response,
                    f"{reverse('accounts:login')}?next={url}",
                )

    def test_profile_page_shows_edit_link_only_to_profile_owner(self):
        owner = create_user("owner@test.com")
        other_user = create_user("other@test.com")
        url = reverse("accounts:user_profile", args=[owner.pk])

        self.client.force_login(other_user)
        response = self.client.get(url)
        self.assertNotContains(response, reverse("accounts:user_profile_edit", args=[owner.pk]))

        self.client.force_login(owner)
        response = self.client.get(url)
        self.assertContains(response, reverse("accounts:user_profile_edit", args=[owner.pk]))

    def test_profile_page_translates_static_text_for_french_request(self):
        user = create_user("student@test.com")
        self.client.force_login(user)

        response = self.client.get(
            reverse("accounts:user_profile", args=[user.pk]),
            HTTP_ACCEPT_LANGUAGE="fr",
        )

        self.assertContains(response, "Profil")
        self.assertContains(response, "Mon compte")
        self.assertContains(response, "Mes informations personnelles")
        self.assertContains(response, "Mes informations de scolarité")
        self.assertContains(response, "Étudiant")

    def test_owner_can_update_personal_information(self):
        user = create_user("owner@test.com")
        self.client.force_login(user)

        response = self.client.post(
            reverse("accounts:user_profile_edit", args=[user.pk]),
            {"first_name": "Nouveau", "last_name": "Nom"},
        )

        self.assertRedirects(
            response,
            reverse("accounts:user_profile", args=[user.pk]),
        )
        user.refresh_from_db()
        self.assertEqual(user.first_name, "Nouveau")
        self.assertEqual(user.last_name, "Nom")
        self.assertEqual(user.email, "owner@test.com")
        self.assertEqual(user.role, Role.STUDENT)

    def test_owner_can_update_organisation_information(self):
        user = create_user("university@test.com", role=Role.UNIVERSITY)
        University.objects.create(user=user, **ORGANISATION_DATA)
        self.client.force_login(user)
        updated_data = {
            "first_name": "Test",
            "last_name": "User",
            "organisation_name": "Nouvelle organisation",
            "country": "CA",
            "city": "Montréal",
            "website": "https://new-organisation.example",
        }

        response = self.client.post(
            reverse("accounts:user_profile_edit", args=[user.pk]),
            updated_data,
        )

        self.assertRedirects(
            response,
            reverse("accounts:user_profile", args=[user.pk]),
        )
        profile = University.objects.get(user=user)
        self.assertEqual(profile.organisation_name, "Nouvelle organisation")
        self.assertEqual(profile.country, "CA")
        self.assertEqual(profile.city, "Montréal")
        self.assertEqual(profile.website, "https://new-organisation.example")

    def test_organisation_edit_form_is_prefilled_and_requires_core_fields(self):
        user = create_user("university@test.com", role=Role.UNIVERSITY)
        University.objects.create(user=user, **ORGANISATION_DATA)
        self.client.force_login(user)

        response = self.client.get(
            reverse("accounts:user_profile_edit", args=[user.pk])
        )

        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertEqual(form.initial["organisation_name"], ORGANISATION_DATA["organisation_name"])
        self.assertEqual(str(form.initial["country"]), ORGANISATION_DATA["country"])
        self.assertEqual(form.initial["city"], ORGANISATION_DATA["city"])
        for field_name in ("organisation_name", "country", "city"):
            with self.subTest(field=field_name):
                self.assertTrue(form.fields[field_name].required)
        self.assertFalse(form.fields["website"].required)

    def test_student_edit_form_only_contains_personal_fields(self):
        user = create_user("student@test.com")
        self.client.force_login(user)

        response = self.client.get(
            reverse("accounts:user_profile_edit", args=[user.pk])
        )

        self.assertEqual(
            set(response.context["form"].fields),
            {"first_name", "last_name"},
        )

    def test_missing_organisation_fields_do_not_update_profile(self):
        user = create_user("university@test.com", role=Role.UNIVERSITY)
        profile = University.objects.create(user=user, **ORGANISATION_DATA)
        self.client.force_login(user)

        response = self.client.post(
            reverse("accounts:user_profile_edit", args=[user.pk]),
            {
                "first_name": "Updated",
                "last_name": "User",
                "organisation_name": "",
                "country": "",
                "city": "",
                "website": "",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            set(response.context["form"].errors),
            {"organisation_name", "country", "city"},
        )
        profile.refresh_from_db()
        self.assertEqual(profile.organisation_name, ORGANISATION_DATA["organisation_name"])
        self.assertEqual(profile.country, ORGANISATION_DATA["country"])
        self.assertEqual(profile.city, ORGANISATION_DATA["city"])

    def test_invalid_country_and_website_do_not_update_profile(self):
        user = create_user("university@test.com", role=Role.UNIVERSITY)
        profile = University.objects.create(user=user, **ORGANISATION_DATA)
        self.client.force_login(user)

        response = self.client.post(
            reverse("accounts:user_profile_edit", args=[user.pk]),
            {
                "first_name": "Updated",
                "last_name": "User",
                "organisation_name": "Invalid update",
                "country": "not-a-country",
                "city": "Nowhere",
                "website": "not-a-url",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("country", response.context["form"].errors)
        self.assertIn("website", response.context["form"].errors)
        user.refresh_from_db()
        self.assertEqual(user.first_name, "Test")
        self.assertEqual(user.last_name, "User")
        profile.refresh_from_db()
        self.assertEqual(profile.organisation_name, ORGANISATION_DATA["organisation_name"])
        self.assertEqual(profile.country, ORGANISATION_DATA["country"])
        self.assertEqual(profile.city, ORGANISATION_DATA["city"])
        self.assertEqual(profile.website, ORGANISATION_DATA["website"])

    def test_editing_creates_a_missing_organisation_profile(self):
        user = create_user("university@test.com", role=Role.UNIVERSITY)
        self.client.force_login(user)

        response = self.client.post(
            reverse("accounts:user_profile_edit", args=[user.pk]),
            {
                "first_name": "Test",
                "last_name": "User",
                "organisation_name": "New organisation",
                "country": "FR",
                "city": "Paris",
                "website": "",
            },
        )

        self.assertRedirects(
            response,
            reverse("accounts:user_profile", args=[user.pk]),
        )
        profile = University.objects.get(user=user)
        self.assertEqual(profile.organisation_name, "New organisation")
        self.assertEqual(profile.country, "FR")
        self.assertEqual(profile.city, "Paris")
        self.assertEqual(profile.website, "")

    def test_user_cannot_edit_another_profile(self):
        owner = create_user("owner@test.com")
        other_user = create_user("other@test.com")
        self.client.force_login(other_user)

        response = self.client.get(
            reverse("accounts:user_profile_edit", args=[owner.pk])
        )

        self.assertEqual(response.status_code, 404)

    def test_user_cannot_post_changes_to_another_profile(self):
        owner = create_user("owner@test.com")
        other_user = create_user("other@test.com")
        self.client.force_login(other_user)

        response = self.client.post(
            reverse("accounts:user_profile_edit", args=[owner.pk]),
            {"first_name": "Changed", "last_name": "By another user"},
        )

        self.assertEqual(response.status_code, 404)
        owner.refresh_from_db()
        self.assertEqual(owner.first_name, "Test")
        self.assertEqual(owner.last_name, "User")

    def test_professional_profile_can_be_updated(self):
        user = create_user("professional@test.com", role=Role.PROFESSIONAL)
        Professional.objects.create(user=user, **ORGANISATION_DATA)
        self.client.force_login(user)

        response = self.client.post(
            reverse("accounts:user_profile_edit", args=[user.pk]),
            {
                "first_name": "Test",
                "last_name": "User",
                "organisation_name": "Updated professional organisation",
                "country": "CA",
                "city": "Montréal",
                "website": "",
                "description": "A software company in Montréal.",
            },
        )

        self.assertRedirects(
            response,
            reverse("accounts:user_profile", args=[user.pk]),
        )
        profile = Professional.objects.get(user=user)
        self.assertEqual(profile.organisation_name, "Updated professional organisation")
        self.assertEqual(profile.country, "CA")
        self.assertEqual(profile.city, "Montréal")
        self.assertEqual(profile.website, "")
        self.assertEqual(profile.description, "A software company in Montréal.")

    def test_professional_profile_detail_displays_organisation_description(self):
        user = create_user("professional@test.com", role=Role.PROFESSIONAL)
        Professional.objects.create(
            user=user,
            **ORGANISATION_DATA,
            description="A software company serving local businesses.",
        )
        self.client.force_login(user)

        response = self.client.get(
            reverse("accounts:user_profile", args=[user.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "A software company serving local businesses.")

    def test_profile_detail_displays_personal_and_organisation_information(self):
        user = create_user("university@test.com", role=Role.UNIVERSITY)
        University.objects.create(user=user, **ORGANISATION_DATA)
        self.client.force_login(user)

        response = self.client.get(
            reverse("accounts:user_profile", args=[user.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, user.email)
        self.assertContains(response, user.first_name)
        self.assertContains(response, ORGANISATION_DATA["organisation_name"])
        self.assertContains(response, ORGANISATION_DATA["city"])
