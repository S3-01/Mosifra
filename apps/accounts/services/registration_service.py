from django.db import transaction

from apps.accounts.models import Professional, Role, Student, University, User


class RegistrationService:
    @staticmethod
    def _create_user(email, cleaned_data, role):
        return User.objects.create_user(
            username=email,
            email=email,
            password=cleaned_data['password'],
            first_name=cleaned_data['first_name'],
            last_name=cleaned_data['last_name'],
            role=role,
            is_active=False
        )

    @staticmethod
    def _organisation_fields(cleaned_data):
        return {
            'organisation_name': cleaned_data['organisation_name'],
            'country': cleaned_data['country'],
            'city': cleaned_data['city'],
            'website': cleaned_data['website'],
        }

    @classmethod
    @transaction.atomic
    def register_student(cls, email, cleaned_data):
        user = cls._create_user(email, cleaned_data, Role.STUDENT)
        Student.objects.create(user=user)
        return user

    @classmethod
    @transaction.atomic
    def register_university(cls, email, cleaned_data):
        user = cls._create_user(email, cleaned_data, Role.UNIVERSITY)
        University.objects.create(user=user, **cls._organisation_fields(cleaned_data))
        return user

    @classmethod
    @transaction.atomic
    def register_professional(cls, email, cleaned_data):
        user = cls._create_user(email, cleaned_data, Role.PROFESSIONAL)
        Professional.objects.create(
            user=user,
            manager_first_name=cleaned_data['first_name'],
            manager_last_name=cleaned_data['last_name'],
            **cls._organisation_fields(cleaned_data),
        )
        return user