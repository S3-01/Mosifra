from django.urls import path

from .views import InstitutionListView

app_name = "institutions"

urlpatterns = [
    path("", InstitutionListView.as_view(), name="list"),
]
