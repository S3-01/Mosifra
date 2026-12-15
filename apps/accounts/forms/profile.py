from django import forms
from django_countries.fields import CountryField

from apps.accounts.models import Professional, Role, University, User


PROFILE_MODELS = {
    Role.UNIVERSITY: ("university", University),
    Role.PROFESSIONAL: ("professional", Professional),
}


class ProfileEditForm(forms.ModelForm):
    organisation_name = forms.CharField(
        label="Nom de l’organisation",
        max_length=200,
        required=False,
    )
    country = CountryField(blank_label="Sélectionner un pays").formfield(
        label="Pays",
        required=False,
    )
    city = forms.CharField(label="Ville", max_length=200, required=False)
    website = forms.URLField(label="Site web", required=False)

    class Meta:
        model = User
        fields = ("first_name", "last_name")
        labels = {
            "first_name": "Prénom",
            "last_name": "Nom",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        profile_details = PROFILE_MODELS.get(self.instance.role)

        if profile_details is None:
            for field_name in ("organisation_name", "country", "city", "website"):
                self.fields.pop(field_name)
            return

        relation_name, _ = profile_details
        profile = getattr(self.instance, relation_name, None)
        if profile:
            for field_name in ("organisation_name", "country", "city", "website"):
                self.initial[field_name] = getattr(profile, field_name)

        for field_name in ("organisation_name", "country", "city"):
            self.fields[field_name].required = True

    def save(self, commit=True):
        user = super().save(commit=commit)
        profile_details = PROFILE_MODELS.get(user.role)

        if commit and profile_details:
            relation_name, profile_model = profile_details
            profile = getattr(user, relation_name, None)
            if profile is None:
                profile = profile_model(user=user)

            for field_name in ("organisation_name", "country", "city", "website"):
                setattr(profile, field_name, self.cleaned_data[field_name])
            profile.save()

        return user
