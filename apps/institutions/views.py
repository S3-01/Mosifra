from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import Institution


@login_required
def institution_list(request):
    institutions = Institution.objects.all()
    return render(
        request,
        "institutions/institution_list.html",
        {"institutions": institutions},
    )
