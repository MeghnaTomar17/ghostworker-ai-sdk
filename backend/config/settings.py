from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".env", BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    DATABASE_URL: str = (
        "postgresql+psycopg2://ghostworker:ghostworker@localhost:5432/ghostworker"
    )
    GEMINI_API_KEY: str = ""
    UPLOAD_DIR: str = "../uploads"
    MAX_FILE_SIZE_MB: int = 10
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:8080,http://127.0.0.1:8080,http://localhost:5500,http://127.0.0.1:5500,null"
    OCR_LANG: str = "en"
    OCR_USE_GPU: bool = False

    @property
    def upload_path(self) -> Path:
        path = Path(self.UPLOAD_DIR)
        if not path.is_absolute():
            path = Path(__file__).resolve().parent.parent / path
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def sqlalchemy_database_url(self) -> str:
        """Accept Supabase/Postgres URLs and normalize them for SQLAlchemy."""
        url = self.DATABASE_URL.strip()
        if url.startswith("postgres://"):
            url = f"postgresql+psycopg2://{url.removeprefix('postgres://')}"
        if url.startswith("postgresql://"):
            url = f"postgresql+psycopg2://{url.removeprefix('postgresql://')}"
        return self._with_supabase_sslmode(url)

    @staticmethod
    def _with_supabase_sslmode(url: str) -> str:
        parts = urlsplit(url)
        hostname = parts.hostname or ""
        if "supabase.com" not in hostname or "sslmode=" in parts.query:
            return url
        query = urlencode([*parse_qsl(parts.query, keep_blank_values=True), ("sslmode", "require")])
        return urlunsplit((parts.scheme, parts.netloc, parts.path, query, parts.fragment))

    @property
    def max_file_size_bytes(self) -> int:
        return self.MAX_FILE_SIZE_MB * 1024 * 1024

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
