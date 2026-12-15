from django.views.generic import TemplateView

from apps.accounts.mixins import RoleRequiredMixin
from apps.accounts.models import Role


class AdminDashboardView(RoleRequiredMixin, TemplateView):
    allowed_roles = [Role.CITEF]
    template_name = "accounts/dashboard.html"


class AdminSectionView(RoleRequiredMixin, TemplateView):
    allowed_roles = [Role.CITEF]
    template_name = "accounts/admin_section.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["section_name"] = self.kwargs["section_name"]
        return context


class StudentSectionView(AdminSectionView):
    allowed_roles = [Role.STUDENT]


class UniversitySectionView(AdminSectionView):
    allowed_roles = [Role.UNIVERSITY]


class ProfessionalSectionView(AdminSectionView):
    allowed_roles = [Role.PROFESSIONAL]
