from django.contrib import admin
from django.urls import path, include

admin.site.site_header = "LexAI Admin"
admin.site.site_title = "LexAI"
admin.site.index_title = "Platform Management"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("metrics/", include("apps.metrics.urls")),
    path("sources/", include("apps.sources.urls")),
    path("queries/", include("apps.queries.urls")),
    path("lawyers/", include("apps.lawyers.urls")),
]
