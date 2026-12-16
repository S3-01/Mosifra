from django.contrib.auth.mixins import LoginRequiredMixin
from django.utils.translation import gettext
from django.views.generic import TemplateView


class AdminDashboardView(LoginRequiredMixin, TemplateView):
    template_name = "accounts/dashboard.html"


class AdminSectionView(LoginRequiredMixin, TemplateView):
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
