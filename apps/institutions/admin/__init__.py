from django.contrib import admin

from ..models import Institution


@admin.register(Institution)
class InstitutionAdmin(admin.ModelAdmin):
    list_display = ("name", "website", "city", "country", "address")
    search_fields = ("name", "website", "city", "address")
