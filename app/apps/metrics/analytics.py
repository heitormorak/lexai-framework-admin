"""Aggregate metrics from existing models (no third-party analytics SDK)."""

from __future__ import annotations

import json
from collections import Counter
from datetime import timedelta
from urllib.parse import urlparse

from django.db.models import Avg, Count, Q
from django.utils import timezone

from apps.queries.models import Consultation, ConsultationRating
from apps.sources.models import LegalSource

# Domínios oficiais / ferramentas que aparecem em sources_cited
CITATION_DOMAIN_LABELS = {
    "dol.gov": "DOL (Department of Labor)",
    "eeoc.gov": "EEOC",
    "law.cornell.edu": "Cornell LII",
    "cornell.edu": "Cornell LII",
    "courtlistener.com": "CourtListener",
    "nlrb.gov": "NLRB",
    "osha.gov": "OSHA",
    "justice.gov": "DOJ",
    "lawhelp.org": "LawHelp",
}


def _domain_label(host: str) -> str:
    host = (host or "").lower().removeprefix("www.")
    for key, label in CITATION_DOMAIN_LABELS.items():
        if host == key or host.endswith("." + key):
            return label
    return host or "Other"


def _parse_citation_domains(sources_cited) -> list[str]:
    if not sources_cited:
        return []
    if isinstance(sources_cited, str):
        try:
            sources_cited = json.loads(sources_cited)
        except json.JSONDecodeError:
            return []
    labels = []
    for item in sources_cited:
        if not isinstance(item, dict):
            continue
        url = item.get("url") or ""
        if url:
            labels.append(_domain_label(urlparse(url).netloc))
        elif item.get("law"):
            labels.append(str(item.get("law")))
    return labels


def build_dashboard_metrics():
    now = timezone.now()
    last_24h = now - timedelta(hours=24)
    last_7d = now - timedelta(days=7)
    last_30d = now - timedelta(days=30)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    base_qs = Consultation.objects.all()
    qs_24h = base_qs.filter(created_at__gte=last_24h)
    qs_today = base_qs.filter(created_at__gte=today_start)
    qs_7d = base_qs.filter(created_at__gte=last_7d)
    qs_30d = base_qs.filter(created_at__gte=last_30d)

    sessions_24h = qs_24h.values("session_id").distinct().count()
    sessions_today = qs_today.values("session_id").distinct().count()
    consultations_today = qs_today.count()
    consultations_24h = qs_24h.count()

    top_sessions = list(
        qs_30d.values("session_id")
        .annotate(messages=Count("id"))
        .order_by("-messages")[:10]
    )
    for row in top_sessions:
        sid = str(row["session_id"])
        row["session_short"] = f"{sid[:8]}…{sid[-4:]}"

    avg_per_session = (
        base_qs.values("session_id").annotate(n=Count("id")).aggregate(avg=Avg("n"))["avg"]
    )

    total = base_qs.count()
    total_rated = ConsultationRating.objects.count()
    helpful = ConsultationRating.objects.filter(was_helpful=True).count()

    # Citações por domínio (últimos 30 dias)
    domain_counter: Counter = Counter()
    for cited in qs_30d.values_list("sources_cited", flat=True):
        domain_counter.update(_parse_citation_domains(cited))
    citation_top = domain_counter.most_common(12)

    # Fontes regulatórias indexadas (Django + status)
    source_health = list(
        LegalSource.objects.values("source_type")
        .annotate(total=Count("id"), active=Count("id", filter=Q(status="active")))
        .order_by("source_type")
    )

    # Chunks RAG (tabela compartilhada)
    chunks_total = 0
    try:
        from apps.sources.rag_models import LegalChunk

        chunks_total = LegalChunk.objects.count()
    except Exception:
        pass

    # Consultas por hora (últimos 7 dias) — PostgreSQL
    hourly_labels, hourly_data = [], []
    try:
        hourly_qs = (
            qs_7d.extra(select={"hour": "EXTRACT(HOUR FROM created_at AT TIME ZONE 'UTC')"})
            .values("hour")
            .annotate(count=Count("id"))
            .order_by("hour")
        )
        hourly_labels = [f"{int(r['hour']):02d}:00" for r in hourly_qs]
        hourly_data = [r["count"] for r in hourly_qs]
    except Exception:
        pass

    daily_qs = (
        qs_30d.extra(select={"day": "DATE(created_at)"})
        .values("day")
        .annotate(count=Count("id"))
        .order_by("day")
    )

    theme_qs = base_qs.values("theme").annotate(count=Count("id")).order_by("-count")
    lang_qs = base_qs.values("language").annotate(count=Count("id"))
    state_qs = (
        base_qs.exclude(state__isnull=True)
        .exclude(state="")
        .values("state")
        .annotate(count=Count("id"))
        .order_by("-count")[:10]
    )

    prev_7d_start = last_7d - timedelta(days=7)
    prev_7d_count = base_qs.filter(created_at__gte=prev_7d_start, created_at__lt=last_7d).count()
    curr_7d_count = qs_7d.count()
    week_growth = None
    if prev_7d_count:
        week_growth = round((curr_7d_count - prev_7d_count) / prev_7d_count * 100, 1)

    return {
        "now": now,
        "total_consultations": total,
        "total_this_month": qs_30d.count(),
        "unique_sessions": base_qs.values("session_id").distinct().count(),
        "sessions_24h": sessions_24h,
        "sessions_today": sessions_today,
        "consultations_today": consultations_today,
        "consultations_24h": consultations_24h,
        "consultations_7d": curr_7d_count,
        "week_growth_pct": week_growth,
        "avg_messages_per_session": round(avg_per_session or 0, 1),
        "rating_coverage_pct": round(total_rated / total * 100, 1) if total else 0,
        "helpful_count": helpful,
        "not_helpful_count": total_rated - helpful,
        "helpful_rate": round(helpful / total_rated * 100, 1) if total_rated else 0,
        "total_rated": total_rated,
        "top_sessions": top_sessions,
        "citation_labels": [x[0] for x in citation_top],
        "citation_data": [x[1] for x in citation_top],
        "source_health": source_health,
        "chunks_total": chunks_total,
        "daily_labels": [str(r["day"]) for r in daily_qs],
        "daily_data": [r["count"] for r in daily_qs],
        "theme_labels": [r["theme"] for r in theme_qs],
        "theme_data": [r["count"] for r in theme_qs],
        "language_labels": [r["language"] for r in lang_qs],
        "language_data": [r["count"] for r in lang_qs],
        "state_labels": [r["state"] for r in state_qs],
        "state_data": [r["count"] for r in state_qs],
        "hourly_labels": hourly_labels,
        "hourly_data": hourly_data,
        # Plataforma (informativo — não vem do banco ainda)
        "llm_provider": "Anthropic Claude (claude-sonnet-4-6)",
        "llm_tracked_in_db": False,
    }
