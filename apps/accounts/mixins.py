from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied


class RoleRequiredMixin(LoginRequiredMixin):
    allowed_roles = []

    def dispatch(self, request, *args, **kwargs):
        """
        Check that the user is logged in and has one of the allowed roles.

        :param request: current request.
        :type request: django.http.HttpRequest
        :param args: positional arguments forwarded to the parent view.
        :param kwargs: keyword arguments forwarded to the parent view.
        :return: a redirection to the login page if the user is anonymous, otherwise the
            response of the parent view.
        :rtype: django.http.HttpResponse
        :raises PermissionDenied: if the role of the user is not in ``allowed_roles``,
            Django then answers with the ``403.html`` page.
        """
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if request.user.role not in self.allowed_roles:
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)
