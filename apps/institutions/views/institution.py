from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView

from ..models import Institution


class InstitutionListView(LoginRequiredMixin, ListView):
    model = Institution
    context_object_name = "institutions"
    template_name = "institutions/institution_list.html"
