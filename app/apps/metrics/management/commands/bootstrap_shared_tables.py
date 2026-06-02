"""Create consultations / lawyers / legal_chunks tables when running without FastAPI."""

from django.core.management.base import BaseCommand
from django.db import connection

EMBEDDING_DIM = 384

BOOTSTRAP_SQL = [
    'CREATE EXTENSION IF NOT EXISTS "uuid-ossp"',
    "CREATE EXTENSION IF NOT EXISTS vector",
    """
    CREATE TABLE IF NOT EXISTS consultations (
        id UUID PRIMARY KEY,
        session_id UUID NOT NULL,
        question_text TEXT NOT NULL,
        answer_text TEXT NOT NULL DEFAULT '',
        theme VARCHAR(50) NOT NULL DEFAULT 'general',
        state_mentioned VARCHAR(2),
        language VARCHAR(5) NOT NULL DEFAULT 'en',
        sources_cited JSONB NOT NULL DEFAULT '[]',
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS consultation_ratings (
        id SERIAL PRIMARY KEY,
        consultation_id UUID NOT NULL UNIQUE REFERENCES consultations(id) ON DELETE CASCADE,
        was_helpful BOOLEAN NOT NULL,
        feedback_text TEXT NOT NULL DEFAULT '',
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS lawyers (
        id UUID PRIMARY KEY,
        name VARCHAR(255) NOT NULL,
        firm VARCHAR(255),
        state VARCHAR(2) NOT NULL,
        specialties JSONB NOT NULL DEFAULT '[]',
        languages JSONB NOT NULL DEFAULT '[]',
        pro_bono BOOLEAN NOT NULL DEFAULT FALSE,
        email VARCHAR(255) NOT NULL,
        phone VARCHAR(30),
        website VARCHAR(500),
        tier VARCHAR(20) NOT NULL DEFAULT 'free',
        verified BOOLEAN NOT NULL DEFAULT FALSE,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS legal_chunks (
        id UUID PRIMARY KEY,
        source_url VARCHAR(500) NOT NULL,
        law VARCHAR(50) NOT NULL,
        section VARCHAR(255) NOT NULL DEFAULT '',
        title VARCHAR(500) NOT NULL,
        content TEXT NOT NULL,
        embedding vector({EMBEDDING_DIM}) NOT NULL,
        last_scraped TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
]


class Command(BaseCommand):
    help = "Create shared DB tables (consultations, lawyers, legal_chunks) for standalone Framework delivery."

    def handle(self, *args, **options):
        vendor = connection.vendor
        if vendor != "postgresql":
            self.stderr.write(
                self.style.WARNING(
                    f"Database is {vendor}. bootstrap_shared_tables expects PostgreSQL (+ pgvector)."
                )
            )

        with connection.cursor() as cursor:
            for sql in BOOTSTRAP_SQL:
                cursor.execute(sql)

        self.stdout.write(self.style.SUCCESS("Shared tables are ready."))
