# LexAI — Módulo Framework (Django Admin)

Sistema de **gestão e observabilidade** da plataforma jurídica (disciplina Framework — UFG).  
Backoffice: fontes regulatórias, log de consultas, métricas, perfis admin/partner.

**Stack:** Django 5 · Gunicorn · PostgreSQL (+ pgvector) · WhiteNoise · Chart.js · django-environ

---

## Índice

1. [O que este repositório contém](#o-que-este-repositório-contém)
2. [Vercel serve?](#vercel-serve)
3. [Deploy gratuito recomendado](#deploy-gratuito-recomendado)
4. [Subir no GitHub](#subir-no-github)
5. [Rodar localmente (Docker)](#rodar-localmente-docker)
6. [Rodar localmente (sem Docker)](#rodar-localmente-sem-docker)
7. [Dados de demonstração](#dados-de-demonstração)
8. [URLs e usuários de teste](#urls-e-usuários-de-teste)
9. [Variáveis de ambiente](#variáveis-de-ambiente)
10. [Deploy no Render (passo a passo)](#deploy-no-render-passo-a-passo)
11. [Alternativa: Railway](#alternativa-railway)
12. [Atualizar código a partir do TCC](#atualizar-código-a-partir-do-tcc)
13. [Entrega à disciplina](#entrega-à-disciplina)
14. [Comandos úteis](#comandos-úteis)
15. [Solução de problemas](#solução-de-problemas)

---

## O que este repositório contém

| Componente | Descrição |
|------------|-----------|
| `app/` | Projeto Django (models, admin, views, metrics) |
| `docker-compose.yml` | PostgreSQL + Django para desenvolvimento |
| `render.yaml` | Blueprint de deploy gratuito no Render |
| `init.sql` | Extensões `vector` e `uuid-ossp` no Postgres |

**Incluído:** Admin, dashboard `/metrics/`, fontes, log de consultas, relatório CSV/PDF, seed de demo.  
**Não incluído:** FastAPI, frontend React, scrapers (ficam no monorepo TCC `law-draft`).

---

## Vercel serve?

**Não é a opção certa para este projeto.**

| | Vercel | Render / Railway |
|---|--------|------------------|
| Modelo | Serverless (funções curtas) | Servidor sempre ligado (Gunicorn) |
| Django | Não roda WSGI de forma nativa | Suporte oficial a Python |
| PostgreSQL | Não incluso; outro provedor à parte | Postgres no mesmo ecossistema ou Neon |
| pgvector | Difícil encaixar no fluxo Vercel | Neon / Docker local com pgvector |

Use **Vercel** para o frontend React do TCC (`VITE_API_URL=...`).  
Use **Render + Neon** (ou Railway) para **este** módulo Django.

---

## Deploy gratuito recomendado

**Combinação sugerida (tier free):**

1. **Render** — hospeda o Django (Web Service, plano Free)  
2. **Neon** — PostgreSQL gerenciado com **pgvector** (Free tier)

Alternativa única: **Railway** (créditos mensais free; app + Postgres no mesmo projeto).

O PDF da disciplina cita Railway ou Render — ambos atendem.

---

## Subir no GitHub

### 1. Garantir que `app/` está atualizado

Se você desenvolve no monorepo TCC:

```powershell
cd d:\GIT\law-draft
.\scripts\export_framework_delivery.ps1
```

### 2. Criar repositório só desta pasta

```powershell
cd d:\GIT\law-draft\deliverables\lexai-framework-admin

git init
git add .
git commit -m "Entrega Framework: Django Admin LexAI"
```

No GitHub: **New repository** → sem README (já existe aqui).

```powershell
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/lexai-framework-admin.git
git push -u origin main
```

### 3. O que **não** commitar

- `app/.env` (segredos)
- `app/staticfiles/`
- `app/db.sqlite3`
- volumes Docker

O `.gitignore` na raiz já cobre isso.

---

## Rodar localmente (Docker)

**Pré-requisito:** Docker Desktop.

```powershell
cd deliverables\lexai-framework-admin
docker compose up --build
```

Aguarde migrations + Gunicorn na porta **8001**.

Em outro terminal:

```powershell
docker compose exec django python manage.py seed_demo_data
```

---

## Rodar localmente (sem Docker)

**Pré-requisito:** Python 3.12+, PostgreSQL 16 com extensão **pgvector**.

```powershell
cd app
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy ..\.env.example .env
```

No Postgres, crie o banco `lexai` e execute (como superuser):

```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
```

Depois:

```powershell
python manage.py migrate
python manage.py bootstrap_shared_tables
python manage.py seed_demo_data
python manage.py runserver 8001
```

---

## Dados de demonstração

```powershell
# Com Docker
docker compose exec django python manage.py seed_demo_data

# Recriar do zero
docker compose exec django python manage.py seed_demo_data --flush --reset-users

# Local
python manage.py seed_demo_data
```

Cria: fontes DOL/Cornell/EEOC, ~80 consultas, ratings, lawyers, chunks RAG, usuários `admin` e `partner`.

---

## URLs e usuários de teste

| URL | Descrição |
|-----|-----------|
| http://localhost:8001/admin/ | Django Admin |
| http://localhost:8001/metrics/ | Dashboard de impacto |
| http://localhost:8001/queries/ | Log de consultas |
| http://localhost:8001/sources/ | Fontes (só admin) |
| http://localhost:8001/metrics/report/ | Relatório CSV |
| http://localhost:8001/metrics/report/?format=pdf | Relatório PDF |

| Usuário | Senha | Perfil |
|---------|-------|--------|
| `admin` | `admin123` | Staff — acesso total |
| `partner` | `partner123` | Parceiro — métricas e log (sem fontes) |

**Produção:** altere senhas após o primeiro login ou use `createsuperuser`.

---

## Variáveis de ambiente

| Variável | Obrigatória | Exemplo |
|----------|-------------|---------|
| `DATABASE_URL` | Sim | `postgresql://user:pass@host/db?sslmode=require` |
| `DJANGO_SECRET_KEY` | Sim | string longa aleatória (50+ chars) |
| `DJANGO_DEBUG` | Sim | `false` em produção |
| `ALLOWED_HOSTS` | Sim | `seu-app.onrender.com` |
| `CSRF_TRUSTED_ORIGINS` | Sim em HTTPS | `https://seu-app.onrender.com` |
| `ENVIRONMENT` | Não | `production` |
| `SENTRY_DSN` | Não | URL Sentry |

Veja `.env.example`.

---

## Deploy no Render (passo a passo)

### A. Banco no Neon (grátis, com pgvector)

1. Crie conta em [https://neon.tech](https://neon.tech)  
2. **New Project** → região próxima (ex.: US East)  
3. No **SQL Editor**, execute:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
```

4. Copie a **connection string** (modo *Pooled* ou *Direct*; use `sslmode=require`).

### B. App no Render

1. Conta em [https://render.com](https://render.com)  
2. **New → Blueprint** (ou Web Service conectado ao GitHub)  
3. Aponte para o repositório `lexai-framework-admin`  
4. Render detecta `render.yaml` na raiz  

**Ou manualmente (Web Service):**

| Campo | Valor |
|-------|--------|
| Root Directory | `app` |
| Build Command | `chmod +x build.sh && ./build.sh` |
| Start Command | `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2` |
| Plan | Free |

### C. Variáveis no painel Render (Environment)

Substitua `SEU_APP` pelo hostname que o Render gerar (ex. `lexai-framework-admin-xxxx`):

```
DATABASE_URL=<connection string do Neon>
DJANGO_SECRET_KEY=<gere em https://djecrety.irandom.com ou openssl>
DJANGO_DEBUG=false
ALLOWED_HOSTS=SEU_APP.onrender.com
CSRF_TRUSTED_ORIGINS=https://SEU_APP.onrender.com
ENVIRONMENT=production
```

### D. Primeiro deploy

- O build roda `migrate`, `bootstrap_shared_tables`, `collectstatic`.  
- Quando estiver **Live**, abra o **Shell** no Render e rode **uma vez**:

```bash
python manage.py seed_demo_data
```

### E. URL pública para a disciplina

Use: `https://SEU_APP.onrender.com/admin/`  
Documente no relatório: login demo ou credenciais que você criou.

**Plano Free Render:** o serviço **dorme** após inatividade (~15 min); o primeiro acesso pode levar 30–60 s para acordar.

---

## Alternativa: Railway

1. [https://railway.app](https://railway.app) → **New Project** → **Deploy from GitHub**  
2. Selecione este repositório  
3. Adicione plugin **PostgreSQL** (ou use Neon externo com pgvector)  
4. **Settings → Root Directory:** `app`  
5. **Start command:**

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2
```

6. **Build** (Custom ou Nixpacks):

```bash
pip install -r requirements.txt && python manage.py migrate --noinput && python manage.py bootstrap_shared_tables && python manage.py collectstatic --noinput
```

7. Variáveis: mesmas do Render (`DATABASE_URL`, `DJANGO_SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`).  
8. Se usar Postgres da Railway, rode extensões via console SQL (vector + uuid-ossp).  
9. Shell: `python manage.py seed_demo_data`

---

## Atualizar código a partir do TCC

```powershell
cd d:\GIT\law-draft
.\scripts\export_framework_delivery.ps1
cd deliverables\lexai-framework-admin
git add .
git commit -m "Sync from law-draft monorepo"
git push
```

Render/Railway fazem redeploy automático no push (se configurado).

---

## Entrega à disciplina

Inclua no relatório / repositório:

1. **URL pública** do admin ou dashboard (Render/Railway)  
2. **README** (este arquivo)  
3. **Credenciais de demo** ou instrução `seed_demo_data`  
4. Lista de models e views (descrito no PDF do trabalho)

Zip alternativo: pasta inteira `lexai-framework-admin` sem `.env` nem `staticfiles/`.

---

## Comandos úteis

```powershell
python manage.py migrate
python manage.py bootstrap_shared_tables
python manage.py seed_demo_data
python manage.py collectstatic --noinput
python manage.py createsuperuser
python manage.py check
```

---

## Solução de problemas

| Problema | Solução |
|----------|---------|
| `Unknown command: bootstrap_shared_tables` | Comandos devem estar em `apps/metrics/management/commands/`; rode `export_framework_delivery.ps1` |
| `extension "vector" does not exist` | Execute `init.sql` no Neon/Postgres |
| 400 Bad Request em produção | Ajuste `ALLOWED_HOSTS` e `CSRF_TRUSTED_ORIGINS` com o host exato HTTPS |
| Admin sem CSS | Rode `collectstatic` no build; WhiteNoise já está no `settings.py` |
| Dashboard vazio | `python manage.py seed_demo_data` |
| Render lento no 1º acesso | Plano free — cold start normal |

---

## Arquitetura (resumo)

```text
[Browser] → HTTPS → [Render: Gunicorn + Django]
                         ↓
                   [Neon PostgreSQL]
                    - sources_*
                    - consultations
                    - legal_chunks (pgvector)
```

**LLM (Claude):** usado no módulo FastAPI do TCC, não neste deploy isolado. O dashboard mostra métricas das consultas já gravadas no banco.

---

## Autor / contexto

Trabalho da disciplina **Framework de Desenvolvimento Web** — módulo de gestão do Projeto Aplicado (plataforma de IA jurídica trabalhista EUA).
