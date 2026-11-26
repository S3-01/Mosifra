from django.db import transaction

from apps.accounts.services.registration_service import RegistrationService
from apps.institutions.models import Institution


class InstitutionService:

    @staticmethod
    @transaction.atomic
    def create_institution(cleaned_data):
        """
        Create an institution and the account of its manager.

        :param cleaned_data: validated form data, must contain the organisation fields
            (``organisation_name``, ``website``, ``country``, ``city``, ``address``) and the
            manager fields (``first_name``, ``last_name``, ``email``).
        :type cleaned_data: dict
        :return: the created institution, linked to its manager.
        :rtype: Institution
        :raises IntegrityError: if an account already exists for this email address,
            nothing is saved in that case.
        """
        data = dict(cleaned_data)
        data['password'] = None
        manager = RegistrationService.register_university(cleaned_data['email'], data)
        institution = Institution.objects.create(
            name=cleaned_data['organisation_name'],
            website=cleaned_data['website'],
            country=cleaned_data['country'],
            city=cleaned_data['city'],
            address=cleaned_data['address'],
            manager=manager
        )
        return institution
