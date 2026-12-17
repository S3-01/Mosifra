from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import redirect
from django.views.generic import DetailView, FormView, ListView, UpdateView

from apps.accounts.mixins import RoleRequiredMixin
from apps.accounts.models import Role, University
from apps.institutions.forms.institution import InstitutionCreationForm, InstitutionUpdateForm
from apps.institutions.models import Institution
from apps.institutions.services.institution_service import InstitutionService
from apps.institutions.services.manager_activation_service import ManagerActivationService


class InstitutionListView(LoginRequiredMixin, ListView):
    model = Institution
    context_object_name = "institutions"
    template_name = "institutions/institution_list.html"

    def get_queryset(self):
        return Institution.objects.select_related("manager", "manager__university")


class InstitutionCreateView(RoleRequiredMixin, FormView):
    form_class = InstitutionCreationForm
    template_name = 'institutions/institution_create.html'
    allowed_roles = [Role.CITEF]

    def form_valid(self, form):
        """
        Create the institution and the account of its manager, then email the manager
        the link to activate their account.

        :param form: validated institution creation form.
        :type form: InstitutionCreationForm
        :return: redirect to the page of the created institution.
        :rtype: django.http.HttpResponseRedirect
        """
        institution = InstitutionService.create_institution(form.cleaned_data)
        ManagerActivationService.send_activation(self.request, institution.manager)
        return redirect('institutions:detail', pk=institution.pk)


class InstitutionAccessMixin(RoleRequiredMixin):
    allowed_roles = [Role.CITEF, Role.UNIVERSITY]

    def get_object(self, queryset=None):
        """
        Get the institution and check that the user is allowed to see it.

        :param queryset: queryset to search in, ``Institution.objects`` by default.
        :type queryset: django.db.models.QuerySet
        :return: the institution of the URL.
        :rtype: Institution
        :raises Http404: if no institution has this id.
        :raises PermissionDenied: if the user is a university manager and the institution
            is not the one they manage.
        """
        institution = super().get_object(queryset)
        if self.request.user.role == Role.UNIVERSITY:
            if institution.manager != self.request.user:
                raise PermissionDenied
        return institution


class InstitutionDetailView(InstitutionAccessMixin, DetailView):
    model = Institution
    template_name = 'institutions/institution_detail.html'
    context_object_name = 'institution'


class InstitutionUpdateView(InstitutionAccessMixin, UpdateView):
    model = Institution
    form_class = InstitutionUpdateForm
    template_name = 'institutions/institution_edit.html'
    context_object_name = 'institution'

    @transaction.atomic
    def form_valid(self, form):
        """
        Save the institution, copy its organisation fields to the university profile of
        its manager, then go back to the page of the institution.

        :param form: validated institution update form.
        :type form: InstitutionUpdateForm
        :return: redirect to the page of the institution.
        :rtype: django.http.HttpResponseRedirect
        """
        institution = form.save()
        University.objects.filter(user=institution.manager).update(
            organisation_name=institution.name,
            country=institution.country,
            city=institution.city,
            website=institution.website,
        )
        return redirect('institutions:detail', pk=institution.pk)
