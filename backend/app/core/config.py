from functools import cached_property
from typing import Annotated, Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

_INSECURE_DEFAULT_SECRET = "dev-only-insecure-secret-change-me"  # noqa: S105


class Settings(BaseSettings):
    """Application configuration, loaded from environment variables and an optional `.env` file.

    Secrets have no usable production defaults: the app refuses to boot with
    `ENVIRONMENT=production` unless they are set explicitly.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
        env_ignore_empty=True,  # treat `KEY=` in .env as unset rather than an empty string
    )

    # --- Core -------------------------------------------------------------
    PROJECT_NAME: str = "AI Code Review Platform"
    VERSION: str = "1.1.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: Literal["development", "test", "staging", "production"] = "development"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    ENABLE_API_DOCS: bool = True

    # --- Security & JWT ---------------------------------------------------
    SECRET_KEY: str = _INSECURE_DEFAULT_SECRET
    REFRESH_SECRET_KEY: str = _INSECURE_DEFAULT_SECRET + "-refresh"
    # Fernet key used to encrypt third-party tokens at rest. Derived from SECRET_KEY when unset.
    TOKEN_ENCRYPTION_KEY: str | None = None
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- Rate limiting ----------------------------------------------------
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_PER_MINUTE: int = 120

    # --- CORS -------------------------------------------------------------
    # Accepts a comma-separated string in the environment, e.g. "https://a.com,https://b.com".
    BACKEND_CORS_ORIGINS: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://localhost:3000",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:3000",
        ]
    )

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def _split_origins(cls, v: object) -> object:
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    # --- PostgreSQL -------------------------------------------------------
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"  # noqa: S105
    POSTGRES_DB: str = "ai_code_review_db"
    DATABASE_URL: str | None = None  # Full override, e.g. a managed-database DSN
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20

    @cached_property
    def SQLALCHEMY_DATABASE_URI(self) -> str:  # noqa: N802 - keep env-style naming
        if self.DATABASE_URL:
            # Hosting providers (Render, Heroku, ...) hand out plain postgres:// URLs; we need the asyncpg driver.
            url = self.DATABASE_URL
            for prefix in ("postgres://", "postgresql://"):
                if url.startswith(prefix):
                    url = "postgresql+asyncpg://" + url[len(prefix) :]
                    # libpq's `sslmode` is spelled `ssl` for asyncpg.
                    return url.replace("sslmode=", "ssl=")
            return url
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # --- Redis / Celery ---------------------------------------------------
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: str | None = None
    REDIS_URL_OVERRIDE: str | None = Field(default=None, alias="REDIS_URL")
    CELERY_BROKER_URL_OVERRIDE: str | None = Field(default=None, alias="CELERY_BROKER_URL")
    CELERY_RESULT_BACKEND_OVERRIDE: str | None = Field(default=None, alias="CELERY_RESULT_BACKEND")

    @cached_property
    def REDIS_URL(self) -> str:  # noqa: N802
        if self.REDIS_URL_OVERRIDE:
            return self.REDIS_URL_OVERRIDE
        auth = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{auth}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    @cached_property
    def CELERY_BROKER_URL(self) -> str:  # noqa: N802
        return self.CELERY_BROKER_URL_OVERRIDE or self.REDIS_URL

    @cached_property
    def CELERY_RESULT_BACKEND(self) -> str:  # noqa: N802
        return self.CELERY_RESULT_BACKEND_OVERRIDE or self.REDIS_URL

    # --- GitHub -----------------------------------------------------------
    GITHUB_CLIENT_ID: str | None = None
    GITHUB_CLIENT_SECRET: str | None = None
    GITHUB_OAUTH_REDIRECT_URI: str | None = None
    GITHUB_WEBHOOK_SECRET: str | None = None
    GITHUB_API_URL: str = "https://api.github.com"
    GITHUB_OAUTH_URL: str = "https://github.com/login/oauth"

    @property
    def github_oauth_enabled(self) -> bool:
        return bool(self.GITHUB_CLIENT_ID and self.GITHUB_CLIENT_SECRET)

    # --- AI / LLM ---------------------------------------------------------
    DEFAULT_LLM_PROVIDER: Literal["ollama", "openai", "gemini"] = "ollama"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen2.5-coder:7b"
    OPENAI_API_KEY: str | None = None
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o-mini"
    # Google AI Studio (Gemini) via its OpenAI-compatible endpoint.
    GEMINI_API_KEY: str | None = None
    GEMINI_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta/openai"
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    LLM_TIMEOUT_SECONDS: float = 180.0
    LLM_MAX_DIFF_CHARS: int = 24_000
    GENERATOR_MAX_INPUT_CHARS: int = 20_000

    @property
    def active_llm_provider(self) -> str:
        if self.DEFAULT_LLM_PROVIDER == "openai" and self.OPENAI_API_KEY:
            return "openai"
        if self.DEFAULT_LLM_PROVIDER == "gemini" and self.GEMINI_API_KEY:
            return "gemini"
        return "ollama"

    @property
    def active_llm_model(self) -> str:
        return {"openai": self.OPENAI_MODEL, "gemini": self.GEMINI_MODEL}.get(
            self.active_llm_provider, self.OLLAMA_MODEL
        )

    # --- Review execution ---------------------------------------------------
    # "celery": reviews run on a separate worker (recommended). "inline": reviews run as background
    # tasks inside the API process, for single-service hosting such as Render's free tier.
    REVIEW_EXECUTION_MODE: Literal["celery", "inline"] = "celery"

    # --- Static frontend ----------------------------------------------------
    # When set to a directory containing the built SPA, the API also serves the frontend (single-service deploys).
    STATIC_DIR: str | None = None

    # --- Validation -------------------------------------------------------
    @model_validator(mode="after")
    def _enforce_production_secrets(self) -> "Settings":
        if self.ENVIRONMENT != "production":
            return self
        problems = []
        if self.SECRET_KEY.startswith(_INSECURE_DEFAULT_SECRET) or len(self.SECRET_KEY) < 32:
            problems.append("SECRET_KEY must be set to a random value of at least 32 characters")
        if self.REFRESH_SECRET_KEY.startswith(_INSECURE_DEFAULT_SECRET) or len(self.REFRESH_SECRET_KEY) < 32:
            problems.append("REFRESH_SECRET_KEY must be set to a random value of at least 32 characters")
        if self.SECRET_KEY == self.REFRESH_SECRET_KEY:
            problems.append("SECRET_KEY and REFRESH_SECRET_KEY must differ")
        if problems:
            raise ValueError("Insecure production configuration: " + "; ".join(problems))
        return self


settings = Settings()
