from django import forms
from django.utils.translation import gettext_lazy as _

from apps.academic.models import Cohort


class CohortForm(forms.ModelForm):

    csv_file = forms.FileField(
        label=_("Import students from CSV"),
        required=False,
        widget=forms.ClearableFileInput(attrs={
            "class": "form-control",
            "accept": ".csv",
        })
    )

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

    def __init__(self, *args, university=None, **kwargs):
        super().__init__(*args, **kwargs)

        if university is not None:
            self.instance.university = university