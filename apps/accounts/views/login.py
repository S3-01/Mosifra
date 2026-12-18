from django.conf import settings
from django.contrib.auth import logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views import View

from apps.accounts.forms.login import LoginForm
from apps.accounts.forms.invitation import TemporaryInvitationForm
from apps.accounts.models import Role
from apps.accounts.services.invitation_service import InvitationService


class AccountLoginView(LoginView):
    authentication_form = LoginForm
    template_name = "accounts/login.html"
    redirect_authenticated_user = True
    next_page = reverse_lazy("accounts:home")

    def form_valid(self, form):
        response = super().form_valid(form)
        if form.cleaned_data["remember_me"]:
            self.request.session.set_expiry(60 * 60 * 24 * 2)
        else:
            self.request.session.set_expiry(0)
        return response


class AccountHomeView(LoginRequiredMixin, View):
    template_name = "accounts/home.html"

    def get(self, request):
        return render(request, self.template_name)


class TemporaryInvitationView(LoginRequiredMixin, View):
    template_name = "accounts/temporary_invitation.html"

    def dispatch(self, request, *args, **kwargs):
        if not self.can_generate_temporary_invitations():
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)

    def can_generate_temporary_invitations(self):
        user = self.request.user
        allowed_emails = {
            email.casefold()
            for email in settings.TEMPORARY_INVITATION_ALLOWED_EMAILS
        }
        return (
            user.is_staff
            or user.is_superuser
            or user.role == Role.CITEF
            or user.email.casefold() in allowed_emails
        )

    def get(self, request):
        return render(request, self.template_name, {
            "form": TemporaryInvitationForm(),
        })

    def post(self, request):
        form = TemporaryInvitationForm(request.POST)
        context = {"form": form}

        if form.is_valid():
            context["invitation_url"] = InvitationService.build_url(
                request,
                form.cleaned_data["email"],
                form.cleaned_data["role"],
            )

        return render(request, self.template_name, context)


class AccountLogoutView(View):
    template_name = "accounts/logout.html"

    def get(self, request):
        return render(request, self.template_name)

    def post(self, request):
        logout(request)
        return redirect("accounts:login")