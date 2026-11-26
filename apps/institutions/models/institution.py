from django.db import models


class Institution(models.Model):
    name = models.CharField("nom", max_length=255)
    domain = models.CharField("domaine", max_length=255)
    address = models.CharField("adresse", max_length=255)

    class Meta:
        ordering = ["name"]
        verbose_name = "institution"
        verbose_name_plural = "institutions"

    def __str__(self):
        return self.name
