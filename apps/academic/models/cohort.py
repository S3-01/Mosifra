import uuid

from django.db import models
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


class Cohort(models.Model):

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, verbose_name=_("Cohort name"))
    start_year = models.PositiveIntegerField(verbose_name=_("Start year"))
    end_year = models.PositiveIntegerField(verbose_name=_("End year"))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    institution = models.ForeignKey(
        "institutions.Institution",
        on_delete=models.CASCADE,
        related_name="cohorts"
    )


    class Meta:
        verbose_name = "Cohort"
        verbose_name_plural = "Cohorts"
        ordering = ["-start_year", "name"]

        constraints = [
            models.UniqueConstraint(
                fields=["institution", "name"],
                name="unique_cohort_name_per_institution"
            )
        ]

    def clean(self):
        super().clean()

        if self.end_year < self.start_year:
            raise ValidationError({
                "end_year": _("The end year cannot be before the start year.")
            })

    def __str__(self):
        return f"{self.name} ({self.start_year}-{self.end_year})"
