from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse
from django.views.generic import DetailView, UpdateView

from apps.accounts.forms.profile import ProfileEditForm
from apps.accounts.models import Role, User


class UserProfileDetailView(LoginRequiredMixin, DetailView):
    model = User
    template_name = "accounts/profile_detail.html"
    context_object_name = "profile_user"

    def get_queryset(self):
        return User.objects.select_related(
            "student",
            "university",
            "professional",
            "institution",
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile_user = self.object

        profile_relation = {
            Role.STUDENT: "student",
            Role.UNIVERSITY: "university",
            Role.PROFESSIONAL: "professional",
        }.get(profile_user.role)

        context["role_profile"] = (
            getattr(profile_user, profile_relation, None)
            if profile_relation
            else None
        )
        context["institution"] = getattr(profile_user, "institution", None)
        return context


class UserProfileEditView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = ProfileEditForm
    template_name = "accounts/profile_edit.html"

    def get_queryset(self):
        return User.objects.filter(pk=self.request.user.pk)

    def get_success_url(self):
        return reverse("accounts:user_profile", kwargs={"pk": self.object.pk})