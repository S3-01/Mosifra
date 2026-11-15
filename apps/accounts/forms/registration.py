from django import forms
from django_countries import countries
from django_countries.fields import CountryField


class BaseRegistrationForm(forms.Form):
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(),
        required=True
    )
    password_confirmation = forms.CharField(
        label='Confirm your password',
        widget=forms.PasswordInput(),
        required=True
    )


class OrganisationRegistrationForm(BaseRegistrationForm):
    organisation_name = forms.CharField(
        label='Organisation name',
        max_length=200,
        required=True
    )
    country = CountryField(blank_label='Select a country').formfield(label='Country')
    city = forms.CharField(
        label='City',
        max_length=200,
        required=True
    )
    website = forms.CharField(
        label='Website',
        required=False
    )


class StudentRegistrationForm(BaseRegistrationForm):
    pass


class UniversityRegistrationForm(OrganisationRegistrationForm):
    pass


class ProfessionalRegistrationForm(OrganisationRegistrationForm):
    pass