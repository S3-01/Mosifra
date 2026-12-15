from django.core import signing
from django.core.mail import send_mail
from django.urls import reverse
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User


class ManagerActivationService:
    SALT = 'institutions.manager_activation'
    MAX_AGE_SECONDS = 604800
    EMAIL_SUBJECT = _('Activate your Mosifra account')

    @classmethod
    def send_activation(cls, request, manager):
        """
        Email the link that lets a new institution manager choose their password.

        :param request: current request, used to build the absolute URL.
        :type request: django.http.HttpRequest
        :param manager: manager account created with the institution.
        :type manager: User
        """
        token = signing.dumps(str(manager.pk), salt=cls.SALT)
        url = request.build_absolute_uri(reverse('institutions:activate_manager', args=[token]))
        send_mail(
            subject=str(cls.EMAIL_SUBJECT),
            message=gettext(
                'An account has been created for you on Mosifra.\n'
                '-> To choose your password and activate your account : %(url)s'
            ) % {'url': url},
            from_email=None,
            recipient_list=[manager.email],
        )

    @classmethod
    def read_token(cls, token):
        """
        Find the manager waiting for activation from a token.

        :param token: token taken from the activation URL.
        :type token: str
        :return: the manager, or None if the token is invalid or expired, if the user no
            longer exists, or if the account is already activated.
        :rtype: User | None
        """
        try:
            user_id = signing.loads(token, salt=cls.SALT, max_age=cls.MAX_AGE_SECONDS)
        except signing.BadSignature:
            return None
        manager = User.objects.filter(pk=user_id).first()

        if manager is None:
            return None
        if manager.has_usable_password():
            return None

        return manager

    @staticmethod
    def activate(manager, form):
        """
        Save the chosen password and activate the account of the manager.

        :param manager: manager waiting for activation.
        :type manager: User
        :param form: validated password form bound to the manager.
        :type form: django.contrib.auth.forms.SetPasswordForm
        :return: the activated manager.
        :rtype: User
        """
        form.save()
        manager.is_active = True
        manager.is_email_verified = True
        manager.save(update_fields=['is_active', 'is_email_verified'])
        return manager
