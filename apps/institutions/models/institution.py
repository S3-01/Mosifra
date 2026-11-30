from django.conf import settings
from django.db import models
from django_countries.fields import CountryField


class Institution(models.Model):
    name = models.CharField(max_length=255)
    website = models.URLField(max_length=255, blank=True)
    country = CountryField()
    city = models.CharField(max_length=200)
    address = models.CharField(max_length=255)
    manager = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='institution',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "institution"
        verbose_name_plural = "institutions"

    def __str__(self):
        return self.name
