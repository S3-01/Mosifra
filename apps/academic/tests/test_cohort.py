from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, University
from apps.academic.forms.cohort import CohortForm
from apps.academic.models import Cohort, CohortStudent
from apps.academic.services.cohort_service import CohortService


User = get_user_model()


class CohortModelTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="university@test.com",
            email="university@test.com",
            password="Test-password-123!",
            role=Role.UNIVERSITY,
        )
        self.university = University.objects.create(
            user=self.user,
            organisation_name="Test University",
            country="FR",
            city="Paris",
        )

    def test_create_cohort(self):
        cohort = Cohort.objects.create(
            university=self.university,
            name="BUT 3",
            start_year=2026,
            end_year=2027,
        )

        self.assertEqual(cohort.name, "BUT 3")
        self.assertEqual(cohort.university, self.university)

    def test_string_representation(self):
        cohort = Cohort.objects.create(
            university=self.university,
            name="BUT 3",
            start_year=2026,
            end_year=2027,
        )

        self.assertEqual(str(cohort), "BUT 3 (2026-2027)")

    def test_end_year_before_start_year_is_invalid(self):
        cohort = Cohort(
            university=self.university,
            name="BUT 3",
            start_year=2027,
            end_year=2026,
        )

        with self.assertRaises(ValidationError) as context:
            cohort.full_clean()

        self.assertIn("end_year", context.exception.message_dict)

    def test_cohort_name_must_be_unique_for_one_university(self):
        Cohort.objects.create(
            university=self.university,
            name="BUT 3",
            start_year=2026,
            end_year=2027,
        )
        cohort = Cohort(
            university=self.university,
            name="BUT 3",
            start_year=2027,
            end_year=2028,
        )

        with self.assertRaises(ValidationError):
            cohort.full_clean()

    def test_same_cohort_name_is_allowed_for_different_universities(self):
        other_user = User.objects.create_user(
            username="other-university@test.com",
            email="other-university@test.com",
            password="Test-password-123!",
            role=Role.UNIVERSITY,
        )
        other_university = University.objects.create(
            user=other_user,
            organisation_name="Other University",
            country="FR",
            city="Lyon",
        )
        Cohort.objects.create(
            university=self.university,
            name="BUT 3",
            start_year=2026,
            end_year=2027,
        )

        cohort = Cohort.objects.create(
            university=other_university,
            name="BUT 3",
            start_year=2026,
            end_year=2027,
        )

        self.assertEqual(cohort.name, "BUT 3")

    def test_cohorts_are_ordered_by_start_year_then_name(self):
        older = Cohort.objects.create(
            university=self.university,
            name="BUT 1",
            start_year=2025,
            end_year=2026,
        )
        newest = Cohort.objects.create(
            university=self.university,
            name="BUT 3",
            start_year=2027,
            end_year=2028,
        )
        same_year_first_alphabetically = Cohort.objects.create(
            university=self.university,
            name="BUT 2",
            start_year=2027,
            end_year=2028,
        )

        cohorts = list(Cohort.objects.filter(university=self.university))

        self.assertEqual(
            cohorts,
            [same_year_first_alphabetically, newest, older],
        )


class CohortStudentModelTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="university@test.com",
            email="university@test.com",
            password="Test-password-123!",
            role=Role.UNIVERSITY,
        )
        self.university = University.objects.create(
            user=self.user,
            organisation_name="Test University",
            country="FR",
            city="Paris",
        )
        self.cohort = Cohort.objects.create(
            university=self.university,
            name="BUT 3",
            start_year=2026,
            end_year=2027,
        )

    def test_create_cohort_student(self):
        student = CohortStudent.objects.create(
            cohort=self.cohort,
            first_name="Alice",
            last_name="Martin",
            email="alice@test.com",
        )

        self.assertEqual(student.cohort, self.cohort)
        self.assertEqual(str(student), "Alice Martin")

    def test_student_email_must_be_unique_inside_cohort(self):
        CohortStudent.objects.create(
            cohort=self.cohort,
            first_name="Alice",
            last_name="Martin",
            email="alice@test.com",
        )
        student = CohortStudent(
            cohort=self.cohort,
            first_name="Alice",
            last_name="Durand",
            email="alice@test.com",
        )

        with self.assertRaises(ValidationError):
            student.full_clean()

    def test_same_student_email_is_allowed_in_another_cohort(self):
        other_cohort = Cohort.objects.create(
            university=self.university,
            name="BUT 2",
            start_year=2025,
            end_year=2026,
        )
        CohortStudent.objects.create(
            cohort=self.cohort,
            first_name="Alice",
            last_name="Martin",
            email="alice@test.com",
        )

        student = CohortStudent.objects.create(
            cohort=other_cohort,
            first_name="Alice",
            last_name="Martin",
            email="alice@test.com",
        )

        self.assertEqual(student.email, "alice@test.com")

    def test_account_status_is_pending_without_user(self):
        student = CohortStudent.objects.create(
            cohort=self.cohort,
            first_name="Alice",
            last_name="Martin",
            email="alice@test.com",
        )

        self.assertEqual(
            student.account_status,
            CohortStudent.AccountStatus.PENDING,
        )

    def test_account_status_is_active_with_active_user(self):
        student_user = User.objects.create_user(
            username="alice@test.com",
            email="alice@test.com",
            password="Test-password-123!",
            role=Role.STUDENT,
            is_active=True,
        )
        student = CohortStudent.objects.create(
            cohort=self.cohort,
            user=student_user,
            first_name="Alice",
            last_name="Martin",
            email="alice@test.com",
        )

        self.assertEqual(
            student.account_status,
            CohortStudent.AccountStatus.ACTIVE,
        )

    def test_account_status_is_deactivated_with_deactivation_reason(self):
        student_user = User.objects.create_user(
            username="alice@test.com",
            email="alice@test.com",
            password="Test-password-123!",
            role=Role.STUDENT,
            is_active=False,
            deactivation_reason=User.DeactivationReason.ADMINISTRATIVE,
        )
        student = CohortStudent.objects.create(
            cohort=self.cohort,
            user=student_user,
            first_name="Alice",
            last_name="Martin",
            email="alice@test.com",
        )

        self.assertEqual(
            student.account_status,
            CohortStudent.AccountStatus.DEACTIVATED,
        )


class CohortFormTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="university@test.com",
            email="university@test.com",
            password="Test-password-123!",
            role=Role.UNIVERSITY,
        )
        self.university = University.objects.create(
            user=self.user,
            organisation_name="Test University",
            country="FR",
            city="Paris",
        )

    def test_valid_form(self):
        form = CohortForm(
            data={
                "name": "BUT 3",
                "start_year": 2026,
                "end_year": 2027,
            },
            university=self.university,
        )

        self.assertTrue(form.is_valid())

    def test_invalid_year_range(self):
        form = CohortForm(
            data={
                "name": "BUT 3",
                "start_year": 2027,
                "end_year": 2026,
            },
            university=self.university,
        )

        self.assertFalse(form.is_valid())
        self.assertIn("end_year", form.errors)

    def test_university_is_assigned_to_form_instance(self):
        form = CohortForm(university=self.university)

        self.assertEqual(form.instance.university, self.university)


class CohortServiceTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="university@test.com",
            email="university@test.com",
            password="Test-password-123!",
            role=Role.UNIVERSITY,
        )
        self.university = University.objects.create(
            user=self.user,
            organisation_name="Test University",
            country="FR",
            city="Paris",
        )

    def test_get_cohorts_returns_only_university_cohorts(self):
        cohort = CohortService.create_cohort(
            university=self.university,
            name="BUT 3",
            start_year=2026,
            end_year=2027,
        )

        cohorts = CohortService.get_cohorts(self.university)

        self.assertEqual(list(cohorts), [cohort])

    def test_get_cohort_returns_cohort_of_university(self):
        cohort = CohortService.create_cohort(
            university=self.university,
            name="BUT 3",
            start_year=2026,
            end_year=2027,
        )

        result = CohortService.get_cohort(cohort.pk, self.university)

        self.assertEqual(result, cohort)

    def test_get_cohort_does_not_return_cohort_of_another_university(self):
        other_user = User.objects.create_user(
            username="other-university@test.com",
            email="other-university@test.com",
            password="Test-password-123!",
            role=Role.UNIVERSITY,
        )
        other_university = University.objects.create(
            user=other_user,
            organisation_name="Other University",
            country="FR",
            city="Lyon",
        )
        cohort = CohortService.create_cohort(
            university=other_university,
            name="BUT 3",
            start_year=2026,
            end_year=2027,
        )

        with self.assertRaises(Cohort.DoesNotExist):
            CohortService.get_cohort(cohort.pk, self.university)

    def test_create_cohort(self):
        cohort = CohortService.create_cohort(
            university=self.university,
            name="BUT 3",
            start_year=2026,
            end_year=2027,
        )

        self.assertTrue(
            Cohort.objects.filter(
                pk=cohort.pk,
                university=self.university,
            ).exists()
        )

    def test_update_cohort(self):
        cohort = CohortService.create_cohort(
            university=self.university,
            name="BUT 2",
            start_year=2025,
            end_year=2026,
        )

        updated_cohort = CohortService.update_cohort(
            cohort_id=cohort.pk,
            university=self.university,
            name="BUT 3",
            start_year=2026,
            end_year=2027,
        )

        self.assertEqual(updated_cohort.name, "BUT 3")
        self.assertEqual(updated_cohort.start_year, 2026)
        self.assertEqual(updated_cohort.end_year, 2027)

    def test_delete_cohort(self):
        cohort = CohortService.create_cohort(
            university=self.university,
            name="BUT 3",
            start_year=2026,
            end_year=2027,
        )

        CohortService.delete_cohort(cohort.pk, self.university)

        self.assertFalse(Cohort.objects.filter(pk=cohort.pk).exists())


class CohortViewTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="university@test.com",
            email="university@test.com",
            password="Test-password-123!",
            role=Role.UNIVERSITY,
        )
        self.university = University.objects.create(
            user=self.user,
            organisation_name="Test University",
            country="FR",
            city="Paris",
        )
        self.client.force_login(self.user)

    def test_cohort_list_displays_only_current_university_cohorts(self):
        cohort = Cohort.objects.create(
            university=self.university,
            name="BUT 3",
            start_year=2026,
            end_year=2027,
        )

        response = self.client.get(reverse("academic:cohort-list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, cohort.name)
        self.assertEqual(list(response.context["cohorts"]), [cohort])

    def test_cohort_create_page_is_accessible(self):
        response = self.client.get(reverse("academic:cohort-create"))

        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.context["form"], CohortForm)

    def test_cohort_detail_is_accessible(self):
        cohort = Cohort.objects.create(
            university=self.university,
            name="BUT 3",
            start_year=2026,
            end_year=2027,
        )

        response = self.client.get(
            reverse("academic:cohort-detail", kwargs={"pk": cohort.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["cohort"], cohort)

    def test_cohort_from_another_university_returns_404(self):
        other_user = User.objects.create_user(
            username="other-university@test.com",
            email="other-university@test.com",
            password="Test-password-123!",
            role=Role.UNIVERSITY,
        )
        other_university = University.objects.create(
            user=other_user,
            organisation_name="Other University",
            country="FR",
            city="Lyon",
        )
        cohort = Cohort.objects.create(
            university=other_university,
            name="BUT 3",
            start_year=2026,
            end_year=2027,
        )

        response = self.client.get(
            reverse("academic:cohort-detail", kwargs={"pk": cohort.pk})
        )

        self.assertEqual(response.status_code, 404)

    def test_user_without_university_cannot_access_cohort_list(self):
        student = User.objects.create_user(
            username="student@test.com",
            email="student@test.com",
            password="Test-password-123!",
            role=Role.STUDENT,
        )
        self.client.force_login(student)

        response = self.client.get(reverse("academic:cohort-list"))

        self.assertEqual(response.status_code, 403)
