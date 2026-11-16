from django import forms
from django.core.exceptions import ValidationError
from django_countries.fields import CountryField

from apps.accounts.models import User

class InstitutionCreationForm(forms.Form):
    organisation_name = forms.CharField(
        label='Organisation name',
        required=True,
        max_length=200
        )
    
    website = forms.URLField( 
        label='Website',
        required=False,
        )
    
    country = CountryField(blank_label='Select a country').formfield(label='Country')

    city = forms.CharField(
        label='City',
        required=True,
        max_length=200
        )

    address = forms.CharField(
        label='Address',
        required=True,
        max_length=300
    )

    first_name = forms.CharField(
        label='First name',
        required=True
    )

    last_name = forms.CharField(
        label='Last name',
        required=True  
    )

    email = forms.EmailField(
        label='Email',
        required=True
    )

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError("A user with that email already exists.")
        return email

    