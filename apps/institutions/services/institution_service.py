from django.db import transaction

from apps.accounts.services.registration_service import RegistrationService


class InstitutionService:

    @staticmethod
    @transaction.atomic
    def create_institution(cleaned_data):
        data = dict(cleaned_data)
        data['password'] = None
        user = RegistrationService.register_university(cleaned_data['email'], data)
        university = user.university
        university.address = cleaned_data['address']
        university.save()
        return user