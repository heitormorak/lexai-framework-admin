from datetime import datetime

from django.utils import timezone
from django.views.generic import ListView

from config.permissions import PartnerOrStaffMixin
from .models import Consultation


class ConsultationLogView(PartnerOrStaffMixin, ListView):
    model = Consultation
    template_name = "queries/consultation_log.html"
    context_object_name = "consultations"
    paginate_by = 50

    def get_queryset(self):
        qs = super().get_queryset().select_related("rating")
        theme = self.request.GET.get("theme")
        state = self.request.GET.get("state")
        language = self.request.GET.get("language")
        date_from = self.request.GET.get("date_from")
        date_to = self.request.GET.get("date_to")

        if theme:
            qs = qs.filter(theme=theme)
        if state:
            qs = qs.filter(state=state.upper())
        if language:
            qs = qs.filter(language=language)
        if date_from:
            qs = qs.filter(created_at__gte=self._parse_date(date_from, end_of_day=False))
        if date_to:
            qs = qs.filter(created_at__lte=self._parse_date(date_to, end_of_day=True))
        return qs

    def _parse_date(self, value: str, *, end_of_day: bool):
        parsed = datetime.strptime(value, "%Y-%m-%d")
        if timezone.is_naive(parsed):
            parsed = timezone.make_aware(parsed)
        if end_of_day:
            return parsed.replace(hour=23, minute=59, second=59)
        return parsed

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["themes"] = Consultation.THEME_CHOICES
        ctx["filters"] = {
            "theme": self.request.GET.get("theme", ""),
            "state": self.request.GET.get("state", ""),
            "language": self.request.GET.get("language", ""),
            "date_from": self.request.GET.get("date_from", ""),
            "date_to": self.request.GET.get("date_to", ""),
        }
        return ctx
