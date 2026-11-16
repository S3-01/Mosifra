from uuid import UUID

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.accounts.models import Professional, Role, Student, University, User

from .helpers import ORGANISATION_DATA, PASSWORD, create_user

PROFILES = (
    (Student, Role.STUDENT, {}),
    (University, Role.UNIVERSITY, ORGANISATION_DATA),
    (Professional, Role.PROFESSIONAL, ORGANISATION_DATA),
)


class UserModelTests(TestCase):
    def test_email_must_be_unique(self):
        """CARD-ACC-01 — Adresse email déjà utilisée."""
        # Arrange
        create_user('same@test.com')

        # Act / Assert
        with self.assertRaises(IntegrityError), transaction.atomic():
            create_user('same@test.com', username='another-username')

        self.assertEqual(User.objects.filter(email='same@test.com').count(), 1)

    def test_user_ids_are_unique_uuids(self):
        """CARD-ACC-02 — Identifiant utilisateur unique."""
        # Arrange
        users = [create_user(f'user{i}@test.com') for i in range(3)]

        # Act
        ids = [user.id for user in users]

        # Assert
        self.assertTrue(all(isinstance(user_id, UUID) for user_id in ids))
        self.assertEqual(len(set(ids)), len(ids))

    def test_role_must_be_an_allowed_choice(self):
        """CARD-ACC-05 — Cohérence du rôle utilisateur.

        `save()` ne valide pas les `choices` : c'est `full_clean()` qui le fait.
        """
        # Arrange
        user = User(username='x@test.com', email='x@test.com', password=PASSWORD, role='not-a-role')

        # Act
        with self.assertRaises(ValidationError) as context:
            user.full_clean()

        # Assert
        self.assertIn('role', context.exception.message_dict)


class ProfileModelTests(TestCase):
    def test_deleting_user_deletes_profile(self):
        """CARD-ACC-03 — Suppression d'un utilisateur avec profil associé."""
        for model, role, data in PROFILES:
            with self.subTest(profile=model.__name__):
                # Arrange
                user = create_user(f'{model.__name__.lower()}@test.com', role=role)
                profile = model.objects.create(user=user, **data)

                # Act
                user.delete()

                # Assert
                self.assertFalse(model.objects.filter(pk=profile.pk).exists())

    def test_user_cannot_have_two_profiles_of_the_same_type(self):
        """CARD-ACC-04 — Un utilisateur ne possède qu'un seul profil."""
        for model, role, data in PROFILES:
            with self.subTest(profile=model.__name__):
                # Arrange
                user = create_user(f'{model.__name__.lower()}@test.com', role=role)
                model.objects.create(user=user, **data)

                # Act / Assert
                with self.assertRaises(IntegrityError), transaction.atomic():
                    model.objects.create(user=user, **data)

                self.assertEqual(model.objects.filter(user=user).count(), 1)
