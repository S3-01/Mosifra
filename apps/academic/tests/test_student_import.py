from datetime import datetime, timedelta
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import Role, University
from apps.academic.forms.cohort_student import CohortStudentForm
from apps.academic.models import Cohort, CohortStudent
from apps.academic.services.student_import_service import StudentImportService
from django.contrib.auth import get_user_model


User = get_user_model()


class StudentImportServiceTests(TestCase):

    def setUp(self):
        self.university_user = User.objects.create_user(
            username="university@test.com",
            email="university@test.com",
            password="Test-password-123!",
            role=Role.UNIVERSITY,
        )
        self.university = University.objects.create(
            user=self.university_user,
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

    def make_csv(self, content, name="students.csv"):
        return SimpleUploadedFile(
            name,
            content.encode("utf-8"),
            content_type="text/csv",
        )

    def test_get_students_returns_students_sorted_by_name(self):
        second = CohortStudent.objects.create(
            cohort=self.cohort,
            first_name="Bob",
            last_name="Durand",
            email="bob@test.com",
        )
        first = CohortStudent.objects.create(
            cohort=self.cohort,
            first_name="Alice",
            last_name="Martin",
            email="alice@test.com",
        )

        students = StudentImportService.get_students(self.cohort)

        self.assertEqual(list(students), [second, first])

    def test_parse_csv_with_comma_separator(self):
        csv_file = self.make_csv(
            "first_name,last_name,email\nAlice,Martin,alice@test.com\n"
        )

        students = StudentImportService.parse_csv(csv_file)

        self.assertEqual(
            students,
            [{
                "first_name": "Alice",
                "last_name": "Martin",
                "email": "alice@test.com",
                "line": 2,
            }],
        )

    def test_parse_csv_with_semicolon_separator_and_utf8_bom(self):
        csv_file = SimpleUploadedFile(
            "students.csv",
            b"\xef\xbb\xbffirst_name;last_name;email\nAlice;Martin;alice@test.com\n",
            content_type="text/csv",
        )

        students = StudentImportService.parse_csv(csv_file)

        self.assertEqual(students[0]["first_name"], "Alice")
        self.assertEqual(students[0]["email"], "alice@test.com")

    def test_parse_csv_rejects_file_with_wrong_extension(self):
        csv_file = self.make_csv(
            "first_name,last_name,email\nAlice,Martin,alice@test.com\n",
            name="students.txt",
        )

        with self.assertRaises(ValidationError):
            StudentImportService.parse_csv(csv_file)

    def test_parse_csv_rejects_empty_file(self):
        csv_file = self.make_csv("")

        with self.assertRaises(ValidationError):
            StudentImportService.parse_csv(csv_file)

    def test_parse_csv_rejects_invalid_encoding(self):
        csv_file = SimpleUploadedFile(
            "students.csv",
            b"\xff\xfe\xfd",
            content_type="text/csv",
        )

        with self.assertRaises(ValidationError):
            StudentImportService.parse_csv(csv_file)

    def test_parse_csv_rejects_missing_headers(self):
        csv_file = self.make_csv("firstname,lastname,email\nAlice,Martin,alice@test.com\n")

        with self.assertRaises(ValidationError):
            StudentImportService.parse_csv(csv_file)

    def test_parse_csv_rejects_file_larger_than_limit(self):
        csv_file = SimpleUploadedFile(
            "students.csv",
            b"a" * (StudentImportService.MAX_FILE_SIZE + 1),
            content_type="text/csv",
        )

        with self.assertRaises(ValidationError):
            StudentImportService.parse_csv(csv_file)

    def test_preview_import_returns_valid_manual_students(self):
        preview = StudentImportService.preview_import(
            cohort=self.cohort,
            manual_students=[{
                "first_name": " Alice ",
                "last_name": " Martin ",
                "email": " ALICE@TEST.COM ",
            }],
        )

        self.assertEqual(
            preview["valid_students"],
            [{
                "first_name": "Alice",
                "last_name": "Martin",
                "email": "alice@test.com",
            }],
        )
        self.assertEqual(preview["errors"], [])

    def test_preview_import_reports_missing_fields(self):
        preview = StudentImportService.preview_import(
            manual_students=[{
                "first_name": "Alice",
                "last_name": "",
                "email": "alice@test.com",
            }],
        )

        self.assertEqual(len(preview["errors"]), 1)
        self.assertEqual(preview["valid_students"], [])

    def test_preview_import_reports_invalid_email(self):
        preview = StudentImportService.preview_import(
            manual_students=[{
                "first_name": "Alice",
                "last_name": "Martin",
                "email": "invalid-email",
            }],
        )

        self.assertEqual(len(preview["errors"]), 1)
        self.assertEqual(preview["valid_students"], [])

    def test_preview_import_reports_duplicate_emails_in_input(self):
        preview = StudentImportService.preview_import(
            manual_students=[
                {
                    "first_name": "Alice",
                    "last_name": "Martin",
                    "email": "alice@test.com",
                },
                {
                    "first_name": "Alice",
                    "last_name": "Durand",
                    "email": "ALICE@test.com",
                },
            ],
        )

        self.assertEqual(len(preview["valid_students"]), 1)
        self.assertEqual(len(preview["duplicates"]), 1)

    def test_preview_import_reports_students_already_in_cohort(self):
        CohortStudent.objects.create(
            cohort=self.cohort,
            first_name="Alice",
            last_name="Martin",
            email="alice@test.com",
        )

        preview = StudentImportService.preview_import(
            cohort=self.cohort,
            manual_students=[{
                "first_name": "Alice",
                "last_name": "Martin",
                "email": "ALICE@test.com",
            }],
        )

        self.assertEqual(preview["already_exists"][0]["email"], "ALICE@test.com")
        self.assertEqual(preview["valid_students"], [])

    def test_preview_import_combines_manual_and_csv_students(self):
        csv_file = self.make_csv(
            "first_name,last_name,email\nBob,Durand,bob@test.com\n"
        )

        preview = StudentImportService.preview_import(
            manual_students=[{
                "first_name": "Alice",
                "last_name": "Martin",
                "email": "alice@test.com",
            }],
            csv_file=csv_file,
        )

        self.assertEqual(len(preview["valid_students"]), 2)

    def test_import_students_creates_cohort_students(self):
        students = StudentImportService.import_students(
            cohort=self.cohort,
            students=[{
                "first_name": "Alice",
                "last_name": "Martin",
                "email": "ALICE@test.com",
            }],
        )

        self.assertEqual(len(students), 1)
        self.assertEqual(students[0].email, "alice@test.com")
        self.assertIsNone(students[0].user)

    def test_import_students_links_existing_student_account(self):
        student_user = User.objects.create_user(
            username="alice@test.com",
            email="alice@test.com",
            password="Test-password-123!",
            role=Role.STUDENT,
        )

        imported = StudentImportService.import_students(
            cohort=self.cohort,
            students=[{
                "first_name": "Alice",
                "last_name": "Martin",
                "email": "alice@test.com",
            }],
        )

        self.assertEqual(imported[0].user, student_user)

    def test_import_students_rejects_non_student_account(self):
        User.objects.create_user(
            username="alice@test.com",
            email="alice@test.com",
            password="Test-password-123!",
            role=Role.PROFESSIONAL,
        )

        with self.assertRaises(ValidationError):
            StudentImportService.import_students(
                cohort=self.cohort,
                students=[{
                    "first_name": "Alice",
                    "last_name": "Martin",
                    "email": "alice@test.com",
                }],
            )

        self.assertFalse(
            CohortStudent.objects.filter(
                cohort=self.cohort,
                email="alice@test.com",
            ).exists()
        )

    def test_import_students_reactivates_account_removed_from_cohort(self):
        student_user = User.objects.create_user(
            username="alice@test.com",
            email="alice@test.com",
            password="Test-password-123!",
            role=Role.STUDENT,
            is_active=False,
            deactivation_reason=User.DeactivationReason.COHORT_REMOVAL,
            deactivated_at=timezone.now(),
            scheduled_deletion_at=timezone.now() + timedelta(days=10),
        )

        imported = StudentImportService.import_students(
            cohort=self.cohort,
            students=[{
                "first_name": "Alice",
                "last_name": "Martin",
                "email": "alice@test.com",
            }],
        )

        student_user.refresh_from_db()

        self.assertEqual(imported[0].user, student_user)
        self.assertTrue(student_user.is_active)
        self.assertEqual(student_user.deactivation_reason, "")
        self.assertIsNone(student_user.deactivated_at)
        self.assertIsNone(student_user.scheduled_deletion_at)

    def test_import_students_does_not_reactivate_administratively_deactivated_account(self):
        User.objects.create_user(
            username="alice@test.com",
            email="alice@test.com",
            password="Test-password-123!",
            role=Role.STUDENT,
            is_active=False,
            deactivation_reason=User.DeactivationReason.ADMINISTRATIVE,
        )

        with self.assertRaises(ValidationError):
            StudentImportService.import_students(
                cohort=self.cohort,
                students=[{
                    "first_name": "Alice",
                    "last_name": "Martin",
                    "email": "alice@test.com",
                }],
            )

    def test_create_student_creates_one_student(self):
        student = StudentImportService.create_student(
            cohort=self.cohort,
            first_name="Alice",
            last_name="Martin",
            email="alice@test.com",
        )

        self.assertEqual(student.cohort, self.cohort)
        self.assertEqual(student.email, "alice@test.com")

    def test_create_student_rejects_existing_student(self):
        CohortStudent.objects.create(
            cohort=self.cohort,
            first_name="Alice",
            last_name="Martin",
            email="alice@test.com",
        )

        with self.assertRaises(ValidationError):
            StudentImportService.create_student(
                cohort=self.cohort,
                first_name="Alice",
                last_name="Martin",
                email="alice@test.com",
            )

    def test_deactivate_student_updates_account(self):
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

        result = StudentImportService.deactivate_student(
            student_id=student.pk,
            cohort=self.cohort,
        )
        student_user.refresh_from_db()

        self.assertEqual(result, student_user)
        self.assertFalse(student_user.is_active)
        self.assertEqual(
            student_user.deactivation_reason,
            User.DeactivationReason.ADMINISTRATIVE,
        )
        self.assertIsNotNone(student_user.deactivated_at)

    def test_deactivate_student_rejects_already_deactivated_account(self):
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

        with self.assertRaises(ValidationError):
            StudentImportService.deactivate_student(
                student_id=student.pk,
                cohort=self.cohort,
            )

    def test_activate_student_updates_account(self):
        student_user = User.objects.create_user(
            username="alice@test.com",
            email="alice@test.com",
            password="Test-password-123!",
            role=Role.STUDENT,
            is_active=False,
            deactivation_reason=User.DeactivationReason.ADMINISTRATIVE,
            deactivated_at=timezone.now(),
            scheduled_deletion_at=timezone.now() + timedelta(days=10),
        )
        student = CohortStudent.objects.create(
            cohort=self.cohort,
            user=student_user,
            first_name="Alice",
            last_name="Martin",
            email="alice@test.com",
        )

        result = StudentImportService.activate_student(
            student_id=student.pk,
            cohort=self.cohort,
        )
        student_user.refresh_from_db()

        self.assertEqual(result, student_user)
        self.assertTrue(student_user.is_active)
        self.assertEqual(student_user.deactivation_reason, "")
        self.assertIsNone(student_user.deactivated_at)
        self.assertIsNone(student_user.scheduled_deletion_at)

    def test_activate_student_rejects_already_active_account(self):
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

        with self.assertRaises(ValidationError):
            StudentImportService.activate_student(
                student_id=student.pk,
                cohort=self.cohort,
            )

    def test_student_without_account_cannot_be_activated_or_deactivated(self):
        student = CohortStudent.objects.create(
            cohort=self.cohort,
            first_name="Alice",
            last_name="Martin",
            email="alice@test.com",
        )

        with self.assertRaises(ValidationError):
            StudentImportService.activate_student(
                student_id=student.pk,
                cohort=self.cohort,
            )

        with self.assertRaises(ValidationError):
            StudentImportService.deactivate_student(
                student_id=student.pk,
                cohort=self.cohort,
            )

    def test_delete_student_deactivates_account_when_it_has_no_other_cohort(self):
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

        StudentImportService.delete_student(
            student_id=student.pk,
            cohort=self.cohort,
        )
        student_user.refresh_from_db()

        self.assertFalse(CohortStudent.objects.filter(pk=student.pk).exists())
        self.assertFalse(student_user.is_active)
        self.assertEqual(
            student_user.deactivation_reason,
            User.DeactivationReason.COHORT_REMOVAL,
        )
        self.assertIsNotNone(student_user.scheduled_deletion_at)

    def test_delete_student_keeps_account_active_when_linked_to_another_cohort(self):
        other_cohort = Cohort.objects.create(
            university=self.university,
            name="BUT 2",
            start_year=2025,
            end_year=2026,
        )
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
        CohortStudent.objects.create(
            cohort=other_cohort,
            user=student_user,
            first_name="Alice",
            last_name="Martin",
            email="alice@test.com",
        )

        StudentImportService.delete_student(
            student_id=student.pk,
            cohort=self.cohort,
        )
        student_user.refresh_from_db()

        self.assertTrue(student_user.is_active)
        self.assertEqual(
            student_user.deactivation_reason,
            "",
        )

    def test_get_deletion_date_returns_date_six_months_later(self):
        with patch(
            "apps.academic.services.student_import_service.timezone.now"
        ) as mocked_now:
            mocked_now.return_value = datetime(
                2026, 8, 31, 12, 0, tzinfo=timezone.get_current_timezone()
            )

            deletion_date = StudentImportService.get_deletion_date()

        self.assertEqual(deletion_date.year, 2027)
        self.assertEqual(deletion_date.month, 2)
        self.assertEqual(deletion_date.day, 28)


class CohortStudentFormTests(TestCase):

    def test_valid_form(self):
        form = CohortStudentForm(data={
            "first_name": "Alice",
            "last_name": "Martin",
            "email": "alice@test.com",
        })

        self.assertTrue(form.is_valid())

    def test_invalid_email(self):
        form = CohortStudentForm(data={
            "first_name": "Alice",
            "last_name": "Martin",
            "email": "invalid-email",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)
