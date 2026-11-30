from django import forms

from apps.accounts.models import Role


class TemporaryInvitationForm(forms.Form):
    email = forms.EmailField(
        label="Adresse email",
        widget=forms.EmailInput(
            attrs={
                "placeholder": "etudiant@example.com",
                "autocomplete": "email",
            }
        ),
    )
    role = forms.ChoiceField(
        label="Rôle",
        choices=(
            (Role.STUDENT, "Étudiant"),
            (Role.UNIVERSITY, "Institution"),
            (Role.PROFESSIONAL, "Professionnel"),
        ),
        widget=forms.Select,
    )
