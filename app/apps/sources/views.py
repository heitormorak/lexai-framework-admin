from urllib.parse import urlparse

from django.db.models import Count
from django.http import JsonResponse
from django.views.generic import ListView, DetailView

from config.permissions import AdminStaffMixin, admin_staff_required
from .models import LegalSource
from .rag_models import LegalChunk


class SourceListView(AdminStaffMixin, ListView):
    model = LegalSource
    template_name = "sources/source_list.html"
    context_object_name = "sources"
    paginate_by = 25

    def get_queryset(self):
        qs = super().get_queryset()
        status = self.request.GET.get("status")
        source_type = self.request.GET.get("type")
        if status:
            qs = qs.filter(status=status)
        if source_type:
            qs = qs.filter(source_type=source_type)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["status_choices"] = LegalSource.STATUS_CHOICES
        ctx["type_choices"] = LegalSource.SOURCE_TYPES
        return ctx


class SourceDetailView(AdminStaffMixin, DetailView):
    model = LegalSource
    template_name = "sources/source_detail.html"
    context_object_name = "source"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["updates"] = self.object.updates.order_by("-detected_at")[:20]

        domain = urlparse(self.object.url).netloc
        chunks = LegalChunk.objects.filter(source_url__icontains=domain) if domain else LegalChunk.objects.none()
        ctx["indexed_documents"] = chunks[:50]
        ctx["indexed_count"] = chunks.count()
        ctx["indexed_by_law"] = (
            chunks.values("law").annotate(count=Count("id")).order_by("-count")[:10]
        )
        return ctx


@admin_staff_required
def source_status_api(request):
    """Internal JSON endpoint — used by cron jobs to check source health."""
    sources = LegalSource.objects.values("id", "name", "source_type", "status", "last_updated")
    return JsonResponse({"sources": list(sources)})
