from uuid import uuid4

from django.conf import settings
from django.db import models


class MosifraProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="%(class)s",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True


class OrganizationProfile(MosifraProfile):
    organization_name = models.CharField(max_length=200)
    country = models.CharField(max_length=50)
    city = models.CharField(max_length=200)
    website = models.URLField(blank=True, default="")

    class Meta:
        abstract = True
