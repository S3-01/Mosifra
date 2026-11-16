from django.core.mail import send_mail
from django.core import signing
from django.urls import reverse

from apps.accounts.models import Role


class InvitationService:
    SALT = 'account.invitation'
    MAX_AGE_SECONDS = 604800
    ROUTE_BY_ROLE = {
        Role.STUDENT: 'accounts:register_student',
        Role.UNIVERSITY: 'accounts:register_university',
        Role.PROFESSIONAL: 'accounts:register_professional',
    }
    EMAIL_SUBJECT = 'Invitation to join Mosifra'

    @classmethod
    def build_url(cls, request, email, role):
        if role not in cls.ROUTE_BY_ROLE:
            raise ValueError(f'No invitation available for role {role}')
        token = cls.build_token(email, role)
        return request.build_absolute_uri(reverse(cls.ROUTE_BY_ROLE[role], args=[token]))

    @classmethod
    def send_invitation(cls, request, email, role):
        url = cls.build_url(request, email, role)
        send_mail(
            subject=cls.EMAIL_SUBJECT,
            message=f'Create your account using this link : {url}',
            from_email=None,
            recipient_list=[email],
        )

    @classmethod
    def build_token(cls, email, role):
        return signing.dumps({'email': email, 'role': role}, salt=cls.SALT)

    @classmethod
    def read_token(cls, token):
        try:
            return signing.loads(token, salt=cls.SALT, max_age=cls.MAX_AGE_SECONDS)
        except signing.BadSignature:
            return None
