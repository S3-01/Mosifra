from django import forms
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django_countries.fields import CountryField

from apps.accounts.models import User
from apps.institutions.models import Institution


class InstitutionCreationForm(forms.Form):
    organisation_name = forms.CharField(
        label=_('Organisation name'),
        required=True,
        max_length=150
    )

    website = forms.URLField(
        label=_('Website'),
        required=False,
    )

    country = CountryField(blank_label=_('Select a country')).formfield(label=_('Country'))

    city = forms.CharField(
        label=_('City'),
        required=True,
        max_length=200
    )

    address = forms.CharField(
        label=_('Address'),
        required=True,
        max_length=255
    )

    first_name = forms.CharField(
        label=_('First name'),
        required=True
    )

    last_name = forms.CharField(
        label=_('Last name'),
        required=True
    )

    email = forms.EmailField(
        label=_('Email'),
        required=True
    )

    def clean_email(self):
        """
        Refuse an email address that is already used by an account.

        :return: the email address of the manager.
        :rtype: str
        :raises ValidationError: if a user already has this email address.
        """
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError(_("A user with that email already exists."))
        return email


class InstitutionUpdateForm(forms.ModelForm):
    # 200 and not 255: the name is copied to the university profile of the manager.
    name = forms.CharField(
        label=_('Organisation name'),
        required=True,
        max_length=200
    )

    class Meta:
        model = Institution
        fields = ['name', 'website', 'country', 'city', 'address']
        labels = {
            'website': _('Website'),
            'country': _('Country'),
            'city': _('City'),
            'address': _('Address'),
        }
