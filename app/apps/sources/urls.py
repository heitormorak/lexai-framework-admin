from django.urls import path
from . import views

app_name = "sources"

urlpatterns = [
    path("", views.SourceListView.as_view(), name="list"),
    path("<int:pk>/", views.SourceDetailView.as_view(), name="detail"),
    path("api/status/", views.source_status_api, name="status_api"),
]
