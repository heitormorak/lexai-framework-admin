import csv
import json
from datetime import timedelta
from io import BytesIO

from django.db.models import Count
from django.http import HttpResponse
from django.views.generic import TemplateView

from config.permissions import PartnerOrStaffMixin, partner_or_staff_required
from apps.metrics.analytics import build_dashboard_metrics
from apps.queries.models import Consultation, ConsultationRating


class DashboardView(PartnerOrStaffMixin, TemplateView):
    template_name = "metrics/dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        metrics = build_dashboard_metrics()

        for key, value in metrics.items():
            if key.endswith("_labels") or key.endswith("_data"):
                ctx[key] = json.dumps(value)
            else:
                ctx[key] = value

        ctx["user_role"] = getattr(getattr(self.request.user, "profile", None), "role", "admin")
        return ctx


def _impact_metrics():
    base = build_dashboard_metrics()
    by_theme = list(
        Consultation.objects.values("theme").annotate(count=Count("id")).order_by("-count")
    )
    return {
        "total_consultations": base["total_consultations"],
        "unique_sessions": base["unique_sessions"],
        "sessions_24h": base["sessions_24h"],
        "consultations_today": base["consultations_today"],
        "english": Consultation.objects.filter(language="en").count(),
        "spanish": Consultation.objects.filter(language="es").count(),
        "total_rated": base["total_rated"],
        "positive_ratings": base["helpful_count"],
        "by_theme": by_theme,
        "citation_labels": base["citation_labels"],
        "citation_data": base["citation_data"],
    }


def _csv_impact_report(metrics):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="lexai_impact_report.csv"'
    writer = csv.writer(response)
    writer.writerow(["Metric", "Value"])
    writer.writerow(["Total Consultations", metrics["total_consultations"]])
    writer.writerow(["Unique Sessions (all time)", metrics["unique_sessions"]])
    writer.writerow(["Sessions (last 24h)", metrics["sessions_24h"]])
    writer.writerow(["Consultations Today", metrics["consultations_today"]])
    writer.writerow(["English Consultations", metrics["english"]])
    writer.writerow(["Spanish Consultations", metrics["spanish"]])
    writer.writerow(["Total Ratings", metrics["total_rated"]])
    writer.writerow(["Positive Ratings", metrics["positive_ratings"]])
    writer.writerow([])
    writer.writerow(["Consultations by Theme"])
    for row in metrics["by_theme"]:
        writer.writerow([row["theme"], row["count"]])
    writer.writerow([])
    writer.writerow(["Citations by Source (30d)"])
    for label, count in zip(metrics["citation_labels"], metrics["citation_data"]):
        writer.writerow([label, count])
    return response


def _pdf_impact_report(metrics):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = [
        Paragraph("LexAI — Impact Report", styles["Title"]),
        Spacer(1, 12),
    ]

    summary = [
        ["Metric", "Value"],
        ["Total Consultations", str(metrics["total_consultations"])],
        ["Unique Sessions", str(metrics["unique_sessions"])],
        ["Sessions (24h)", str(metrics["sessions_24h"])],
        ["Consultations Today", str(metrics["consultations_today"])],
        ["English", str(metrics["english"])],
        ["Spanish", str(metrics["spanish"])],
        ["Positive Ratings", str(metrics["positive_ratings"])],
    ]
    t = Table(summary, colWidths=[280, 120])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4361ee")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ]
        )
    )
    story.append(t)
    doc.build(story)
    buffer.seek(0)
    response = HttpResponse(buffer.read(), content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="lexai_impact_report.pdf"'
    return response


@partner_or_staff_required
def impact_report(request):
    metrics = _impact_metrics()
    if request.GET.get("format", "csv").lower() == "pdf":
        return _pdf_impact_report(metrics)
    return _csv_impact_report(metrics)
