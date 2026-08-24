# Enterprise AI Code Review Platform

[![CI Pipeline](https://github.com/acme/AI_Code_Review_Platform/actions/workflows/ci.yml/badge.svg)](https://github.com/acme/AI_Code_Review_Platform/actions)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110.0-emerald.svg)](https://fastapi.tiangolo.com/)
[![React 18](https://img.shields.io/badge/React-18-indigo.svg)](https://react.dev/)
[![Docker Compose](https://img.shields.io/badge/Docker--Compose-Supported-blue)](https://www.docker.com/)

An enterprise-grade, self-hosted/cloud-ready **AI Code Review Platform** (*"GitHub + SonarQube + GPT + CodeRabbit"*). The system automates pull request code reviews, calculates cyclomatic complexity and maintainability metrics, pre-scans for OWASP Top 10 vulnerabilities with Tree-sitter AST parsers, generates vector embeddings, and posts inline review comments directly to GitHub PRs using local Ollama models or cloud OpenAI endpoints.

---

## 🌟 Key Features

- **User Authentication & RBAC:** Email/password login, JWT access & refresh token rotation, session revocation, and GitHub OAuth 2.0 integration.
- **GitHub Integration & Webhooks:** Automatic repository sync, PR diff fetching, line-by-line inline PR comment posting, and HMAC SHA-256 webhook validation.
- **Multi-Dimensional AI Code Review Engine:** Evaluates Architecture, Naming Conventions, Code Smells, Complexity, Security Vulnerabilities, Performance, Error Handling, Memory Leaks, and Concurrency across 15+ review dimensions.
- **AST Parsing & Complexity Metrics:** Computes Lines of Code (LOC), Comment Ratios, Cyclomatic Complexity scores, and Maintainability Index ratings.
- **OWASP Static Security Scanner:** Detects hardcoded secrets/API keys, string concatenation SQL injections, unsafe `eval()` dynamic executions, XSS patterns, and weak cryptography.
- **AI Generators:** On-demand generation of Pytest, Jest, and JUnit test suites alongside function docstrings and README specs.
- **Glassmorphic React Dashboard:** Dark mode UI featuring Recharts metrics visualizers, repository manager, and interactive unified/side-by-side code diff viewer with inline AI severity annotations.

---

## 🚀 Tech Stack

### Backend
- **Core:** Python 3.11, FastAPI, Pydantic V2
- **Database & ORM:** Async SQLAlchemy 2.0, PostgreSQL + PGVector extension, Alembic
- **Caching & Queue:** Redis 7, Celery 5
- **Security:** Bcrypt, Python-Jose (JWT), HMAC SHA-256

### Frontend
- **Framework:** React 18, TypeScript, Vite
- **Styling:** Tailwind CSS, Glassmorphic CSS Design Tokens, Lucide Icons
- **State & Query:** Zustand, Axios with automatic JWT refresh interceptors
- **Diff Viewer & Charts:** `react-diff-viewer-continued`, Recharts

### AI & AST Engine
- **LLM Providers:** Ollama (`codellama`, `deepseek-coder`, `qwen2.5-coder`) & OpenAI API (`gpt-4-turbo`)
- **AST & Vectors:** Tree-sitter, Sentence-Transformers, PGVector / FAISS

### DevOps & Infrastructure
- **Containers:** Docker, Docker Compose multi-service topology
- **Proxy:** NGINX Reverse Proxy with Gzip compression and security headers
- **CI/CD:** GitHub Actions (automated linting, pytest, typechecking, container build & push)

---

## 🛠️ Quickstart with Docker Compose

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed.

### Local Development Setup
```bash
# 1. Clone the repository
git clone https://github.com/acme/AI_Code_Review_Platform.git
cd AI_Code_Review_Platform

# 2. Copy environment file
cp backend/.env.example backend/.env

# 3. Spin up local multi-container environment
docker-compose up --build
```

Access services at:
- **Frontend Dashboard:** `http://localhost:5173`
- **FastAPI Backend API:** `http://localhost:8000`
- **OpenAPI / Swagger Docs:** `http://localhost:8000/docs`
- **Ollama Engine:** `http://localhost:11434`

---

## 📊 Database Entity Model

- `users`: Developer profiles, roles (`admin`, `developer`), password hashes, and GitHub tokens.
- `organizations`: Workspace organizations and RBAC membership links.
- `repositories`: Connected GitHub repos, webhook secrets, and auto-review toggles.
- `pull_requests` & `commits`: Synced PR state tracking (`open`, `closed`, `merged`), head/base SHAs, and change stats.
- `reviews` & `review_comments`: Aggregated quality scores (0-100), technical debt hours, executive summaries, and inline line-by-line suggestions.
- `code_metrics`: LOC, cyclomatic complexity, and maintainability indexes.
- `code_embeddings`: AST code chunk vectors for multi-file semantic search.

---

## 📜 API Documentation Summary

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Register new developer account |
| `POST` | `/api/v1/auth/login` | Authenticate user & return JWT token pair |
| `POST` | `/api/v1/auth/refresh` | Rotate access token using valid refresh token |
| `GET` | `/api/v1/repos/github-available` | List repos accessible via GitHub OAuth |
| `POST` | `/api/v1/repos/import` | Connect repository for AI code reviews |
| `POST` | `/api/v1/pull-requests/sync/{id}` | Sync PRs from GitHub API |
| `POST` | `/api/v1/reviews/trigger` | Trigger background AI review on PR |
| `GET` | `/api/v1/reviews/pr/{pr_id}` | Fetch review scorecards & inline suggestions |
| `POST` | `/api/v1/generator/test` | Generate Pytest/Jest/JUnit unit tests |
| `POST` | `/api/v1/generator/doc` | Generate docstrings and technical documentation |
| `GET` | `/api/v1/analytics/dashboard` | Fetch aggregated quality scores & charts |
| `POST` | `/api/v1/webhooks/github` | Receive & validate GitHub `pull_request` webhooks |

---

## 📄 License
Distributed under the MIT License. See `LICENSE` for details.
