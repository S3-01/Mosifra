import csv
import io
from calendar import monthrange

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.utils.translation import gettext_lazy as _
from django.utils import timezone

from apps.academic.models import CohortStudent
from apps.accounts.models import Role, User
from apps.accounts.services.invitation_service import InvitationService


class StudentImportService:

    REQUIRED_HEADERS = {"first_name", "last_name", "email"}
    MAX_FILE_SIZE = 5 * 1024 * 1024

    @staticmethod
    @transaction.atomic
    def resend_invitation(*, student_id, cohort, request):
        student = CohortStudent.objects.select_for_update().get(
            id=student_id,
            cohort=cohort,
        )

        if student.user_id is not None:
            raise ValidationError(
                _("This student already has an account.")
            )

        if User.objects.filter(email__iexact=student.email).exists():
            raise ValidationError(
                _("An account already exists for this email address.")
            )

        transaction.on_commit(
            lambda: InvitationService.send_invitation(
                request,
                student.email,
                Role.STUDENT,
            )
        )

        return student

    @staticmethod
    def get_students(cohort):
        return CohortStudent.objects.filter(
            cohort=cohort
        ).select_related("user").order_by("last_name", "first_name")

    @staticmethod
    @transaction.atomic
    def deactivate_student(*, student_id, cohort):
        user = StudentImportService.get_user_from_cohort(cohort, student_id)

        if not user.is_active:
            raise ValidationError(_("This student account is already deactivated."))

        user.is_active = False
        user.deactivation_reason = User.DeactivationReason.ADMINISTRATIVE
        user.deactivated_at = timezone.now()

        user.save(update_fields=[
            "is_active",
            "deactivation_reason",
            "deactivated_at"
        ])

        return user

    @staticmethod
    @transaction.atomic
    def activate_student(*, student_id, cohort):
        user = StudentImportService.get_user_from_cohort(cohort, student_id)

        if user.is_active:
            raise ValidationError(_("This student account is already active."))

        user.is_active = True
        user.deactivation_reason = ""
        user.deactivated_at = None
        user.scheduled_deletion_at = None

        user.save(update_fields=[
            "is_active",
            "deactivation_reason",
            "deactivated_at",
            "scheduled_deletion_at"
        ])

        return user

    @staticmethod
    def get_user_from_cohort(cohort, student_id) -> User:
        """Return the (locked) user linked to a cohort student, whatever
        its active state. Callers check ``is_active`` themselves."""
        student = CohortStudent.objects.select_for_update().get(
            id=student_id,
            cohort=cohort
        )

        user = None
        if student.user_id is not None:
            user = User.objects.select_for_update().filter(
                pk=student.user_id
            ).first()

        if user is None:
            raise ValidationError(_("This student has no account yet."))

        return user

    @staticmethod
    @transaction.atomic
    def create_student(*, cohort, first_name, last_name, email):
        result = StudentImportService.preview_import(
            cohort=cohort,
            manual_students=[{
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
            }]
        )

        if result["errors"] or result["duplicates"] or result["already_exists"]:
            raise ValidationError(
                _("This student cannot be added.")
            )

        return StudentImportService.import_students(
            cohort=cohort,
            students=result["valid_students"]
        )[0]

    @staticmethod
    @transaction.atomic
    def delete_student(*, student_id, cohort):
        student = CohortStudent.objects.select_for_update().get(
            id=student_id,
            cohort=cohort
        )

        user = student.user
        has_other_cohort = (user is not None and
                            CohortStudent.objects.filter(user=user).exclude(pk=student.pk).exists())

        if (user and not has_other_cohort and
                user.deactivation_reason != User.DeactivationReason.ADMINISTRATIVE):

            user.is_active = False
            user.deactivation_reason = User.DeactivationReason.COHORT_REMOVAL
            user.deactivated_at = timezone.now()
            user.scheduled_deletion_at = StudentImportService.get_deletion_date()

            user.save(update_fields=[
                "is_active",
                "deactivation_reason",
                "deactivated_at",
                "scheduled_deletion_at"
            ])

        student.delete()

    @staticmethod
    def parse_csv(uploaded_file):
        if uploaded_file.size > StudentImportService.MAX_FILE_SIZE:
            raise ValidationError(_("The CSV file must not exceed 5 MB."))

        if not uploaded_file.name.lower().endswith(".csv"):
            raise ValidationError(_("Only CSV files are accepted."))

        try:
            content = uploaded_file.read().decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ValidationError(
                _("The CSV file must use UTF-8 encoding.")
            )

        if not content.strip():
            raise ValidationError(_("The CSV file is empty."))

        sample = content[:2048]
        delimiter = ";" if sample.count(";") > sample.count(",") else ","

        reader = csv.DictReader(
            io.StringIO(content),
            delimiter=delimiter
        )

        headers = {
            header.strip().lower()
            for header in (reader.fieldnames or [])
            if header
        }

        if not StudentImportService.REQUIRED_HEADERS.issubset(headers):
            raise ValidationError(
                _("The CSV must contain first_name, last_name and email columns.")
            )

        rows = []

        for row_number, row in enumerate(reader, start=2):
            normalized_row = {
                (key or "").strip().lower(): (value or "").strip()
                for key, value in row.items()
            }

            rows.append({
                "first_name": normalized_row.get("first_name", ""),
                "last_name": normalized_row.get("last_name", ""),
                "email": normalized_row.get("email", ""),
                "line": row_number,
            })

        return rows

    @staticmethod
    def preview_import(*, cohort=None, csv_file=None, manual_students=None):
        rows = []

        for student in manual_students or []:
            rows.append({
                "first_name": student.get("first_name", "").strip(),
                "last_name": student.get("last_name", "").strip(),
                "email": student.get("email", "").strip(),
                "source": "manual",
            })

        if csv_file:
            csv_rows = StudentImportService.parse_csv(csv_file)

            for row in csv_rows:
                row["source"] = "csv"
                rows.append(row)

        valid_students = []
        errors = []
        duplicates = []
        already_exists = []

        seen_emails = set()

        existing_emails = set()

        if cohort is not None:
            existing_emails = {
                email.lower()
                for email in CohortStudent.objects.filter(
                    cohort=cohort
                ).values_list("email", flat=True)
            }

        for row in rows:
            first_name = row["first_name"]
            last_name = row["last_name"]
            email = row["email"].strip().lower()

            line = row.get("line")
            source = row["source"]

            if not first_name or not last_name or not email:
                errors.append({
                    **row,
                    "reason": _("First name, last name and email are required."),
                })
                continue

            try:
                validate_email(email)
            except ValidationError:
                errors.append({
                    **row,
                    "reason": _("Invalid email address."),
                })
                continue

            if email in seen_emails:
                duplicates.append(row)
                continue

            seen_emails.add(email)

            if email in existing_emails:
                already_exists.append(row)
                continue

            valid_students.append({
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
            })

        return {
            "valid_students": valid_students,
            "errors": errors,
            "duplicates": duplicates,
            "already_exists": already_exists,
        }

    @staticmethod
    @transaction.atomic
    def import_students(*, cohort, students, request=None):
        imported_students = []
        invitations = []

        for data in students:
            email = data["email"].strip().lower()

            user = User.objects.select_for_update().filter(
                email__iexact=email
            ).first()

            if user:
                if user.role != Role.STUDENT:
                    raise ValidationError(
                        _("This email address belongs to a non-student account.")
                    )

                if not user.is_active:
                    if user.deactivation_reason == User.DeactivationReason.COHORT_REMOVAL:
                        user.is_active = True
                        user.deactivation_reason = ""
                        user.deactivated_at = None
                        user.scheduled_deletion_at = None

                        user.save(update_fields=[
                            "is_active",
                            "deactivation_reason",
                            "deactivated_at",
                            "scheduled_deletion_at"
                        ])

                    elif user.deactivation_reason:
                        raise ValidationError(
                            _("This account cannot be reactivated automatically.")
                        )

            else:
                invitations.append(email)

            student = CohortStudent(
                cohort=cohort,
                user=user,
                first_name=data["first_name"].strip(),
                last_name=data["last_name"].strip(),
                email=email
            )

            student.full_clean()
            student.save()

            imported_students.append(student)

        if request:
            for email in invitations:
                transaction.on_commit(
                    lambda email=email: InvitationService.send_invitation(
                        request,
                        email,
                        Role.STUDENT
                    )
                )

        return imported_students

    @staticmethod
    def get_deletion_date():
        now = timezone.now()

        month = now.month - 1 + 6
        year = now.year + month // 12
        month = month % 12 + 1
        day = min(now.day, monthrange(year, month)[1])

        return now.replace(year=year, month=month, day=day)
