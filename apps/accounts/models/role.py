from django.db import models


class Role(models.TextChoices):
    STUDENT = "student"
    UNIVERSITY = "university"
    PROFESSIONAL = "professional"
    CITEF = "citef"