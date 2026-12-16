from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import FormView, TemplateView

from apps.academic.models import CohortStudent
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
        """
        Check the invitation before handling the request.

        :param request: current request.
        :type request: django.http.HttpRequest
        :param args: positional arguments forwarded to the parent view.
        :param kwargs: keyword arguments, must contain ``token``.
        :return: the response of the parent view.
        :rtype: django.http.HttpResponse
        :raises Http404: if the token is invalid or expired, if its role does not match the
            page, or if an account already exists for its email address.
        """
        invitation = InvitationService.read_token(kwargs['token'])
        if invitation is None or invitation['role'] != self.role:
            raise Http404
        if User.objects.filter(email=invitation['email']).exists():
            raise Http404
        if not self.is_invitation_still_valid(invitation['email']):
            raise Http404

        self.email = invitation['email']
        return super().dispatch(request, *args, **kwargs)

    def is_invitation_still_valid(self, email):
        """
        Extra check run once the token itself is verified. Subclasses override it to
        revoke invitations whose source no longer exists.

        :param email: email address taken from the invitation.
        :type email: str
        :return: True if the invitation can still be used.
        :rtype: bool
        """
        return True

    def get_context_data(self, **kwargs):
        """
        Add the invited email address to the template context.

        :param kwargs: context data forwarded to the parent view.
        :return: the context with the extra ``email`` key.
        :rtype: dict
        """
        context = super().get_context_data(**kwargs)
        context['email'] = self.email
        return context

    def form_valid(self, form):
        """
        Create the account and send the confirmation email.

        :param form: validated registration form.
        :type form: django.forms.Form
        :return: redirect to the email verification page.
        :rtype: django.http.HttpResponseRedirect
        """
        user = self.register(self.email, form.cleaned_data)
        EmailVerificationService.send_verification(self.request, user)
        return super().form_valid(form)

    def register(self, email, cleaned_data):
        """
        Create the account matching the role of the view.

        :param email: email address taken from the invitation.
        :type email: str
        :param cleaned_data: validated form data.
        :type cleaned_data: dict
        :return: the created user.
        :rtype: User
        :raises NotImplementedError: always, subclasses must implement it.
        """
        raise NotImplementedError


class StudentRegisterView(BaseRegisterView):
    role = Role.STUDENT
    form_class = StudentRegistrationForm
    template_name = 'accounts/register/student.html'

    def is_invitation_still_valid(self, email):
        """
        A student invitation is only valid while the student is still listed in a cohort.
        Removing the student from the cohort revokes the link already sent.

        :param email: email address taken from the invitation.
        :type email: str
        :return: True if a cohort record without account exists for this email.
        :rtype: bool
        """
        return CohortStudent.objects.filter(
            email__iexact=email,
            user__isnull=True
        ).exists()

    def register(self, email, cleaned_data):
        """
        Register a student.

        :param email: email address taken from the invitation.
        :type email: str
        :param cleaned_data: validated form data.
        :type cleaned_data: dict
        :return: the created user.
        :rtype: User
        """
        return RegistrationService.register_student(email, cleaned_data)

class UniversityRegisterView(BaseRegisterView):
    role = Role.UNIVERSITY
    form_class = UniversityRegistrationForm
    template_name = 'accounts/register/establishment.html'

    def register(self, email, cleaned_data):
        """
        Register a university.

        :param email: email address taken from the invitation.
        :type email: str
        :param cleaned_data: validated form data.
        :type cleaned_data: dict
        :return: the created user.
        :rtype: User
        """
        return RegistrationService.register_university(email, cleaned_data)


class ProfessionalRegisterView(BaseRegisterView):
    role = Role.PROFESSIONAL
    form_class = ProfessionalRegistrationForm
    template_name = 'accounts/register/professional.html'

    def register(self, email, cleaned_data):
        """
        Register a professional.

        :param email: email address taken from the invitation.
        :type email: str
        :param cleaned_data: validated form data.
        :type cleaned_data: dict
        :return: the created user.
        :rtype: User
        """
        return RegistrationService.register_professional(email, cleaned_data)


class VerifyEmailView(TemplateView):
    template_name = 'accounts/verify_email.html'


class ConfirmEmailView(View):

    def get(self, request, token):
        """
        Confirm the email address and redirect to the login page.

        :param request: current request.
        :type request: django.http.HttpRequest
        :param token: confirmation token taken from the URL.
        :type token: str
        :return: redirect to the login page.
        :rtype: django.http.HttpResponseRedirect
        :raises Http404: if the token is invalid or expired, or if the user no longer exists.
        """
        user = EmailVerificationService.confirm(token)
        if user is None:
            raise Http404
        return redirect('accounts:login')
