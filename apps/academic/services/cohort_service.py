from django.db import transaction

from apps.academic.models import Cohort


class CohortService:

    @staticmethod
    def get_cohorts(university):
        """
        Returns all cohorts belonging to a university.
        """
        return Cohort.objects.filter(university=university)

    @staticmethod
    def get_cohort(cohort_id, university):
        """
        Returns a specific cohort belonging to an university.
        """
        return Cohort.objects.get(id=cohort_id, university=university)

    @staticmethod
    @transaction.atomic
    def create_cohort(*, university, name, start_year, end_year, students=None, request=None):
        """
        Creates a new cohort for an university.
        """
        from apps.academic.services.student_import_service import StudentImportService

        cohort = Cohort(
            university=university,
            name=name,
            start_year=start_year,
            end_year=end_year
        )

        cohort.full_clean()
        cohort.save()

        if students:
            StudentImportService.import_students(
                cohort=cohort,
                students=students,
                request=request
            )

        return cohort

    @staticmethod
    @transaction.atomic
    def update_cohort(*, cohort_id, university, name, start_year, end_year):
        """
        Updates an existing cohort belonging to an university.
        """
        cohort = CohortService.get_cohort(
            cohort_id=cohort_id,
            university=university
        )

        cohort.name = name
        cohort.start_year = start_year
        cohort.end_year = end_year

        cohort.full_clean()
        cohort.save()

        return cohort

    @staticmethod
    @transaction.atomic
    def delete_cohort(cohort_id, university):
        """
        Deletes a cohort belonging to an university.
        """
        cohort = CohortService.get_cohort(
            cohort_id=cohort_id,
            university=university
        )

        cohort.delete()
