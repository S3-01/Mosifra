import time
from contextlib import contextmanager
from unittest.mock import patch

from django.core import signing

from apps.academic.models import Cohort, CohortStudent
from apps.accounts.models import Role, University, User

PASSWORD = 'S3cure-Passw0rd!xyz'

ORGANISATION_DATA = {
    'organisation_name': 'Test Organisation',
    'country': 'FR',
    'city': 'Somewhere',
    'website': 'https://organisation.org',
}

UNIVERSITY_EMAIL = 'cohort-owner@test.com'


def create_cohort():
    owner = create_user(UNIVERSITY_EMAIL, role=Role.UNIVERSITY)
    university = University.objects.create(user=owner, **ORGANISATION_DATA)
    return Cohort.objects.create(
        university=university, name='Test Cohort', start_year=2026, end_year=2027
    )


def create_cohort_student(email, cohort):
    return CohortStudent.objects.create(
        cohort=cohort, first_name='Test', last_name='User', email=email
    )

def create_user(email='user@test.com', role=Role.STUDENT, is_active=True, **extra):
    return User.objects.create_user(
        username=extra.pop('username', email),
        email=email,
        password=PASSWORD,
        first_name='Test',
        last_name='User',
        role=role,
        is_active=is_active,
        **extra,
    )

@contextmanager
def token_created_in_the_past(seconds):
    """Les tokens signés créés dans ce bloc paraissent vieux de `seconds` secondes."""
    with patch.object(signing.time, 'time', return_value=time.time() - seconds):
        yield
