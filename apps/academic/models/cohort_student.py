import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _


class CohortStudent(models.Model):

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    first_name = models.CharField(max_length=255, verbose_name=_("First name"))
    last_name = models.CharField(max_length=255, verbose_name=_("Last name"))
    email = models.EmailField(verbose_name=_("Email"))

    user = models.OneToOneField(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cohort_student"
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

    def __str__(self):
        return f"{self.first_name} {self.last_name}"