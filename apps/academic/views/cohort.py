from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponseRedirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.translation import gettext_lazy as _
from django.db import transaction
from django.shortcuts import render
from django.urls import reverse

from apps.accounts.models import University
from apps.academic.forms.cohort import CohortForm
from apps.academic.models import Cohort, CohortStudent
from apps.academic.services.cohort_service import CohortService
from apps.academic.forms.cohort_student import StudentManualFormSet
from apps.academic.services.student_import_service import StudentImportService


class UniversityRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):

    def get_university(self):
        try:
            return self.request.user.university
        except University.DoesNotExist:
            return None

    def test_func(self):
        return self.get_university() is not None


class CohortListView(UniversityRequiredMixin, ListView):
    model = Cohort
    template_name = "academic/cohort_list.html"
    context_object_name = "cohorts"

    def get_queryset(self):
        return CohortService.get_cohorts(
            university=self.get_university()
        )


class CohortCreateView(UniversityRequiredMixin, CreateView):
    model = Cohort
    form_class = CohortForm
    template_name = "academic/cohort_form.html"
    success_url = reverse_lazy("academic:cohort-list")

    SESSION_KEY = "cohort_creation_preview"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        if "student_formset" not in context:
            context["student_formset"] = StudentManualFormSet(
                prefix="students"
            )

        return context

    def post(self, request, *args, **kwargs):
        self.object = None

        if "remove_student" in request.POST:
            return self.remove_student(request)

        if request.POST.get("action") == "confirm":
            return self.confirm_creation()

        return self.preview_creation()

    def preview_creation(self):
        form = self.get_form()

        if not form.is_valid():
            return self.render_to_response(self.get_context_data(form=form))

        try:
            preview = StudentImportService.preview_import(
                csv_file=form.cleaned_data.get("csv_file")
            )
        except ValidationError as error:
            form.add_error("csv_file", error)
            return self.render_to_response(self.get_context_data(form=form))

        cohort_data = {
            "name": form.cleaned_data["name"],
            "start_year": form.cleaned_data["start_year"],
            "end_year": form.cleaned_data["end_year"],
        }

        self.request.session[self.SESSION_KEY] = {
            "cohort": cohort_data,
            "students": preview["valid_students"],
            "errors": preview["errors"],
            "duplicates": preview["duplicates"],
            "already_exists": preview["already_exists"],
        }

        return self.render_preview()

    def render_preview(self):
        data = self.request.session.get(self.SESSION_KEY)

        if not data:
            return HttpResponseRedirect(self.get_success_url())

        preview = {
            "valid_students": data["students"],
            "errors": data["errors"],
            "duplicates": data["duplicates"],
            "already_exists": data["already_exists"],
        }

        return render(
            self.request,
            "academic/cohort_import_preview.html",
            {
                "preview": preview,
                "confirm_url": reverse("academic:cohort-create"),
                "back_url": reverse("academic:cohort-create"),
            }
        )

    def confirm_creation(self):
        data = self.request.session.get(self.SESSION_KEY)

        if not data:
            messages.error(
                self.request,
                _("Your preview has expired. Please try again.")
            )
            return HttpResponseRedirect(self.success_url)

        try:
            CohortService.create_cohort(
                university=self.get_university(),
                request=self.request,
                **data["cohort"],
                students=data["students"]
            )
        except ValidationError as error:
            messages.error(self.request, error)
            return HttpResponseRedirect(self.success_url)

        del self.request.session[self.SESSION_KEY]

        messages.success(
            self.request,
            _("Cohort successfully created.")
        )

        return HttpResponseRedirect(self.success_url)

    def remove_student(self, request):
        data = request.session.get(self.SESSION_KEY)

        if not data:
            return HttpResponseRedirect(self.get_success_url())

        try:
            index = int(request.POST.get("remove_student"))
            students = data["students"]

            if 0 <= index < len(students):
                students.pop(index)

            data["students"] = students
            request.session[self.SESSION_KEY] = data

        except (ValueError, TypeError):
            pass

        return self.render_preview()

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["university"] = self.get_university()
        return kwargs


