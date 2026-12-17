from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings, sqlalchemy_database_url


class Base(DeclarativeBase):
    pass


engine = create_engine(
    sqlalchemy_database_url(
        settings.database_url,
        require_ssl=settings.environment == "production" and ".railway.internal" not in settings.database_url,
    ),
    pool_pre_ping=True,
    pool_size=settings.database_pool_size,
    max_overflow=settings.database_max_overflow,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
