import csv
from django.contrib import admin
from django.http import HttpResponse
from django.utils.html import format_html
from .models import Consultation, ConsultationRating, UserProfile


class ConsultationRatingInline(admin.StackedInline):
    model = ConsultationRating
    extra = 0
    readonly_fields = ["was_helpful", "feedback_text", "created_at"]
    can_delete = False


@admin.register(Consultation)
class ConsultationAdmin(admin.ModelAdmin):
    list_display = ["short_question", "theme", "language", "state", "helpful_badge", "created_at"]
    list_filter = ["theme", "language", "state"]
    search_fields = ["question_text", "answer_text", "session_id"]
    readonly_fields = ["session_id", "question_text", "answer_text", "sources_cited", "created_at"]
    date_hierarchy = "created_at"
    inlines = [ConsultationRatingInline]
    actions = ["export_csv"]

    @admin.display(description="Question")
    def short_question(self, obj):
        return obj.question_text[:80] + "…" if len(obj.question_text) > 80 else obj.question_text

    @admin.display(description="Helpful?")
    def helpful_badge(self, obj):
        try:
            rating = obj.rating
            if rating.was_helpful:
                return format_html('<span style="color:#28a745">👍 Yes</span>')
            return format_html('<span style="color:#dc3545">👎 No</span>')
        except ConsultationRating.DoesNotExist:
            return "—"

    @admin.action(description="Export selected consultations to CSV")
    def export_csv(self, request, queryset):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="consultations.csv"'
        writer = csv.writer(response)
        writer.writerow(["id", "session_id", "theme", "language", "state", "question", "created_at"])
        for c in queryset:
            writer.writerow([c.id, c.session_id, c.theme, c.language, c.state, c.question_text, c.created_at])
        return response


@admin.register(ConsultationRating)
class ConsultationRatingAdmin(admin.ModelAdmin):
    list_display = ["consultation", "was_helpful", "created_at"]
    list_filter = ["was_helpful"]
    readonly_fields = ["consultation", "was_helpful", "feedback_text", "created_at"]


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "role", "organization"]
    list_filter = ["role"]
    search_fields = ["user__username", "organization"]
