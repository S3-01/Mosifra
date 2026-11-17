from uuid import uuid4

from django.core import mail, signing
from django.test import RequestFactory, TestCase
from django.urls import reverse

from apps.accounts.models import User
from apps.accounts.services.email_verification_service import EmailVerificationService

from .helpers import create_user, token_created_in_the_past


def build_token(user_id):
    return signing.dumps(str(user_id), salt=EmailVerificationService.SALT)


class EmailVerificationServiceTests(TestCase):
    def setUp(self):
        self.user = create_user('inactive@test.com', is_active=False)

    def test_send_verification_emails_a_valid_confirmation_link(self):
        """CARD-ACC-26 — Envoi de confirmation email."""
        request = RequestFactory().get('/')

        EmailVerificationService.send_verification(request, self.user)

        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, [self.user.email])
        self.assertEqual(message.subject, EmailVerificationService.EMAIL_SUBJECT)

        url = message.body.split(' : ', 1)[1].strip()
        token = url.rstrip('/').rsplit('/', 1)[1]
        self.assertEqual(
            url, request.build_absolute_uri(reverse('accounts:confirm_email', args=[token]))
        )
        self.assertEqual(
            signing.loads(token, salt=EmailVerificationService.SALT), str(self.user.pk)
        )

    def test_invalid_token_is_rejected(self):
        """CARD-ACC-27 — Confirmation avec un token invalide."""
        valid = build_token(self.user.pk)
        tampered = valid[:-1] + ('A' if valid[-1] != 'A' else 'B')

        for label, token in (('garbage', 'invalid-token'), ('tampered', tampered)):
            with self.subTest(token=label):
                self.assertIsNone(EmailVerificationService.confirm(token))

        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)

    def test_expired_token_is_rejected(self):
        """CARD-ACC-28 — Confirmation avec un token expiré (30 minutes)."""
        self.assertEqual(EmailVerificationService.MAX_AGE_SECONDS, 30 * 60)

        with token_created_in_the_past(EmailVerificationService.MAX_AGE_SECONDS + 1):
            token = build_token(self.user.pk)

        self.assertIsNone(EmailVerificationService.confirm(token))
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)

    def test_unknown_user_is_rejected(self):
        """CARD-ACC-29 — Confirmation d'un utilisateur inexistant."""
        token = build_token(uuid4())
        before = list(User.objects.values_list('pk', 'is_active', 'is_email_verified'))

        self.assertIsNone(EmailVerificationService.confirm(token))

        self.assertEqual(
            list(User.objects.values_list('pk', 'is_active', 'is_email_verified')), before
        )

    def test_confirm_activates_user_and_marks_email_verified(self):
        """CARD-ACC-30 — Confirmation réussie d'une adresse email."""
        token = build_token(self.user.pk)

        confirmed = EmailVerificationService.confirm(token)

        self.assertEqual(confirmed, self.user)
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_active)
        self.assertTrue(self.user.is_email_verified)
