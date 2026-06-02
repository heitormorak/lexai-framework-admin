import uuid
from django.db import models
from django.contrib.auth.models import User


class Consultation(models.Model):
    THEME_CHOICES = [
        ("wages", "Wages & Overtime"),
        ("discrimination", "Discrimination & Harassment"),
        ("termination", "Termination"),
        ("fmla", "FMLA / Leave"),
        ("disability", "Disability / ADA"),
        ("safety", "Workplace Safety"),
        ("organizing", "Organizing / NLRA"),
        ("general", "General"),
    ]
    LANGUAGE_CHOICES = [("en", "English"), ("es", "Spanish")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session_id = models.UUIDField(default=uuid.uuid4)
    question_text = models.TextField()
    answer_text = models.TextField(blank=True)
    theme = models.CharField(max_length=50, choices=THEME_CHOICES, default="general")
    state = models.CharField(max_length=2, blank=True, null=True, db_column="state_mentioned")
    language = models.CharField(max_length=5, choices=LANGUAGE_CHOICES, default="en")
    sources_cited = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "consultations"
        ordering = ["-created_at"]
        verbose_name = "Consultation"
        verbose_name_plural = "Consultations"

    def __str__(self):
        return f"[{self.get_theme_display()}] {self.question_text[:60]}"


class ConsultationRating(models.Model):
    consultation = models.OneToOneField(Consultation, on_delete=models.CASCADE, related_name="rating")
    was_helpful = models.BooleanField()
    feedback_text = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "consultation_ratings"
        verbose_name = "Rating"
        verbose_name_plural = "Ratings"

    def __str__(self):
        return f"{'👍' if self.was_helpful else '👎'} — {self.consultation}"


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ("admin", "Admin"),
        ("partner", "Partner"),
        ("public", "Public"),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="public")
    organization = models.CharField(max_length=255, blank=True)
    api_key = models.CharField(max_length=64, unique=True, blank=True)

    class Meta:
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"
