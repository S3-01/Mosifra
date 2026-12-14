from django.contrib import admin

from .models import Cohort, CohortStudent


class CohortStudentInline(admin.TabularInline):
    model = CohortStudent
    extra = 0

    fields = ("first_name", "last_name", "email", "user", "created_at")

    readonly_fields = ("created_at",)


@admin.register(Cohort)
class CohortAdmin(admin.ModelAdmin):

    list_display = ("name", "institution", "start_year", "end_year", "created_at")

    list_filter = ("start_year", "end_year", "institution")

    search_fields = ("name",)

    readonly_fields = ( "created_at", "updated_at")

    inlines = [CohortStudentInline]


@admin.register(CohortStudent)
class CohortStudentAdmin(admin.ModelAdmin):

    list_display = ("first_name", "last_name", "email", "cohort", "user", "created_at")

    list_filter = ("cohort",)

    search_fields = ("first_name", "last_name", "email")

    readonly_fields = ("created_at",)

