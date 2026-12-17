from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url


def sqlalchemy_database_url(value: str, *, require_ssl: bool = False) -> str:
    url = make_url(value)
    if url.drivername in {"postgres", "postgresql"}:
        url = url.set(drivername="postgresql+psycopg")
    if require_ssl:
        query = dict(url.query)
        query.setdefault("sslmode", "require")
        url = url.set(query=query)
    return url.render_as_string(hide_password=False)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "postgresql+psycopg://clinic:clinic-local-password@localhost:5432/clinic"
    jwt_secret: str = "local-development-secret-change-before-deploy"
    access_token_minutes: int = 60
    web_origin: str = "http://localhost:5173"
    clinic_name: str = "Harbor Family Clinic"
    clinic_phone: str = "+20 2 5550 1200"
    clinic_email: str = "hello@harborclinic.example"
    seed_demo_data: bool = True
    environment: str = "development"
    demo_password: str | None = None
    database_pool_size: int = 2
    database_max_overflow: int = 0

    @model_validator(mode="after")
    def validate_production_secrets(self):
        if self.environment == "production":
            if len(self.jwt_secret) < 32 or self.jwt_secret == "local-development-secret-change-before-deploy":
                raise ValueError("Production requires a unique JWT_SECRET of at least 32 characters")
            if not self.demo_password or len(self.demo_password) < 12:
                raise ValueError("Production requires a DEMO_PASSWORD of at least 12 characters")
            if not self.web_origin.startswith("https://"):
                raise ValueError("Production WEB_ORIGIN must use HTTPS")
            if "sslmode=require" not in self.database_url and "sslmode=verify-full" not in self.database_url:
                # Railway private traffic is already encrypted over WireGuard. PostgreSQL's
                # in-project URL may not advertise PostgreSQL-layer TLS.
                if ".railway.internal" not in self.database_url:
                    raise ValueError("Production DATABASE_URL must require SSL")
        return self


settings = Settings()
