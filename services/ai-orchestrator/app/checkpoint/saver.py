import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator
import psycopg
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from app.core.config import settings

logger = logging.getLogger(__name__)

@asynccontextmanager
async def get_checkpoint_saver() -> AsyncGenerator[AsyncPostgresSaver, None]:
    """
    Provides an AsyncPostgresSaver for LangGraph workflow state persistence.
    We convert the SQLAlchemy DSN to a psycopg3 compatible connection string.
    """
    # psycopg3 uses postgresql:// instead of postgresql+psycopg2://
    dsn = settings.DATABASE_URL.replace("postgresql+psycopg2://", "postgresql://")
    
    # We use connection pooling or direct connections. For simplicity:
    async with await psycopg.AsyncConnection.connect(dsn) as conn:
        saver = AsyncPostgresSaver(conn)
        yield saver

async def init_checkpoints_schema():
    """
    Initialize the tables required by AsyncPostgresSaver if they don't exist.
    Called once during startup or migrations.
    """
    try:
        async with get_checkpoint_saver() as saver:
            await saver.setup()
            logger.info("LangGraph checkpoint tables initialized successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize LangGraph checkpoints schema: {e}")
