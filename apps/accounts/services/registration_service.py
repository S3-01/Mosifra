from django.db import transaction

from apps.academic.models import CohortStudent
from apps.accounts.models import Professional, Role, Student, University, User


class RegistrationService:
    @staticmethod
    def _create_user(email, cleaned_data, role):
        """
        Create an inactive user with the given role.

        :param email: email address of the account, also used as username.
        :type email: str
        :param cleaned_data: validated form data, must contain ``password``, ``first_name``
            and ``last_name``.
        :type cleaned_data: dict
        :param role: role assigned to the user.
        :type role: Role
        :return: the created user, with a hashed password.
        :rtype: User
        """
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
        """
        Extract the fields shared by university and professional profiles.

        :param cleaned_data: validated form data, must contain ``organisation_name``,
            ``country``, ``city`` and ``website``.
        :type cleaned_data: dict
        :return: the keyword arguments of the organisation profile.
        :rtype: dict
        """
        return {
            'organisation_name': cleaned_data['organisation_name'],
            'country': cleaned_data['country'],
            'city': cleaned_data['city'],
            'website': cleaned_data['website']
        }

    @staticmethod
    def _link_cohort_student(user):
        """
        Attach the user to every unattached cohort record sharing its email address.

        :param user: freshly created student user.
        :type user: User
        :return: number of cohort records attached to the user.
        :rtype: int
        """
        return CohortStudent.objects.filter(
            email__iexact=user.email,
            user__isnull=True
        ).update(user=user)

    @classmethod
    @transaction.atomic
    def register_student(cls, email, cleaned_data):
        """
        Register a student: create the user and its ``Student`` profile, then attach the user
        to its cohort record.
        ...
        """
        user = cls._create_user(email, cleaned_data, Role.STUDENT)
        Student.objects.create(user=user)
        cls._link_cohort_student(user)
        return user

    @classmethod
    @transaction.atomic
    def register_university(cls, email, cleaned_data):
        """
        Register a university: create the user and its ``University`` profile.

        :param email: email address taken from the invitation.
        :type email: str
        :param cleaned_data: validated form data, must contain the user fields
            (``password``, ``first_name``, ``last_name``) and the organisation fields
            (``organisation_name``, ``country``, ``city``, ``website``).
        :type cleaned_data: dict
        :return: the created inactive user.
        :rtype: User
        :raises IntegrityError: if an account already exists for this email address,
            nothing is saved in that case.
        """
        user = cls._create_user(email, cleaned_data, Role.UNIVERSITY)
        University.objects.create(user=user, **cls._organisation_fields(cleaned_data))
        return user

    @classmethod
    @transaction.atomic
    def register_professional(cls, email, cleaned_data):
        """
        Register a professional: create the user and its ``Professional`` profile.

        :param email: email address taken from the invitation.
        :type email: str
        :param cleaned_data: validated form data, must contain the user fields
            (``password``, ``first_name``, ``last_name``) and the organisation fields
            (``organisation_name``, ``country``, ``city``, ``website``).
        :type cleaned_data: dict
        :return: the created inactive user.
        :rtype: User
        :raises IntegrityError: if an account already exists for this email address,
            nothing is saved in that case.
        """
        user = cls._create_user(email, cleaned_data, Role.PROFESSIONAL)
        Professional.objects.create(
            user=user,
            **cls._organisation_fields(cleaned_data)
        )
        return user