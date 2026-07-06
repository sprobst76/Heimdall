from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://heimdall:heimdall@localhost:5432/heimdall"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Auth / JWT
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # At-rest encryption for TOTP secrets (base64-encoded 32-byte AES-256 key,
    # e.g. `python3 -c "import secrets,base64; print(base64.b64encode(secrets.token_bytes(32)).decode())"`)
    # Deliberately separate from SECRET_KEY (JWT signing) so compromising one doesn't compromise the other.
    TOTP_ENCRYPTION_KEY: str

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]

    # Whether auth cookies get the Secure flag (requires HTTPS). Keep True in
    # any real deployment; set False only for plain-HTTP local dev.
    COOKIE_SECURE: bool = True

    # Comma-separated list of reverse-proxy IPs allowed to set X-Forwarded-For
    # for rate-limiting purposes (or "*" to trust any peer — only safe when
    # this service has no directly-reachable network path, e.g. no published
    # port, only reachable via a reverse proxy on an internal network).
    TRUSTED_PROXY_IPS: str = "127.0.0.1"

    # App
    APP_NAME: str = "Heimdall API"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = False

    # LLM / Anthropic
    ANTHROPIC_API_KEY: str = ""
    LLM_AUTO_APPROVE_THRESHOLD: int = 80

    # Uploads
    UPLOAD_DIR: str = "uploads"

    # Holiday API
    HOLIDAY_API_BASE_URL: str = "https://openholidaysapi.org"
    HOLIDAY_COUNTRY: str = "DE"
    HOLIDAY_SUBDIVISION: str = "DE-BW"


settings = Settings()
