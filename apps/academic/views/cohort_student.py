from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse, reverse_lazy
from django.utils.translation import gettext_lazy as _
from django.views.generic import DetailView, CreateView, View

from apps.academic.models import Cohort, CohortStudent
from apps.academic.forms.cohort_student import CohortStudentForm, StudentManualFormSet, \
    StudentCSVForm
from apps.academic.services.cohort_service import CohortService
from apps.academic.services.student_import_service import StudentImportService

from apps.academic.views.cohort import UniversityRequiredMixin


class CohortDetailView(UniversityRequiredMixin, DetailView):
    model = Cohort
    template_name = "academic/cohort_detail.html"
    context_object_name = "cohort"

    def get_object(self, queryset=None):
        try:
            return CohortService.get_cohort(
                self.kwargs["pk"],
                self.get_university()
            )
        except Cohort.DoesNotExist:
            raise Http404

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context["students"] = StudentImportService.get_students(
            self.object
        )

        return context


class CohortStudentCreateView(UniversityRequiredMixin, View):

    template_name = "academic/cohort_student_form.html"

    def get_cohort(self):
        try:
            return CohortService.get_cohort(
                self.kwargs["cohort_pk"],
                self.get_university()
            )
        except Cohort.DoesNotExist:
            raise Http404

    def get_session_key(self):
        return f"student_import_preview_{self.kwargs['cohort_pk']}"

    def get(self, request, *args, **kwargs):
        cohort = self.get_cohort()

        return render(
            request,
            self.template_name,
            {
                "cohort": cohort,
                "student_formset": StudentManualFormSet(prefix="students"),
                "csv_form": StudentCSVForm(),
            }
        )

    def post(self, request, *args, **kwargs):
        cohort = self.get_cohort()

        if request.POST.get("action") == "confirm":
            return self.confirm_import(cohort)

        formset = StudentManualFormSet(
            request.POST,
            prefix="students"
        )
        csv_form = StudentCSVForm(
            request.POST,
            request.FILES
        )

        if not formset.is_valid() or not csv_form.is_valid():
            return render(
                request,
                self.template_name,
                {
                    "cohort": cohort,
                    "student_formset": formset,
                    "csv_form": csv_form,
                }
            )

        manual_students = [
            student
            for student in formset.cleaned_data
            if student and not student.get("DELETE")
            and any(student.get(field) for field in ("first_name", "last_name", "email"))
        ]

        csv_file = csv_form.cleaned_data.get("csv_file")

        if not manual_students and not csv_file:
            csv_form.add_error(
                None,
                _("Please add at least one student or select a CSV file.")
            )

            return render(
                request,
                self.template_name,
                {
                    "cohort": cohort,
                    "student_formset": formset,
                    "csv_form": csv_form,
                }
            )

        try:
            preview = StudentImportService.preview_import(
                cohort=cohort,
                csv_file=csv_file,
                manual_students=manual_students
            )
        except ValidationError as error:
            csv_form.add_error("csv_file", error)

            return render(
                request,
                self.template_name,
                {
                    "cohort": cohort,
                    "student_formset": formset,
                    "csv_form": csv_form,
                }
            )

        request.session[self.get_session_key()] = {
            "students": preview["valid_students"],
        }

        return render(
            request,
            "academic/cohort_import_preview.html",
            {
                "preview": preview,
                "confirm_url": request.path,
                "back_url": reverse(
                    "academic:cohort-student-create",
                    kwargs={"cohort_pk": cohort.pk}
                ),
            }
        )

    def confirm_import(self, cohort):
        data = self.request.session.get(self.get_session_key())

        if not data:
            messages.error(
                self.request,
                _("Your preview has expired. Please try again.")
            )
            return HttpResponseRedirect(
                reverse(
                    "academic:cohort-detail",
                    kwargs={"pk": cohort.pk}
                )
            )

        try:
            imported = StudentImportService.import_students(
                cohort=cohort,
                students=data["students"],
                request=self.request,
            )
        except ValidationError as error:
            messages.error(self.request, error)
            return HttpResponseRedirect(
                reverse(
                    "academic:cohort-detail",
                    kwargs={"pk": cohort.pk}
                )
            )

        del self.request.session[self.get_session_key()]

        messages.success(
            self.request,
            _("%(count)s student(s) successfully imported.") % {
                "count": len(imported)
            }
        )

        return HttpResponseRedirect(
            reverse(
                "academic:cohort-detail",
                kwargs={"pk": cohort.pk}
            )
        )


class CohortStudentDeleteView(UniversityRequiredMixin, View):

    def post(self, request, cohort_pk, student_pk):
        try:
            cohort = CohortService.get_cohort(
                cohort_pk,
                self.get_university()
            )

            StudentImportService.delete_student(
                student_id=student_pk,
                cohort=cohort
            )

        except Cohort.DoesNotExist:
            raise Http404
        except CohortStudent.DoesNotExist:
            raise Http404

        messages.success(
            request,
            _("Student successfully removed.")
        )

        return HttpResponseRedirect(
            reverse(
                "academic:cohort-detail",
                kwargs={"pk": cohort_pk}
            )
        )

class CohortStudentResendInvitationView(UniversityRequiredMixin, View):

    def post(self, request, cohort_pk, student_pk):
        try:
            cohort = CohortService.get_cohort(
                cohort_pk,
                self.get_university(),
            )

            StudentImportService.resend_invitation(
                student_id=student_pk,
                cohort=cohort,
                request=request,
            )

        except Cohort.DoesNotExist:
            raise Http404
        except CohortStudent.DoesNotExist:
            raise Http404
        except ValidationError as error:
            messages.error(request, error)
            return HttpResponseRedirect(
                reverse(
                    "academic:cohort-detail",
                    kwargs={"pk": cohort_pk},
                )
            )

        messages.success(
            request,
            _("Invitation successfully resent."),
        )

        return HttpResponseRedirect(
            reverse(
                "academic:cohort-detail",
                kwargs={"pk": cohort_pk},
            )
        )
