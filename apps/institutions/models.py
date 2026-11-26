from django.db import models
from django.conf import settings
from django_countries.fields import CountryField

class Institution(models.Model):
    name = models.CharField(max_length=150)
    website = models.URLField(max_length=150, blank=True)
    country = CountryField()
    city = models.CharField(max_length=200)
    address = models.CharField(max_length=255)
    manager = models.OneToOneField(
    settings.AUTH_USER_MODEL,
    on_delete=models.PROTECT,
    related_name='institution',
    null=True,
    blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name
