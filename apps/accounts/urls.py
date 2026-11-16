from django.urls import path

from apps.accounts.views.register import (
    ProfessionalRegisterView,
    StudentRegisterView,
    UniversityRegisterView,
    ConfirmEmailView,
    VerifyEmailView
)
from apps.accounts.views.login import (
    AccountLoginView,
    AccountLogoutView,
    AccountHomeView,
    TemporaryInvitationView,
)

app_name = 'accounts'

urlpatterns = [
    path('login/', AccountLoginView.as_view(), name='login'),
    path('home/', AccountHomeView.as_view(), name='home'),
    path('logout/', AccountLogoutView.as_view(), name='logout'),
    path(
        'temporary-invitation/',
        TemporaryInvitationView.as_view(),
        name='temporary_invitation',
    ),
    path(
        'register/student/<str:token>/',
        StudentRegisterView.as_view(),
        name='register_student'
    ),
    path(
        'register/university/<str:token>/',
        UniversityRegisterView.as_view(),
        name='register_university'
    ),
    path(
        'register/professional/<str:token>/',
        ProfessionalRegisterView.as_view(),
        name='register_professional'
    ),
    path(
        'verify-email/',
        VerifyEmailView.as_view(),
        name='verify_email'
    ),
    path(
        'confirm-email/<str:token>/',
        ConfirmEmailView.as_view(),
        name='confirm_email'
    )
]