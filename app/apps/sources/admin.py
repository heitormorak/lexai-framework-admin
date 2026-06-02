from django.contrib import admin
from django.utils.html import format_html
from .models import LegalSource, SourceUpdate


class SourceUpdateInline(admin.TabularInline):
    model = SourceUpdate
    extra = 0
    readonly_fields = ["detected_at", "change_summary", "indexed"]
    can_delete = False


@admin.register(LegalSource)
class LegalSourceAdmin(admin.ModelAdmin):
    list_display = ["name", "source_type", "colored_status", "last_updated", "content_hash_short"]
    list_filter = ["source_type", "status"]
    search_fields = ["name", "url"]
    readonly_fields = ["content_hash"]
    inlines = [SourceUpdateInline]
    actions = ["mark_for_reindex", "mark_active"]

    @admin.display(description="Status")
    def colored_status(self, obj):
        colors = {"active": "#28a745", "outdated": "#ffc107", "error": "#dc3545"}
        color = colors.get(obj.status, "#6c757d")
        return format_html(
            '<span style="color:{}; font-weight:bold">{}</span>',
            color,
            obj.get_status_display(),
        )

    @admin.display(description="Content Hash")
    def content_hash_short(self, obj):
        return obj.content_hash[:12] + "…" if obj.content_hash else "—"

    @admin.action(description="Mark selected sources for reindexing")
    def mark_for_reindex(self, request, queryset):
        queryset.update(status="outdated")
        self.message_user(request, f"{queryset.count()} sources marked for reindexing.")

    @admin.action(description="Mark selected sources as active")
    def mark_active(self, request, queryset):
        queryset.update(status="active")
        self.message_user(request, f"{queryset.count()} sources marked active.")


@admin.register(SourceUpdate)
class SourceUpdateAdmin(admin.ModelAdmin):
    list_display = ["source", "detected_at", "indexed", "change_summary_short"]
    list_filter = ["indexed", "source__source_type"]
    readonly_fields = ["source", "detected_at", "change_summary"]
    actions = ["mark_indexed"]

    @admin.display(description="Summary")
    def change_summary_short(self, obj):
        return obj.change_summary[:100] + "…" if len(obj.change_summary) > 100 else obj.change_summary

    @admin.action(description="Mark as indexed")
    def mark_indexed(self, request, queryset):
        queryset.update(indexed=True)
