from django.urls import path

from apps.institutions.views.institution import (
    InstitutionCreateView,
    InstitutionDetailView,
    InstitutionListView,
    InstitutionUpdateView,
)
from apps.institutions.views.manager_activation import ManagerActivationView

app_name = 'institutions'

urlpatterns = [
    path('', InstitutionListView.as_view(), name='list'),
    path('create/', InstitutionCreateView.as_view(), name='create'),
    path('<int:pk>/', InstitutionDetailView.as_view(), name='detail'),
    path('<int:pk>/edit/', InstitutionUpdateView.as_view(), name='edit'),
    path('activate/<str:token>/', ManagerActivationView.as_view(), name='activate_manager'),
]
