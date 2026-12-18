from django import forms
from django_countries.fields import CountryField
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import Professional, Role, University, User


PROFILE_MODELS = {
    Role.UNIVERSITY: ("university", University),
    Role.PROFESSIONAL: ("professional", Professional),
}


class ProfileEditForm(forms.ModelForm):
    organisation_name = forms.CharField(
        label=_("Organisation name"),
        max_length=200,
        required=False,
    )
    country = CountryField(blank_label=_("Select a country")).formfield(
        label=_("Country"),
        required=False,
    )
    city = forms.CharField(label=_("City"), max_length=200, required=False)
    website = forms.URLField(label=_("Website"), required=False)
    description = forms.CharField(
        label=_("Organization description"),
        widget=forms.Textarea,
        required=False,
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name")
        labels = {
            "first_name": _("First name"),
            "last_name": _("Last name"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        profile_details = PROFILE_MODELS.get(self.instance.role)

        if profile_details is None:
            for field_name in (
                "organisation_name", "country", "city", "website", "description"
            ):
                self.fields.pop(field_name)
            return

        if self.instance.role != Role.PROFESSIONAL:
            self.fields.pop("description")

        relation_name, _ = profile_details
        profile = getattr(self.instance, relation_name, None)
        if profile:
            field_names = ("organisation_name", "country", "city", "website")
            if self.instance.role == Role.PROFESSIONAL:
                field_names += ("description",)
            for field_name in field_names:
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

            field_names = ("organisation_name", "country", "city", "website")
            if user.role == Role.PROFESSIONAL:
                field_names += ("description",)
            for field_name in field_names:
                setattr(profile, field_name, self.cleaned_data[field_name])
            profile.save()

        return user
