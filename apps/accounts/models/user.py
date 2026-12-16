from uuid import uuid4

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _

from .role import Role


class User(AbstractUser):

    class DeactivationReason(models.TextChoices):
        COHORT_REMOVAL = "cohort_removal", _("Cohort removal")
        ADMINISTRATIVE = "administrative", _("Administrative")

    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=Role.choices)
    is_email_verified = models.BooleanField(default=False)

    deactivation_reason = models.CharField(
        max_length=32,
        choices=DeactivationReason.choices,
        blank=True,
        default=""
    )

    deactivated_at = models.DateTimeField(
        null=True,
        blank=True
    )

    scheduled_deletion_at = models.DateTimeField(
        null=True,
        blank=True
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]