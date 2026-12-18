from django.utils.translation import gettext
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
        section_name = self.kwargs["section_name"]
        section_names = {
            "students": gettext("Students"),
            "companies": gettext("Companies"),
            "internships": gettext("Internships"),
            "applications": gettext("Applications"),
            "notifications": gettext("Notifications"),
            "support": gettext("Support"),
        }
        context["section_name"] = section_names.get(section_name, section_name.title())
        return context


class StudentSectionView(AdminSectionView):
    allowed_roles = [Role.STUDENT]


class UniversitySectionView(AdminSectionView):
    allowed_roles = [Role.UNIVERSITY]


class ProfessionalSectionView(AdminSectionView):
    allowed_roles = [Role.PROFESSIONAL]
