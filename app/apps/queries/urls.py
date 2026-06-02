from django.urls import path
from . import views

app_name = "queries"

urlpatterns = [
    path("", views.ConsultationLogView.as_view(), name="log"),
]
