from django.core import mail, signing
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.accounts.tests.helpers import token_created_in_the_past
from apps.institutions.services.manager_activation_service import ManagerActivationService

from .helpers import PASSWORD, TEST_TEMPLATES, create_user

NEW_PASSWORD = 'An0ther-S3cure-Passw0rd!'


def create_pending_manager(email='manager@test.com'):
    manager = User.objects.create_user(
        username=email,
        email=email,
        password=None,
        first_name='Jane',
        last_name='Doe',
        role=Role.UNIVERSITY,
        is_active=False,
    )
    return manager


def build_token(user_id):
    return signing.dumps(str(user_id), salt=ManagerActivationService.SALT)


class ManagerActivationServiceTests(TestCase):
    def setUp(self):
        self.manager = create_pending_manager()

    def test_send_activation_emails_a_valid_link(self):
        request = RequestFactory().get('/')

        ManagerActivationService.send_activation(request, self.manager)

        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, [self.manager.email])
        self.assertEqual(message.subject, ManagerActivationService.EMAIL_SUBJECT)

        url = message.body.split(' : ', 1)[1].strip()
        token = url.rstrip('/').rsplit('/', 1)[1]
        self.assertEqual(
            url,
            request.build_absolute_uri(reverse('institutions:activate_manager', args=[token])),
        )
        self.assertEqual(ManagerActivationService.read_token(token), self.manager)

    def test_read_token_refuses_a_modified_token(self):
        token = build_token(self.manager.pk) + 'x'

        self.assertIsNone(ManagerActivationService.read_token(token))

    def test_read_token_refuses_a_token_from_another_service(self):
        token = signing.dumps(str(self.manager.pk), salt='accounts.email_verification')

        self.assertIsNone(ManagerActivationService.read_token(token))

    def test_read_token_refuses_an_expired_token(self):
        with token_created_in_the_past(ManagerActivationService.MAX_AGE_SECONDS + 1):
            token = build_token(self.manager.pk)

        self.assertIsNone(ManagerActivationService.read_token(token))

    def test_read_token_refuses_an_already_activated_account(self):
        token = build_token(self.manager.pk)
        self.manager.set_password(PASSWORD)
        self.manager.save()

        self.assertIsNone(ManagerActivationService.read_token(token))


@override_settings(TEMPLATES=TEST_TEMPLATES)
class ManagerActivationViewTests(TestCase):
    def setUp(self):
        self.manager = create_pending_manager()
        self.url = reverse('institutions:activate_manager', args=[build_token(self.manager.pk)])

    def test_valid_token_shows_the_form(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_invalid_token_returns_404(self):
        response = self.client.get(reverse('institutions:activate_manager', args=['bad-token']))

        self.assertEqual(response.status_code, 404)

    def test_password_is_saved_and_account_activated(self):
        response = self.client.post(self.url, {
            'new_password1': NEW_PASSWORD,
            'new_password2': NEW_PASSWORD,
        })

        self.assertRedirects(response, reverse('accounts:login'), fetch_redirect_response=False)
        self.manager.refresh_from_db()
        self.assertTrue(self.manager.is_active)
        self.assertTrue(self.manager.is_email_verified)
        self.assertTrue(self.manager.check_password(NEW_PASSWORD))
        self.assertTrue(self.client.login(username='manager@test.com', password=NEW_PASSWORD))

    def test_different_passwords_are_refused(self):
        response = self.client.post(self.url, {
            'new_password1': NEW_PASSWORD,
            'new_password2': 'Not-The-Same-Passw0rd!',
        })

        self.assertEqual(response.status_code, 200)
        self.manager.refresh_from_db()
        self.assertFalse(self.manager.is_active)
        self.assertFalse(self.manager.has_usable_password())

    def test_link_cannot_be_used_twice(self):
        self.client.post(self.url, {
            'new_password1': NEW_PASSWORD,
            'new_password2': NEW_PASSWORD,
        })

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_link_does_not_work_for_an_active_user(self):
        user = create_user('active@test.com', Role.UNIVERSITY)
        url = reverse('institutions:activate_manager', args=[build_token(user.pk)])

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)
