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
from apps.accounts.views.administration import (
    AdminDashboardView,
    AdminSectionView,
    ProfessionalSectionView,
    StudentSectionView,
    UniversitySectionView,
)

from apps.accounts.views.profile import UserProfileDetailView, UserProfileEditView

app_name = 'accounts'

urlpatterns = [
    path('login/', AccountLoginView.as_view(), name='login'),
    path('home/', AccountHomeView.as_view(), name='home'),
    path('dashboard/', AdminDashboardView.as_view(), name='dashboard'),
    path(
        'admin-section/<slug:section_name>/',
        AdminSectionView.as_view(),
        name='admin_section',
    ),
    path(
        'student-section/<slug:section_name>/',
        StudentSectionView.as_view(),
        name='student_section',
    ),
    path(
        'university-section/<slug:section_name>/',
        UniversitySectionView.as_view(),
        name='university_section',
    ),
    path(
        'professional-section/<slug:section_name>/',
        ProfessionalSectionView.as_view(),
        name='professional_section',
    ),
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
    ),
    path(
        "users/<uuid:pk>/",
        UserProfileDetailView.as_view(),
        name="user_profile"
    ),
    path(
        "users/<uuid:pk>/edit/",
        UserProfileEditView.as_view(),
        name="user_profile_edit",
    ),
]