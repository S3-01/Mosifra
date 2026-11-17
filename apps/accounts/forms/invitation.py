from django import forms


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
