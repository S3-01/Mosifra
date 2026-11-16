from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import FormView, TemplateView

from apps.accounts.forms.registration import (
    ProfessionalRegistrationForm,
    StudentRegistrationForm,
    UniversityRegistrationForm,
)
from apps.accounts.models import Role, User
from apps.accounts.services.invitation_service import InvitationService
from apps.accounts.services.registration_service import RegistrationService
from apps.accounts.services.email_verification_service import EmailVerificationService

class BaseRegisterView(FormView):
    role = None
    email = None
    success_url = reverse_lazy('accounts:verify_email')

    def dispatch(self, request, *args, **kwargs):
        invitation = InvitationService.read_token(kwargs['token'])
        if invitation is None or invitation['role'] != self.role:
            raise Http404
        if User.objects.filter(email=invitation['email']).exists():
            raise Http404

        self.email = invitation['email']
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['email'] = self.email
        return context

    def form_valid(self, form):
        user = self.register(self.email, form.cleaned_data)
        EmailVerificationService.send_verification(self.request, user)
        return super().form_valid(form)

    def register(self, email, cleaned_data):
        raise NotImplementedError


class StudentRegisterView(BaseRegisterView):
    role = Role.STUDENT
    form_class = StudentRegistrationForm
    template_name = 'accounts/register/student.html'

    def register(self, email, cleaned_data):
        return RegistrationService.register_student(email, cleaned_data)

class UniversityRegisterView(BaseRegisterView):
    role = Role.UNIVERSITY
    form_class = UniversityRegistrationForm
    template_name = 'accounts/register/establishment.html'

    def register(self, email, cleaned_data):
        return RegistrationService.register_university(email, cleaned_data)


class ProfessionalRegisterView(BaseRegisterView):
    role = Role.PROFESSIONAL
    form_class = ProfessionalRegistrationForm
    template_name = 'accounts/register/professional.html'

    def register(self, email, cleaned_data):
        return RegistrationService.register_professional(email, cleaned_data)


class VerifyEmailView(TemplateView):
    template_name = 'accounts/verify_email.html'


class ConfirmEmailView(View):
    def get(self, request, token):
        user = EmailVerificationService.confirm(token)
        if user is None:
            raise Http404
        return redirect('accounts:login')
