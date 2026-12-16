from django.urls import path

from apps.academic.views.cohort import (
    CohortListView,
    CohortCreateView,
    CohortUpdateView,
    CohortDeleteView, CohortStudentDeactivateView, CohortStudentActivateView,
)
from apps.academic.views.cohort_student import (
    CohortDetailView,
    CohortStudentCreateView,
    CohortStudentDeleteView,
    CohortStudentResendInvitationView,
)

app_name = "academic"

urlpatterns = [
    path("cohorts/", CohortListView.as_view(), name="cohort-list"),
    path("cohorts/create/", CohortCreateView.as_view(), name="cohort-create"),
    path("cohorts/<uuid:pk>/update/", CohortUpdateView.as_view(), name="cohort-update"),
    path("cohorts/<uuid:pk>/delete/", CohortDeleteView.as_view(), name="cohort-delete"),
    path("cohorts/<uuid:pk>/", CohortDetailView.as_view(), name="cohort-detail"),
    path("cohorts/<uuid:cohort_pk>/students/add/", CohortStudentCreateView.as_view(), name="cohort-student-create"),
    path("cohorts/<uuid:cohort_pk>/students/<uuid:student_pk>/delete/", CohortStudentDeleteView.as_view(), name="cohort-student-delete"),
    path("cohorts/<uuid:cohort_pk>/students/<uuid:student_pk>/deactivate/", CohortStudentDeactivateView.as_view(), name="cohort-student-deactivate"),
    path("cohorts/<uuid:cohort_pk>/students/<uuid:student_pk>/activate/", CohortStudentActivateView.as_view(), name="cohort-student-activate"),
    path("cohorts/<uuid:cohort_pk>/students/<uuid:student_pk>/resend-invitation/", CohortStudentResendInvitationView.as_view(), name="cohort-student-resend-invitation"),
]