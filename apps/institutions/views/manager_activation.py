from django.contrib.auth.forms import SetPasswordForm
from django.http import Http404
from django.urls import reverse_lazy
from django.views.generic import FormView

from apps.institutions.services.manager_activation_service import ManagerActivationService


class ManagerActivationView(FormView):
    form_class = SetPasswordForm
    template_name = 'institutions/manager_activation.html'
    success_url = reverse_lazy('accounts:login')
    manager = None

    def dispatch(self, request, *args, **kwargs):
        """
        Check the activation token before handling the request.

        :param request: current request.
        :type request: django.http.HttpRequest
        :param args: positional arguments forwarded to the parent view.
        :param kwargs: keyword arguments, must contain ``token``.
        :return: the response of the parent view.
        :rtype: django.http.HttpResponse
        :raises Http404: if the token is invalid or expired, or if the account is already
            activated.
        """
        self.manager = ManagerActivationService.read_token(kwargs['token'])
        if self.manager is None:
            raise Http404
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        """
        Give the manager to the password form.

        :return: the keyword arguments of the form, with the extra ``user`` key.
        :rtype: dict
        """
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.manager
        return kwargs

    def form_valid(self, form):
        """
        Save the password, activate the account and send the manager to the login page.

        :param form: validated password form.
        :type form: SetPasswordForm
        :return: redirect to the login page.
        :rtype: django.http.HttpResponseRedirect
        """
        ManagerActivationService.activate(self.manager, form)
        return super().form_valid(form)
