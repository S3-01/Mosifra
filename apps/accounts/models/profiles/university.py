from django.db import models

from apps.accounts.models.profiles.base import OrganisationProfile


class University(OrganisationProfile):
    address = models.CharField(max_length=300, blank=True, default="")
