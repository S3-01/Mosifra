import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _


class CohortStudent(models.Model):

    class AccountStatus(models.TextChoices):
        PENDING = "pending", _("Pending")
        ACTIVE = "active", _("Active")
        DEACTIVATED = "deactivated", _("Deactivated")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    first_name = models.CharField(max_length=255, verbose_name=_("First name"))
    last_name = models.CharField(max_length=255, verbose_name=_("Last name"))
    email = models.EmailField(verbose_name=_("Email"))

    user = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cohort_students"
    )

    cohort = models.ForeignKey(
        "academic.Cohort",
        on_delete=models.CASCADE,
        related_name="students"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Cohort student")
        verbose_name_plural = _("Cohort students")

        constraints = [
            models.UniqueConstraint(
                fields=["cohort", "email"],
                name="unique_student_email_per_cohort"
            )
        ]

    @property
    def account_status(self):
        if self.user is not None:
            if self.user.is_active:
                return self.AccountStatus.ACTIVE
            if self.user.deactivation_reason:
                return self.AccountStatus.DEACTIVATED
        return self.AccountStatus.PENDING

    def __str__(self):
        return f"{self.first_name} {self.last_name}"