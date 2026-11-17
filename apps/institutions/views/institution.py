from django.core.exceptions import PermissionDenied
from django.views.generic import DetailView

from apps.accounts.mixins import RoleRequiredMixin
from apps.accounts.models import Role
from apps.institutions.models import Institution


class InstitutionDetailView(RoleRequiredMixin, DetailView):
    model = Institution
    template_name = 'institutions/institution_detail.html'
    context_object_name = 'institution'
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