class CohortUpdateView(UniversityRequiredMixin, UpdateView):
    model = Cohort
    form_class = CohortForm
    template_name = "academic/cohort_form.html"
    success_url = reverse_lazy("academic:cohort-list")

    def get_object(self, queryset=None):
        try:
            return CohortService.get_cohort(
                self.kwargs["pk"],
                self.get_university()
            )
        except Cohort.DoesNotExist:
            raise Http404

    def get_session_key(self):
        return f"cohort_update_preview_{self.object.pk}"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["university"] = self.get_university()
        return kwargs

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()

        if "remove_student" in request.POST:
            return self.remove_student()

        if request.POST.get("action") == "confirm":
            return self.confirm_update()

        return self.preview_update()

    def preview_update(self):
        form = self.get_form()

        if not form.is_valid():
            return self.render_to_response(
                self.get_context_data(form=form)
            )

        try:
            preview = StudentImportService.preview_import(
                cohort=self.object,
                csv_file=form.cleaned_data.get("csv_file")
            )
        except ValidationError as error:
            form.add_error("csv_file", error)
            return self.render_to_response(
                self.get_context_data(form=form)
            )

        cohort_data = {
            "name": form.cleaned_data["name"],
            "start_year": form.cleaned_data["start_year"],
            "end_year": form.cleaned_data["end_year"],
        }

        self.request.session[self.get_session_key()] = {
            "cohort": cohort_data,
            "students": preview["valid_students"],
            "errors": [
                {**error, "reason": str(error["reason"])}
                for error in preview["errors"]
            ],
            "duplicates": preview["duplicates"],
            "already_exists": preview["already_exists"],
        }

        return self.render_preview()

    def remove_student(self):
        data = self.request.session.get(self.get_session_key())

        if not data:
            return HttpResponseRedirect(self.get_success_url())

        try:
            index = int(self.request.POST.get("remove_student"))
            students = data["students"]

            if 0 <= index < len(students):
                students.pop(index)

            data["students"] = students
            self.request.session[self.get_session_key()] = data

        except (ValueError, TypeError):
            pass

        return self.render_preview()

    def render_preview(self):
        data = self.request.session.get(self.get_session_key())

        if not data:
            return HttpResponseRedirect(self.get_success_url())

        preview = {
            "valid_students": data["students"],
            "errors": data["errors"],
            "duplicates": data["duplicates"],
            "already_exists": data["already_exists"],
        }

        return render(
            self.request,
            "academic/cohort_import_preview.html",
            {
                "preview": preview,
                "confirm_url": reverse(
                    "academic:cohort-update",
                    kwargs={"pk": self.object.pk}
                ),
                "back_url": reverse(
                    "academic:cohort-update",
                    kwargs={"pk": self.object.pk}
                ),
            }
        )

    def confirm_update(self):
        data = self.request.session.get(self.get_session_key())

        if not data:
            return HttpResponseRedirect(self.get_success_url())

        try:
            with transaction.atomic():
                self.object = CohortService.update_cohort(
                    cohort_id=self.object.pk,
                    university=self.get_university(),
                    **data["cohort"]
                )

                StudentImportService.import_students(
                    cohort=self.object,
                    students=data["students"],
                    request=self.request
                )

        except ValidationError as error:
            messages.error(self.request, error)
            return self.render_preview()

        del self.request.session[self.get_session_key()]

        messages.success(
            self.request,
            _("Cohort successfully updated.")
        )

        return HttpResponseRedirect(self.get_success_url())


class CohortDeleteView(UniversityRequiredMixin, DeleteView):
    model = Cohort
    template_name = "academic/cohort_confirm_delete.html"
    success_url = reverse_lazy("academic:cohort-list")

    def get_object(self, queryset=None):
        try:
            return CohortService.get_cohort(self.kwargs["pk"], self.get_university())

        except Cohort.DoesNotExist:
            raise Http404

    def form_valid(self, form):
        CohortService.delete_cohort(self.object.id, self.get_university())

        messages.success(self.request, _("Cohort successfully deleted."))

        return HttpResponseRedirect(self.get_success_url())


class CohortStudentDeactivateView(UniversityRequiredMixin, View):

    def post(self, request, cohort_pk, student_pk):
        try:
            cohort = CohortService.get_cohort(
                cohort_pk,
                self.get_university()
            )

            StudentImportService.deactivate_student(
                student_id=student_pk,
                cohort=cohort
            )

        except (Cohort.DoesNotExist, CohortStudent.DoesNotExist):
            raise Http404
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
        else:
            messages.success(
                request,
                _("Student account successfully deactivated.")
            )

        return HttpResponseRedirect(
            reverse(
                "academic:cohort-detail",
                kwargs={"pk": cohort_pk}
            )
        )


class CohortStudentActivateView(UniversityRequiredMixin, View):

    def post(self, request, cohort_pk, student_pk):
        try:
            cohort = CohortService.get_cohort(
                cohort_pk,
                self.get_university()
            )

            StudentImportService.activate_student(
                student_id=student_pk,
                cohort=cohort
            )

        except (Cohort.DoesNotExist, CohortStudent.DoesNotExist):
            raise Http404
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
        else:
            messages.success(
                request,
                _("Student account successfully reactivated.")
            )

        return HttpResponseRedirect(
            reverse(
                "academic:cohort-detail",
                kwargs={"pk": cohort_pk}
            )
        )
