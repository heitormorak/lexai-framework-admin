"""Unmanaged model — RAG chunks live in the same DB (written by scrapers / FastAPI)."""

from django.db import models


class LegalChunk(models.Model):
    id = models.UUIDField(primary_key=True)
    source_url = models.CharField(max_length=500)
    law = models.CharField(max_length=50)
    section = models.CharField(max_length=255, blank=True)
    title = models.CharField(max_length=500)
    content = models.TextField()
    last_scraped = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "legal_chunks"
        ordering = ["-last_scraped"]

    def __str__(self):
        return f"{self.law} — {self.title[:60]}"
