from django.db import models


class LegalSource(models.Model):
    SOURCE_TYPES = [
        ("DOL", "Department of Labor"),
        ("CORNELL", "Cornell Law LII"),
        ("EEOC", "Equal Employment Opportunity Commission"),
        ("LAWHELP", "LawHelp.org"),
    ]
    STATUS_CHOICES = [
        ("active", "Active"),
        ("outdated", "Outdated"),
        ("error", "Error"),
    ]

    name = models.CharField(max_length=255)
    url = models.URLField(max_length=500)
    source_type = models.CharField(max_length=20, choices=SOURCE_TYPES)
    last_updated = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")
    content_hash = models.CharField(max_length=64, blank=True)

    class Meta:
        db_table = "sources_legalsource"
        ordering = ["source_type", "name"]
        verbose_name = "Legal Source"
        verbose_name_plural = "Legal Sources"

    def __str__(self):
        return f"{self.get_source_type_display()} — {self.name}"


class SourceUpdate(models.Model):
    source = models.ForeignKey(LegalSource, on_delete=models.CASCADE, related_name="updates")
    detected_at = models.DateTimeField(auto_now_add=True)
    change_summary = models.TextField()
    indexed = models.BooleanField(default=False)

    class Meta:
        db_table = "sources_sourceupdate"
        ordering = ["-detected_at"]
        verbose_name = "Source Update"
        verbose_name_plural = "Source Updates"

    def __str__(self):
        return f"{self.source.name} @ {self.detected_at:%Y-%m-%d %H:%M}"
