"""Populate demo data for Framework module testing (admin, partner, metrics, sources)."""

import hashlib
import random
import secrets
import uuid
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import connection
from django.utils import timezone

from apps.lawyers.models import Lawyer
from apps.queries.models import Consultation, ConsultationRating, UserProfile
from apps.sources.models import LegalSource, SourceUpdate

DEMO_SOURCES = [
    ("Department of Labor — FLSA Overview", "https://www.dol.gov/agencies/whd/flsa", "DOL"),
    ("Cornell LII — Fair Labor Standards Act", "https://www.law.cornell.edu/wex/fair_labor_standards_act", "CORNELL"),
    ("EEOC — Discrimination Overview", "https://www.eeoc.gov/discrimination-type", "EEOC"),
    ("DOL — FMLA Employee Guide", "https://www.dol.gov/agencies/whd/fmla", "DOL"),
    ("Cornell LII — Title VII", "https://www.law.cornell.edu/wex/civil_rights_act_of_1964", "CORNELL"),
]

QUESTIONS = {
    "wages": [
        ("Am I entitled to overtime if I work more than 40 hours?", "en"),
        ("¿Debo recibir pago de horas extra después de 40 horas?", "es"),
    ],
    "discrimination": [
        ("My manager makes comments about my accent. Is that harassment?", "en"),
        ("Mi jefe hace comentarios sobre mi acento. ¿Es acoso?", "es"),
    ],
    "termination": [
        ("I was fired after reporting unsafe conditions in Texas.", "en"),
    ],
    "fmla": [
        ("Can I take leave for a family medical emergency in California?", "en"),
    ],
    "general": [
        ("What are my basic rights as a warehouse worker?", "en"),
    ],
}

STATES = ["CA", "TX", "FL", "NY", "IL", "AZ", "GA", "WA", None]


