from django import forms
from django.utils.translation import gettext_lazy as _, pgettext_lazy

from apps.accounts.models import Role


class TemporaryInvitationForm(forms.Form):
    email = forms.EmailField(
        label=_("Email address"),
        widget=forms.EmailInput(
            attrs={
                "placeholder": "student@example.com",
                "autocomplete": "email",
            }
        ),
    )
    role = forms.ChoiceField(
        label=_("Role"),
        choices=(
            (Role.STUDENT, _("Student")),
            (Role.UNIVERSITY, pgettext_lazy("account role", "Institution")),
            (Role.PROFESSIONAL, _("Professional")),
        ),
        widget=forms.Select,
    )
