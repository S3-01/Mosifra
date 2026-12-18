from django import forms
from django.forms import formset_factory
from django.utils.translation import gettext_lazy as _

from apps.academic.models import CohortStudent


class CohortStudentForm(forms.ModelForm):

    class Meta:
        model = CohortStudent
        fields = ["first_name", "last_name", "email"]

        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
        }


class StudentCSVForm(forms.Form):
    csv_file = forms.FileField(
        label=_("Import students from CSV"),
        required=False,
        widget=forms.ClearableFileInput(attrs={
            "class": "form-control",
            "accept": ".csv",
        })
    )


StudentManualFormSet = formset_factory(
    CohortStudentForm,
    extra=1,
    can_delete=True
)