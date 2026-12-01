# ReviewIQ — AI Code Review Platform

[![CI](https://github.com/OWNER/AI_Code_Review_Platform/actions/workflows/ci.yml/badge.svg)](https://github.com/OWNER/AI_Code_Review_Platform/actions/workflows/ci.yml)
![Python 3.11](https://img.shields.io/badge/python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-async-009688)
![React 18](https://img.shields.io/badge/React-18-61dafb)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

Self-hostable, AI-assisted pull request review for GitHub. ReviewIQ fetches a PR's diff, runs a fast static
security scan over the **added lines**, asks an LLM (local **Ollama** or any **OpenAI-compatible** API) for a
structured review, and posts a single GitHub review with inline comments anchored to real diff lines.

<!-- Add a screenshot: docs/screenshot.png -->

## Features

- **PR reviews** — quality, security, performance and maintainability scores, a risk level, an executive
  summary, breaking-change detection and severity-ranked inline findings.
- **Diff-aware analysis** — a unified-diff parser maps every finding to a real file and new-file line number;
  hallucinated paths are discarded and only commentable lines are posted to GitHub.
- **Static security rules** — hardcoded secrets, SQL injection, `eval`/shell execution, XSS sinks, weak hashes,
  disabled TLS verification and unsafe deserialization. Findings are also fed to the LLM as hints.
- **GitHub integration** — OAuth sign-in (with CSRF `state`), repository import, PR sync, and HMAC-verified
  webhooks that auto-review PRs when they're opened or updated.
- **Generators** — unit tests (pytest, Jest, Vitest, JUnit, Go…) and documentation from a code snippet.
- **Dashboard** — per-user averages, critical-finding counts and 30-day trends.

## Architecture

```
 Browser ──► NGINX (SPA + /api proxy) ──► FastAPI ──► PostgreSQL
                                            │  ▲
                              enqueue review│  │results
                                            ▼  │
 GitHub webhooks ──────────► FastAPI     Redis ──► Celery worker ──► GitHub API
                                                          └────────► LLM (Ollama / OpenAI)
```

| Layer | Stack |
| --- | --- |
| API | Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2 (async), Alembic |
| Jobs | Celery 5 on Redis |
| Auth | bcrypt, PyJWT access tokens, rotating refresh tokens with reuse detection, Fernet-encrypted GitHub tokens |
| Frontend | React 18, TypeScript, Vite, TanStack Query, Zustand, Tailwind CSS, Recharts |
| Ops | Docker multi-stage images (non-root), Docker Compose, GitHub Actions CI + GHCR release |

```
backend/
  app/
    api/v1/endpoints/   HTTP routes (auth, repos, pull-requests, reviews, webhooks, generator, analytics)
    ai_engine/          review pipeline (analyzer), prompts, LLM providers
    services/           GitHub client, diff parser, security scanner, auth
    repositories/       data-access layer
    models/ schemas/    SQLAlchemy models, Pydantic schemas
    workers/tasks/      Celery tasks
  alembic/              migrations
  tests/                pytest suite (SQLite, no external services needed)
frontend/
  src/pages/ components/ services/ lib/ store/
```

## Quick start (Docker)

Prerequisites: Docker with Compose v2.

```bash
cp backend/.env.example backend/.env    # add GitHub OAuth + LLM settings (see below)
docker compose up --build               # add `--profile ollama` to also run Ollama in Docker
```

| Service | URL |
| --- | --- |
| Web app | http://localhost:5173 |
| API / Swagger UI | http://localhost:8000/docs |
| Readiness probe | http://localhost:8000/health/ready |

Migrations run automatically when the API container starts.

### Configure GitHub

1. Create an **OAuth App** at <https://github.com/settings/developers> with callback URL
   `http://localhost:5173/login`, then set `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` and
   `GITHUB_OAUTH_REDIRECT_URI` in `backend/.env`.
2. *(Optional, for auto-review)* add a repository webhook pointing to `https://<your-host>/api/v1/webhooks/github`
   for **Pull requests** events, using a random secret that you also set as `GITHUB_WEBHOOK_SECRET`.
   Webhooks are rejected when no secret is configured.

### Configure the AI engine

- **Ollama (default, local):** install Ollama, run `ollama pull qwen2.5-coder:7b`, keep
  `DEFAULT_LLM_PROVIDER=ollama`.
- **Google AI Studio (Gemini):** set `DEFAULT_LLM_PROVIDER=gemini` and `GEMINI_API_KEY` (model: `GEMINI_MODEL`).
- **OpenAI or compatible:** set `DEFAULT_LLM_PROVIDER=openai`, `OPENAI_API_KEY`, and optionally `OPENAI_MODEL`
  / `OPENAI_BASE_URL`.

All settings are documented in [`backend/.env.example`](backend/.env.example).

## Local development (without Docker)

```bash
# Backend: needs PostgreSQL and Redis running locally
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload                          # API on :8000
celery -A app.core.celery_app.celery_app worker -l info # in another terminal

# Frontend
cd frontend
npm ci
npm run dev                                            # http://localhost:5173 (proxies /api to :8000)
```

### Quality checks

```bash
cd backend  && ruff check . && ruff format --check . && pytest --cov
cd frontend && npm run lint && npm run typecheck && npm run build
```

CI runs all of the above, verifies migrations upgrade/downgrade against PostgreSQL, and builds both images.

## Production deployment

```bash
cp .env.example .env        # set POSTGRES_PASSWORD, REDIS_PASSWORD, SECRET_KEY, REFRESH_SECRET_KEY, ...
docker compose -f docker-compose.prod.yml up -d --build
```

- Only NGINX is published; the API, database and Redis stay on the internal network.
- The API refuses to start with `ENVIRONMENT=production` and default or weak JWT secrets.
- Put a TLS-terminating proxy or load balancer in front of the `frontend` service.
- Tagging `vX.Y.Z` publishes images to GHCR via [`.github/workflows/cd.yml`](.github/workflows/cd.yml).

## Deploy to Render (free, Singapore)

[`render.yaml`](render.yaml) defines a one-click Blueprint in Render's **Singapore** region (closest to India):
a single free web service built from [`Dockerfile.render`](Dockerfile.render) (API + frontend, AI reviews run
in-process), free PostgreSQL and free Key Value. AI reviews use **Google AI Studio (Gemini)**.

1. Render dashboard → **New → Blueprint** → pick this repository → **Apply**.
2. When prompted, enter `GEMINI_API_KEY` (from <https://aistudio.google.com/apikey>) and your GitHub OAuth
   App's `GITHUB_CLIENT_ID` / `GITHUB_CLIENT_SECRET`. Set `GITHUB_OAUTH_REDIRECT_URI` to
   `https://<your-service>.onrender.com/login` and use the same URL as the OAuth App's callback.
3. For auto-review, add a GitHub webhook to `https://<your-service>.onrender.com/api/v1/webhooks/github`
   with the `GITHUB_WEBHOOK_SECRET` value Render generated (service → Environment).

Free-tier trade-offs: the service sleeps after 15 minutes idle (first request takes ~1 minute), reviews
interrupted by a restart are marked failed, and free Postgres expires after 30 days unless upgraded.

## API overview

Interactive docs are at `/docs`. Main endpoints (prefix `/api/v1`):

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/auth/register`, `/auth/login` | Email/password auth → access + refresh tokens |
| `POST` | `/auth/refresh`, `/auth/logout` | Rotate / revoke a refresh token |
| `GET` `POST` | `/auth/github/url`, `/auth/github/callback` | GitHub OAuth |
| `GET` `PATCH` | `/users/me` | Profile |
| `GET` | `/repos`, `/repos/github-available` | Connected repos / repos available on GitHub |
| `POST` `PATCH` `DELETE` | `/repos/import`, `/repos/{id}` | Connect, configure, disconnect |
| `POST` `GET` | `/pull-requests/sync/{repo_id}`, `/pull-requests/repo/{repo_id}` | Sync / list PRs |
| `GET` | `/pull-requests/{id}` | PR detail with live diff |
| `POST` | `/reviews/trigger` | Queue a review (deduplicated per head commit) |
| `GET` | `/reviews/pr/{pr_id}`, `/reviews/{id}` | Review history and findings |
| `POST` | `/generator/test`, `/generator/doc` | Test / documentation generation |
| `GET` | `/analytics/dashboard`, `/analytics/trends`, `/analytics/system` | Metrics and server info |
| `POST` | `/webhooks/github` | GitHub webhook receiver (HMAC-SHA256 verified) |

## Security notes

- Every resource query is scoped to the authenticated user's repositories.
- Refresh tokens are stored hashed and rotated on use; replaying a rotated token revokes all sessions.
- GitHub access tokens are encrypted at rest (Fernet). Set `TOKEN_ENCRYPTION_KEY` in production.
- Per-IP rate limiting (Redis, fails open), security headers and request IDs on every response.
- LLM prompts treat PR content as untrusted data; model output is validated and clamped, never trusted blindly.

## Limitations

- Large diffs are truncated to `LLM_MAX_DIFF_CHARS` before being sent to the model.
- The static scanner is regex-based and line-oriented: a fast first pass, not a replacement for a full SAST tool.
- Organizations, API keys and code embeddings exist in the schema but aren't exposed yet.

## License

[MIT](LICENSE)
