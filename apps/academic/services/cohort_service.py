from django.db import transaction

from apps.academic.models import Cohort


class CohortService:

    @staticmethod
    def get_cohorts(institution):
        """
        Returns all cohorts belonging to an institution.
        """
        return Cohort.objects.filter(institution=institution)

    @staticmethod
    def get_cohort(cohort_id, institution):
        """
        Returns a specific cohort belonging to an institution.
        """
        return Cohort.objects.get(id=cohort_id, institution=institution)

    @staticmethod
    @transaction.atomic
    def create_cohort(*, institution, name, start_year, end_year):
        """
        Creates a new cohort for an institution.
        """
        cohort = Cohort(
            institution=institution,
            name=name,
            start_year=start_year,
            end_year=end_year
        )

        cohort.full_clean()
        cohort.save()

        return cohort

    @staticmethod
    @transaction.atomic
    def update_cohort(*, cohort_id, institution, name, start_year, end_year):
        """
        Updates an existing cohort belonging to an institution.
        """
        cohort = CohortService.get_cohort(
            cohort_id=cohort_id,
            institution=institution
        )

        cohort.name = name
        cohort.start_year = start_year
        cohort.end_year = end_year

        cohort.full_clean()
        cohort.save()

        return cohort

    @staticmethod
    @transaction.atomic
    def delete_cohort(cohort_id, institution):
        """
        Deletes a cohort belonging to an institution.
        """
        cohort = CohortService.get_cohort(
            cohort_id=cohort_id,
            institution=institution
        )

        cohort.delete()
