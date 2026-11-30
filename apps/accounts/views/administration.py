from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView


class AdminDashboardView(LoginRequiredMixin, TemplateView):
    template_name = "accounts/dashboard.html"


class AdminSectionView(LoginRequiredMixin, TemplateView):
    template_name = "accounts/admin_section.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["section_name"] = self.kwargs["section_name"]
        return context
