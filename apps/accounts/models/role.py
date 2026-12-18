from django.db import models
from django.utils.translation import gettext_lazy as _


class Role(models.TextChoices):
    STUDENT = "student", _("Student")
    UNIVERSITY = "university", _("University")
    PROFESSIONAL = "professional", _("Professional")
    CITEF = "citef", _("CITEF")