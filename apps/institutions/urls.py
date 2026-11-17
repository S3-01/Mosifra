from django.urls import path

from apps.institutions.views.institution import InstitutionCreateView, InstitutionDetailView

app_name = 'institutions'

urlpatterns = [
    path('create/', InstitutionCreateView.as_view(), name='create'),
    path('<int:pk>/', InstitutionDetailView.as_view(), name='detail'),
]
