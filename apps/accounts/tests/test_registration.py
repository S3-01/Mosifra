from unittest.mock import patch

from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.accounts.models import Professional, Role, Student, University, User
from apps.accounts.services.registration_service import RegistrationService

from .helpers import ORGANISATION_DATA, PASSWORD

STUDENT_EMAIL = 'student@test.com'
PROFESSIONAL_EMAIL = 'professional@test.com'
UNIVERSITY_EMAIL = 'university@test.com'

USER_DATA = {
    'password': PASSWORD,
    'first_name': 'Test',
    'last_name': 'User',
}
ORGANISATION_REGISTRATION_DATA = {**USER_DATA, **ORGANISATION_DATA}


class RegistrationServiceTests(TestCase):
    def test_register_student(self):
        """CARD-ACC-20 — Inscription d'un étudiant."""
        user = RegistrationService.register_student(STUDENT_EMAIL, USER_DATA)

        self.assertEqual(user.email, STUDENT_EMAIL)
        self.assertEqual(user.role, Role.STUDENT)
        self.assertFalse(user.is_active)
        self.assertTrue(user.check_password(PASSWORD))
        self.assertTrue(Student.objects.filter(user=user).exists())

    def test_register_university(self):
        """CARD-ACC-21 — Inscription d'une université."""
        user = RegistrationService.register_university(
            UNIVERSITY_EMAIL, ORGANISATION_REGISTRATION_DATA
        )

        self.assertEqual(user.role, Role.UNIVERSITY)
        self.assertFalse(user.is_active)
        profile = University.objects.get(user=user)
        self.assertEqual(profile.organisation_name, ORGANISATION_DATA['organisation_name'])
        self.assertEqual(profile.country, ORGANISATION_DATA['country'])
        self.assertEqual(profile.city, ORGANISATION_DATA['city'])
        self.assertEqual(profile.website, ORGANISATION_DATA['website'])

    def test_register_professional(self):
        """CARD-ACC-22 — Inscription d'un professionnel."""
        user = RegistrationService.register_professional(
            PROFESSIONAL_EMAIL, ORGANISATION_REGISTRATION_DATA
        )

        self.assertEqual(user.role, Role.PROFESSIONAL)
        self.assertFalse(user.is_active)
        profile = Professional.objects.get(user=user)
        self.assertEqual(profile.organisation_name, ORGANISATION_DATA['organisation_name'])
        self.assertEqual(profile.country, ORGANISATION_DATA['country'])
        self.assertEqual(profile.city, ORGANISATION_DATA['city'])
        self.assertEqual(profile.website, ORGANISATION_DATA['website'])

    def test_duplicate_email_is_refused(self):
        """CARD-ACC-23 — Email déjà utilisé lors de l'inscription."""
        RegistrationService.register_student(STUDENT_EMAIL, USER_DATA)

        with self.assertRaises(IntegrityError), transaction.atomic():
            RegistrationService.register_student(STUDENT_EMAIL, USER_DATA)

        self.assertEqual(User.objects.filter(email=STUDENT_EMAIL).count(), 1)
        self.assertEqual(Student.objects.count(), 1)


class RegistrationRollbackTests(TestCase):
    def test_student_profile_failure_rolls_back_user(self):
        """CARD-ACC-24 — Échec de création du profil étudiant."""
        with patch.object(Student, 'save', side_effect=RuntimeError('boom')):
            with self.assertRaises(RuntimeError):
                RegistrationService.register_student(STUDENT_EMAIL, USER_DATA)

        self.assertFalse(User.objects.filter(email=STUDENT_EMAIL).exists())
        self.assertEqual(Student.objects.count(), 0)

    def test_organisation_profile_failure_rolls_back_user(self):
        """CARD-ACC-25 — Échec de création du profil organisationnel."""
        cases = (
            (University, RegistrationService.register_university, UNIVERSITY_EMAIL),
            (Professional, RegistrationService.register_professional, PROFESSIONAL_EMAIL),
        )
        for model, register, email in cases:
            with self.subTest(profile=model.__name__):
                with patch.object(model, 'save', side_effect=RuntimeError('boom')):
                    with self.assertRaises(RuntimeError):
                        register(email, ORGANISATION_REGISTRATION_DATA)

                self.assertFalse(User.objects.filter(email=email).exists())
                self.assertEqual(model.objects.count(), 0)
