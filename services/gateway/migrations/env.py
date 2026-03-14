from logging.config import fileConfig
from sqlalchemy import create_engine, pool
from alembic import context
from app.core.config import settings

# Import all models here so Alembic can discover them
from app.models.base import Base
from app.models.tenant import Tenant
from app.models.user import User
from app.models.website import Website
from app.models.audit import Audit
from app.models.crawl_page import CrawlPage
from app.models.competitor_snapshot import CompetitorSnapshot
from app.models.action_item import ActionItem
from app.models.notification import Notification
from app.models.report import Report

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode — no live DB connection needed."""
    context.configure(
        url=settings.DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """
    Run migrations in 'online' mode.
    
    F-07 fix: Use create_engine(settings.DATABASE_URL) directly instead of
    engine_from_config(), which silently reads from alembic.ini instead of
    the settings object — causing misconfiguration in CI environments.
    """
    connectable = create_engine(
        settings.DATABASE_URL,
        poolclass=pool.NullPool,  # NullPool ensures no connections linger post-migration
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,  # Detect column type changes (e.g., String → Text)
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
