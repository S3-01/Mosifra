from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.test import RequestFactory, TestCase
from django.views import View

from apps.accounts.mixins import RoleRequiredMixin
from apps.accounts.models import Role

from .helpers import create_user


class CitefOnlyView(RoleRequiredMixin, View):
    allowed_roles = [Role.CITEF]

    def get(self, request):
        return HttpResponse('ok')


class RoleRequiredMixinTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def call_view(self, user):
        request = self.factory.get('/citef-only/')
        request.user = user
        return CitefOnlyView.as_view()(request)

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.call_view(AnonymousUser())

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith('/accounts/login/'))

    def test_user_with_another_role_is_forbidden(self):
        user = create_user(email='student@test.com', role=Role.STUDENT)

        with self.assertRaises(PermissionDenied):
            self.call_view(user)

    def test_user_with_allowed_role_gets_the_page(self):
        user = create_user(email='citef@test.com', role=Role.CITEF)

        response = self.call_view(user)

        self.assertEqual(response.status_code, 200)
