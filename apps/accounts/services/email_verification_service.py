from django.core import signing
from django.core.mail import send_mail
from django.urls import reverse

from apps.accounts.models import User


class EmailVerificationService:
    SALT = 'accounts.email_verification'
    MAX_AGE_SECONDS = 1800
    EMAIL_SUBJECT = 'Confirm your email'

    @classmethod
    def send_verification(cls, request, user):
        token = signing.dumps(str(user.pk), salt=cls.SALT)
        url = request.build_absolute_uri(reverse('accounts:confirm_email', args=[token]))
        send_mail(
            subject=cls.EMAIL_SUBJECT,
            message=f'If you\'re not initiator of this request do not click on the link bellow\n-> To confirm the creation of your account : {url}',
            from_email=None,
            recipient_list=[user.email],
        )

    @classmethod
    def confirm(cls, token):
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