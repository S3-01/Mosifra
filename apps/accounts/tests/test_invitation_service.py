from django.core import mail, signing
from django.test import RequestFactory, SimpleTestCase, TestCase
from django.urls import reverse

from apps.accounts.models import Role
from apps.accounts.services.invitation_service import InvitationService

from .helpers import token_created_in_the_past

EMAIL = 'invited@test.com'


class InvitationServiceTests(SimpleTestCase):
    def setUp(self):
        self.request = RequestFactory().get('/')

    def test_build_url_rejects_unsupported_role(self):
        """CARD-ACC-15 — Génération d'une invitation avec un rôle inexistant."""
        for role in (Role.CITEF, 'not-a-role'):
            with self.subTest(role=role):
                with self.assertRaises(ValueError):
                    InvitationService.build_url(self.request, EMAIL, role)

    def test_read_token_returns_payload_for_valid_token(self):
        token = InvitationService.build_token(EMAIL, Role.STUDENT)

        self.assertEqual(
            InvitationService.read_token(token),
            {'email': EMAIL, 'role': Role.STUDENT},
        )

    def test_read_token_returns_none_for_invalid_token(self):
        """CARD-ACC-16 — Lecture d'un token d'invitation invalide."""
        valid = InvitationService.build_token(EMAIL, Role.STUDENT)

        for label, token in (('garbage', 'invalid-token'), ('tampered', valid[:-1] + ('A' if valid[-1] != 'A' else 'B'))):
            with self.subTest(token=label):
                self.assertIsNone(InvitationService.read_token(token))

    def test_read_token_with_wrong_salt_is_rejected(self):
        token = signing.dumps({'email': EMAIL, 'role': Role.STUDENT}, salt='another.salt')

        self.assertIsNone(InvitationService.read_token(token))

    def test_expired_token_returns_none(self):
        """CARD-ACC-17 — Expiration d'une invitation (7 jours)."""
        self.assertEqual(InvitationService.MAX_AGE_SECONDS, 7 * 24 * 3600)

        with token_created_in_the_past(InvitationService.MAX_AGE_SECONDS + 1):
            token = InvitationService.build_token(EMAIL, Role.STUDENT)

        self.assertIsNone(InvitationService.read_token(token))

    def test_token_just_before_expiry_is_still_valid(self):
        with token_created_in_the_past(InvitationService.MAX_AGE_SECONDS - 60):
            token = InvitationService.build_token(EMAIL, Role.STUDENT)

        self.assertIsNotNone(InvitationService.read_token(token))


class InvitationSendingTests(TestCase):
    def setUp(self):
        self.request = RequestFactory().get('/')

    def test_send_invitation_emails_the_registration_url(self):
        """CARD-ACC-19 — Envoi d'une invitation."""
        for role, route in InvitationService.ROUTE_BY_ROLE.items():
            with self.subTest(role=role):
                mail.outbox.clear()

                InvitationService.send_invitation(self.request, EMAIL, role)

                self.assertEqual(len(mail.outbox), 1)
                message = mail.outbox[0]
                self.assertEqual(message.to, [EMAIL])
                self.assertEqual(message.subject, InvitationService.EMAIL_SUBJECT)

                url = message.body.split(': ', 1)[1].strip()
                token = url.rstrip('/').rsplit('/', 1)[1]
                self.assertEqual(
                    url, self.request.build_absolute_uri(reverse(route, args=[token]))
                )
                self.assertEqual(
                    InvitationService.read_token(token), {'email': EMAIL, 'role': role}
                )
