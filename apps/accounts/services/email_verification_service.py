from django.core import signing
from django.core.mail import send_mail
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User


class EmailVerificationService:
    SALT = 'accounts.email_verification'
    MAX_AGE_SECONDS = 1800
    EMAIL_SUBJECT = _('Confirm your email')
    EMAIL_BODY = _(
        'If you did not request this, do not click the link below.\n'
        'To confirm the creation of your account: %(url)s'
    )

    @classmethod
    def send_verification(cls, request, user):
        """
        Email a confirmation link to a newly registered user.

        :param request: current request, used to build the absolute URL.
        :type request: django.http.HttpRequest
        :param user: user whose email address must be confirmed.
        :type user: User
        """
        token = signing.dumps(str(user.pk), salt=cls.SALT)
        url = request.build_absolute_uri(reverse('accounts:confirm_email', args=[token]))
        send_mail(
            subject=cls.EMAIL_SUBJECT,
            message=cls.EMAIL_BODY % {'url': url},
            from_email=None,
            recipient_list=[user.email],
        )

    @classmethod
    def confirm(cls, token):
        """
        Confirm an email address from a token.

        Activates the account and marks its email address as verified.

        :param token: token taken from the confirmation URL.
        :type token: str
        :return: the activated user, or None if the token is invalid or expired, or if the
            user no longer exists.
        :rtype: User | None
        """
        try:
            user_id = signing.loads(token, salt=cls.SALT, max_age=cls.MAX_AGE_SECONDS)
        except signing.BadSignature:
            return None
        user = User.objects.filter(pk=user_id).first()

        if user is None:
            return None

        user.is_active = True
        user.is_email_verified = True
        user.save(update_fields=['is_active', 'is_email_verified'])

        return user