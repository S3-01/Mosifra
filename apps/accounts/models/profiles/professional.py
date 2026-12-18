from django.db import models

from apps.accounts.models.profiles.base_profiles import OrganisationProfile


class Professional(OrganisationProfile):
    description = models.TextField(blank=True, default="")
