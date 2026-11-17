from django.urls import path

from apps.institutions.views.institution import InstitutionDetailView

app_name = 'institutions'

urlpatterns = [
    path('<int:pk>/', InstitutionDetailView.as_view(), name='detail'),
]
