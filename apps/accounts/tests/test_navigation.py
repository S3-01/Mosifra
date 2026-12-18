from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role
from apps.institutions.models import Institution

from .helpers import create_user


class NavigationTests(TestCase):
    def get_home(self, role):
        self.client.force_login(create_user(email=f'{role}@test.com', role=role))
        return self.client.get(reverse('accounts:home'))

    def test_anonymous_user_has_no_navigation(self):
        response = self.client.get(reverse('accounts:login'))

        self.assertNotContains(response, '<nav')

    def test_citef_sees_the_administration_links(self):
        response = self.get_home(Role.CITEF)

        self.assertContains(response, reverse('accounts:dashboard'))
        self.assertContains(response, reverse('accounts:admin_section', args=['students']))
        self.assertContains(response, reverse('institutions:list'))
        self.assertContains(response, reverse('accounts:logout'))

    def test_university_sees_its_institution(self):
        manager = create_user(email='manager@test.com', role=Role.UNIVERSITY)
        institution = Institution.objects.create(
            name='Test University',
            country='FR',
            city='Paris',
            address='1 Test Street',
            manager=manager,
        )
        self.client.force_login(manager)

        response = self.client.get(reverse('accounts:home'))

        self.assertContains(response, reverse('institutions:detail', args=[institution.pk]))
        self.assertContains(response, reverse('academic:cohort-list'))
        self.assertContains(response, reverse('accounts:user_profile', args=[manager.pk]))
        self.assertNotContains(response, f'href="{reverse("institutions:list")}"')
        self.assertNotContains(response, reverse('accounts:dashboard'))

    def test_student_sees_internships_and_applications(self):
        response = self.get_home(Role.STUDENT)

        self.assertContains(response, reverse('accounts:student_section', args=['internships']))
        self.assertContains(response, reverse('accounts:student_section', args=['applications']))
        self.assertNotContains(response, reverse('accounts:dashboard'))
        self.assertNotContains(response, reverse('institutions:list'))
        self.assertNotContains(response, reverse('academic:cohort-list'))

    def test_professional_sees_internships_and_applications(self):
        response = self.get_home(Role.PROFESSIONAL)

        self.assertContains(response, reverse('accounts:professional_section', args=['internships']))
        self.assertContains(response, reverse('accounts:professional_section', args=['applications']))
        self.assertContains(response, reverse('accounts:professional_section', args=['notifications']))
        self.assertContains(response, reverse('accounts:logout'))
        self.assertNotContains(response, reverse('accounts:dashboard'))
        self.assertNotContains(response, reverse('accounts:student_section', args=['internships']))


class AdministrationAccessTests(TestCase):
    def test_citef_can_open_the_administration_pages(self):
        self.client.force_login(create_user(email='citef@test.com', role=Role.CITEF))

        self.assertEqual(self.client.get(reverse('accounts:dashboard')).status_code, 200)
        self.assertEqual(
            self.client.get(reverse('accounts:admin_section', args=['students'])).status_code,
            200,
        )

    def test_other_roles_are_forbidden(self):
        self.client.force_login(create_user(email='student@test.com', role=Role.STUDENT))

        self.assertEqual(self.client.get(reverse('accounts:dashboard')).status_code, 403)
        self.assertEqual(
            self.client.get(reverse('accounts:admin_section', args=['students'])).status_code,
            403,
        )


class SectionAccessTests(TestCase):
    def test_student_can_open_only_student_sections(self):
        self.client.force_login(create_user(email='student@test.com', role=Role.STUDENT))

        self.assertEqual(
            self.client.get(reverse('accounts:student_section', args=['internships'])).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse('accounts:university_section', args=['students'])).status_code,
            403,
        )

    def test_university_can_open_only_university_sections(self):
        self.client.force_login(create_user(email='university@test.com', role=Role.UNIVERSITY))

        self.assertEqual(
            self.client.get(reverse('accounts:university_section', args=['students'])).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse('accounts:student_section', args=['internships'])).status_code,
            403,
        )

    def test_professional_can_open_only_professional_sections(self):
        self.client.force_login(create_user(email='professional@test.com', role=Role.PROFESSIONAL))

        self.assertEqual(
            self.client.get(reverse('accounts:professional_section', args=['internships'])).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse('accounts:student_section', args=['internships'])).status_code,
            403,
        )
