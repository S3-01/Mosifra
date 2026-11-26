from django.core.mail import send_mail
from django.core import signing
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import Role


class InvitationService:
    SALT = 'account.invitation'
    MAX_AGE_SECONDS = 604800
    ROUTE_BY_ROLE = {
        Role.STUDENT: 'accounts:register_student',
        Role.UNIVERSITY: 'accounts:register_university',
        Role.PROFESSIONAL: 'accounts:register_professional',
    }
    EMAIL_SUBJECT = _('Invitation to join Mosifra')
    EMAIL_BODY = _('Create your account using this link : %(url)s')

    @classmethod
    def build_url(cls, request, email, role):
        """
        Build the absolute registration link of an invitation.

        :param request: current request, used to build the absolute URL.
        :type request: django.http.HttpRequest
        :param email: email address of the invited person.
        :type email: str
        :param role: role the invited person will register with.
        :type role: Role
        :return: absolute URL of the registration page of this role, ending with the token.
        :rtype: str
        :raises ValueError: if the role cannot be invited (for example ``Role.CITEF``).
        """
        if role not in cls.ROUTE_BY_ROLE:
            raise ValueError(f'No invitation available for role {role}')
        token = cls.build_token(email, role)
        return request.build_absolute_uri(reverse(cls.ROUTE_BY_ROLE[role], args=[token]))

    @classmethod
    def send_invitation(cls, request, email, role):
        """
        Email the registration link to the invited person.

        :param request: current request, used to build the absolute URL.
        :type request: django.http.HttpRequest
        :param email: email address of the invited person.
        :type email: str
        :param role: role the invited person will register with.
        :type role: Role
        :raises ValueError: if the role cannot be invited (for example ``Role.CITEF``).
        """
        url = cls.build_url(request, email, role)
        send_mail(
            subject=cls.EMAIL_SUBJECT,
            message=cls.EMAIL_BODY % {'url': url},
            from_email=None,
            recipient_list=[email],
        )

    @classmethod
    def build_token(cls, email, role):
        """
        Sign an invitation token.

        :param email: email address of the invited person.
        :type email: str
        :param role: role the invited person will register with.
        :type role: Role
        :return: signed token holding ``email`` and ``role``.
        :rtype: str
        """
        return signing.dumps({'email': email, 'role': role}, salt=cls.SALT)

    @classmethod
    def read_token(cls, token):
        """
        Read and verify an invitation token.

        :param token: token taken from the registration URL.
        :type token: str
        :return: a dict with ``email`` and ``role``, or None if the token has been altered or
            is older than ``MAX_AGE_SECONDS``.
        :rtype: dict | None
        """
        try:
            return signing.loads(token, salt=cls.SALT, max_age=cls.MAX_AGE_SECONDS)
        except signing.BadSignature:
            return None