class Command(BaseCommand):
    help = "Seed legal sources, consultations, ratings, lawyers, RAG chunks, and demo users."

    def add_arguments(self, parser):
        parser.add_argument(
            "--flush",
            action="store_true",
            help="Delete existing demo rows before seeding (keeps Django auth users unless --reset-users).",
        )
        parser.add_argument(
            "--reset-users",
            action="store_true",
            help="Recreate demo admin and partner users.",
        )
        parser.add_argument(
            "--consultations",
            type=int,
            default=80,
            help="Number of consultations to create (default: 80).",
        )

    def handle(self, *args, **options):
        from django.core.management import call_command

        call_command("bootstrap_shared_tables")

        if options["flush"]:
            self._flush_data(options["reset_users"])

        sources = self._seed_sources()
        self._seed_chunks(sources)
        self._seed_consultations(options["consultations"])
        self._seed_lawyers()
        self._seed_users(reset=options["reset_users"])

        self.stdout.write(self.style.SUCCESS("Demo data seeded successfully."))
        self.stdout.write("  Admin:   admin / admin123  → http://localhost:8001/admin/")
        self.stdout.write("  Partner: partner / partner123")
        self.stdout.write("  Dashboard: http://localhost:8001/metrics/")

    def _flush_data(self, reset_users: bool):
        ConsultationRating.objects.all().delete()
        Consultation.objects.all().delete()
        SourceUpdate.objects.all().delete()
        LegalSource.objects.all().delete()
        Lawyer.objects.all().delete()
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM legal_chunks")
        if reset_users:
            User.objects.filter(username__in=["admin", "partner"]).delete()
        self.stdout.write("Cleared demo tables.")

    def _seed_sources(self):
        now = timezone.now()
        sources = []
        for name, url, source_type in DEMO_SOURCES:
            content_hash = hashlib.sha256(url.encode()).hexdigest()
            obj, _ = LegalSource.objects.update_or_create(
                url=url,
                defaults={
                    "name": name,
                    "source_type": source_type,
                    "last_updated": now - timedelta(days=random.randint(1, 14)),
                    "status": random.choice(["active", "active", "active", "outdated"]),
                    "content_hash": content_hash,
                },
            )
            sources.append(obj)
            if not SourceUpdate.objects.filter(source=obj).exists():
                SourceUpdate.objects.create(
                    source=obj,
                    change_summary=f"Demo update — content hash {content_hash[:8]}",
                    detected_at=now - timedelta(days=random.randint(0, 10)),
                    indexed=random.choice([True, True, False]),
                )
        return sources

    def _seed_chunks(self, sources):
        laws = ["FLSA", "FMLA", "Title VII", "ADA", "OSHA", "NLRA"]
        zero_vec = ",".join(["0"] * 384)
        now = timezone.now()
        created = 0
        with connection.cursor() as cursor:
            for source in sources:
                for i in range(4):
                    chunk_id = uuid.uuid4()
                    law = random.choice(laws)
                    title = f"{law} — Demo section {i + 1}"
                    content = f"Demo indexed content for {source.name}. Section {i + 1}."
                    cursor.execute(
                        """
                        INSERT INTO legal_chunks (id, source_url, law, section, title, content, embedding, last_scraped)
                        VALUES (%s, %s, %s, %s, %s, %s, %s::vector, %s)
                        ON CONFLICT (id) DO NOTHING
                        """,
                        [
                            chunk_id,
                            source.url,
                            law,
                            f"§ {i + 1}",
                            title,
                            content,
                            f"[{zero_vec}]",
                            now - timedelta(days=random.randint(0, 5)),
                        ],
                    )
                    created += 1
        self.stdout.write(f"  legal_chunks: ~{created} rows")

    def _seed_consultations(self, count: int):
        now = timezone.now()
        sessions = [uuid.uuid4() for _ in range(max(10, count // 8))]
        themes = list(QUESTIONS.keys())

        for _ in range(count):
            theme = random.choice(themes)
            question, language = random.choice(QUESTIONS[theme])
            days_ago = random.randint(0, 45)
            created = now - timedelta(days=days_ago, hours=random.randint(0, 23))
            state = random.choice(STATES)

            c = Consultation.objects.create(
                session_id=random.choice(sessions),
                question_text=question,
                answer_text="Demo answer with citation to DOL / Cornell / EEOC (seed data).",
                theme=theme,
                state=state,
                language=language,
                sources_cited=[
                    {"title": "DOL FLSA", "url": "https://www.dol.gov/agencies/whd/flsa"},
                ],
            )
            Consultation.objects.filter(pk=c.pk).update(created_at=created)

            if random.random() < 0.65:
                ConsultationRating.objects.create(
                    consultation=c,
                    was_helpful=random.random() < 0.78,
                    feedback_text=random.choice(["", "", "Very helpful", "Needs more detail"]),
                )

        self.stdout.write(f"  consultations: {count} (+ ratings)")

    def _seed_lawyers(self):
        demo = [
            ("Maria Gonzalez", "Gonzalez & Associates", "CA", ["employment", "wages"], ["en", "es"], True),
            ("James Carter", None, "TX", ["discrimination"], ["en"], False),
            ("Ana Ruiz", "Ruiz Legal Aid", "FL", ["FMLA", "termination"], ["en", "es"], True),
            ("David Kim", "Kim Employment Law", "NY", ["ADA", "safety"], ["en"], False),
        ]
        for name, firm, state, specs, langs, pro_bono in demo:
            Lawyer.objects.get_or_create(
                email=f"{name.split()[0].lower()}@demo.lexai.local",
                defaults={
                    "name": name,
                    "firm": firm,
                    "state": state,
                    "specialties": specs,
                    "languages": langs,
                    "pro_bono": pro_bono,
                    "tier": random.choice(["free", "pro", "premium"]),
                    "verified": random.choice([True, True, False]),
                },
            )
        self.stdout.write(f"  lawyers: {len(demo)}")

    def _seed_users(self, *, reset: bool):
        if reset or not User.objects.filter(username="admin").exists():
            admin, created = User.objects.get_or_create(
                username="admin",
                defaults={"email": "admin@demo.lexai.local", "is_staff": True, "is_superuser": True},
            )
            if created or reset:
                admin.set_password("admin123")
                admin.save()
            profile, _ = UserProfile.objects.get_or_create(user=admin)
            profile.role = "admin"
            profile.organization = "LexAI Operations"
            if not profile.api_key:
                profile.api_key = secrets.token_hex(32)
            profile.save()

        if reset or not User.objects.filter(username="partner").exists():
            partner, created = User.objects.get_or_create(
                username="partner",
                defaults={"email": "partner@demo.lexai.local", "is_staff": False, "is_superuser": False},
            )
            if created or reset:
                partner.set_password("partner123")
                partner.save()
            profile, _ = UserProfile.objects.get_or_create(user=partner)
            profile.role = "partner"
            profile.organization = "Demo Workers Union"
            if not profile.api_key:
                profile.api_key = secrets.token_hex(32)
            profile.save()

        self.stdout.write("  users: admin (staff), partner (role=partner)")
