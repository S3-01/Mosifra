from django.conf import settings
from django.db import models
from django_countries.fields import CountryField


class MosifraProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="%(class)s",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True


class OrganisationProfile(MosifraProfile):
    organisation_name = models.CharField(max_length=200)
    country = CountryField()
    city = models.CharField(max_length=200)
    website = models.URLField(blank=True, default="")

    class Meta:
        abstract = True
