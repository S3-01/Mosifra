from django.contrib.auth import authenticate


class AuthenticationService:
    @staticmethod
    def authenticate_user(email, password):
        return authenticate(username=email, password=password)

    @staticmethod
    def is_verified(user):
        return user.is_active and user.is_email_verified
