from typing import Any

from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django_countries.fields import CountryField


class BaseRegistrationForm(forms.Form):
    first_name = forms.CharField(
        label='First name',
        required=True
    )
    last_name = forms.CharField(
        label='Last name',
        required=True
    )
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

    def clean(self) -> dict[str, Any] | None:
        """
        Validate the password fields together.

        Adds an error on ``password_confirmation`` when the two passwords differ, otherwise
        runs the Django password validators on ``password``.

        :return: the cleaned data.
        :rtype: dict[str, Any] | None
        """
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirmation = cleaned_data.get('password_confirmation')

        if password and confirmation and password != confirmation:
            self.add_error('password_confirmation', 'Passwords do not match.')
        elif password:
            try:
                validate_password(password)
            except ValidationError as e:
                self.add_error('password', e)

        return cleaned_data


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
    website = forms.URLField(
        label='Website',
        required=False
    )


class StudentRegistrationForm(BaseRegistrationForm):
    pass


class UniversityRegistrationForm(OrganisationRegistrationForm):
    pass


class ProfessionalRegistrationForm(OrganisationRegistrationForm):
    pass