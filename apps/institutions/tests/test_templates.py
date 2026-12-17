from django.core import signing
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.institutions.services.manager_activation_service import ManagerActivationService

from .helpers import PASSWORD, create_institution, create_user


class InstitutionTemplatesTests(TestCase):
    def login(self, email, role):
        create_user(email, role)
        self.client.login(username=email, password=PASSWORD)

    def test_create_page_is_rendered(self):
        self.login('citef@test.com', Role.CITEF)

        response = self.client.get(reverse('institutions:create'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Create the institution')
        self.assertContains(response, 'Organisation')
        self.assertContains(response, 'Manager')

    def test_detail_page_is_rendered(self):
        manager = create_user('manager@test.com', Role.UNIVERSITY)
        institution = create_institution('Test University', manager)
        self.login('citef@test.com', Role.CITEF)

        response = self.client.get(reverse('institutions:detail', args=[institution.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test University')
        self.assertContains(response, 'Paris')
        self.assertContains(response, 'France')
        self.assertContains(response, 'manager@test.com')

    def test_detail_page_links_to_the_edit_page(self):
        manager = create_user('manager@test.com', Role.UNIVERSITY)
        institution = create_institution('Test University', manager)
        self.login('citef@test.com', Role.CITEF)

        response = self.client.get(reverse('institutions:detail', args=[institution.pk]))

        self.assertContains(response, reverse('institutions:edit', args=[institution.pk]))

    def test_edit_page_is_rendered(self):
        manager = create_user('manager@test.com', Role.UNIVERSITY)
        institution = create_institution('Test University', manager)
        self.login('citef@test.com', Role.CITEF)

        response = self.client.get(reverse('institutions:edit', args=[institution.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Edit the institution')
        self.assertContains(response, 'Save the changes')
        self.assertContains(response, 'value="Test University"')
        self.assertContains(response, 'value="Paris"')

    def test_activation_page_is_rendered(self):
        manager = User.objects.create_user(
            username='pending@test.com',
            email='pending@test.com',
            password=None,
            role=Role.UNIVERSITY,
            is_active=False,
        )
        token = signing.dumps(str(manager.pk), salt=ManagerActivationService.SALT)

        response = self.client.get(reverse('institutions:activate_manager', args=[token]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Activate my account')

    def test_forbidden_page_is_rendered(self):
        self.login('student@test.com', Role.STUDENT)

        response = self.client.get(reverse('institutions:create'))

        self.assertEqual(response.status_code, 403)
        self.assertContains(response, 'Access denied', status_code=403)
