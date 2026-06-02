import uuid
from django.db import models


class Lawyer(models.Model):
    TIER_CHOICES = [
        ("free", "Free"),
        ("pro", "Pro"),
        ("premium", "Premium"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    firm = models.CharField(max_length=255, blank=True, null=True)
    state = models.CharField(max_length=2)
    specialties = models.JSONField(default=list, help_text="List of specialty strings")
    languages = models.JSONField(default=list, help_text="List of language codes, e.g. ['en','es']")
    pro_bono = models.BooleanField(default=False)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True, null=True)
    website = models.URLField(max_length=500, blank=True, null=True)
    tier = models.CharField(max_length=20, choices=TIER_CHOICES, default="free")
    verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "lawyers"
        ordering = ["-tier", "state", "name"]
        verbose_name = "Lawyer"
        verbose_name_plural = "Lawyers"

    def __str__(self):
        return f"{self.name} ({self.state}) — {self.get_tier_display()}"
