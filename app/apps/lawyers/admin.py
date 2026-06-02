from django.contrib import admin
from django.utils.html import format_html
from .models import Lawyer


@admin.register(Lawyer)
class LawyerAdmin(admin.ModelAdmin):
    list_display = ["name", "state", "tier_badge", "pro_bono", "verified", "email", "created_at"]
    list_filter = ["tier", "state", "pro_bono", "verified"]
    search_fields = ["name", "firm", "email"]
    readonly_fields = ["id", "created_at"]
    actions = ["verify_selected", "set_tier_pro", "set_tier_premium", "set_tier_free"]

    fieldsets = [
        ("Identity", {"fields": ["id", "name", "firm", "email", "phone", "website"]}),
        ("Location & Specialties", {"fields": ["state", "specialties", "languages", "pro_bono"]}),
        ("Account", {"fields": ["tier", "verified", "created_at"]}),
    ]

    @admin.display(description="Tier")
    def tier_badge(self, obj):
        colors = {"premium": "#6f42c1", "pro": "#007bff", "free": "#6c757d"}
        color = colors.get(obj.tier, "#6c757d")
        return format_html(
            '<span style="color:{};font-weight:bold">{}</span>',
            color,
            obj.get_tier_display(),
        )

    @admin.action(description="Verify selected lawyers")
    def verify_selected(self, request, queryset):
        updated = queryset.update(verified=True)
        self.message_user(request, f"{updated} lawyer(s) verified.")

    @admin.action(description="Set tier → Pro")
    def set_tier_pro(self, request, queryset):
        queryset.update(tier="pro")

    @admin.action(description="Set tier → Premium")
    def set_tier_premium(self, request, queryset):
        queryset.update(tier="premium")

    @admin.action(description="Set tier → Free")
    def set_tier_free(self, request, queryset):
        queryset.update(tier="free")
