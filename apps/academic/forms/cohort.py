from django import forms
from django.utils.translation import gettext_lazy as _

from apps.academic.models import Cohort


class CohortForm(forms.ModelForm):

    class Meta:
        model = Cohort

        fields = [
            "name",
            "start_year",
            "end_year",
        ]

        labels = {
            "name": _("Cohort name"),
            "start_year": _("Start year"),
            "end_year": _("End year"),
        }

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": _("Enter cohort name"),
            }),
            "start_year": forms.NumberInput(attrs={
                "class": "form-control",
                "placeholder": "2026",
            }),
            "end_year": forms.NumberInput(attrs={
                "class": "form-control",
                "placeholder": "2027",
            }),
        }

    def __init__(self, *args, institution=None, **kwargs):
        super().__init__(*args, **kwargs)

        if institution is not None:
            self.instance.institution = institution

