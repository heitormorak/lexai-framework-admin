from django.urls import path
from . import views

app_name = "metrics"

urlpatterns = [
    path("", views.DashboardView.as_view(), name="dashboard"),
    path("report/", views.impact_report, name="impact_report"),
]
