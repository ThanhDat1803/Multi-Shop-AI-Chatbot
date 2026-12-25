from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from app.core.database import create_db_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]

EXPECTED_TABLES = {
    "admins",
    "stores",
    "documents",
    "knowledge_chunks",
    "faqs",
    "products",
    "policies",
    "conversations",
    "messages",
    "message_sources",
}

STORE_SCOPED_TABLES = {
    "documents",
    "knowledge_chunks",
    "faqs",
    "products",
    "policies",
    "conversations",
}


def test_alembic_upgrade_head_creates_schema_and_indexes(tmp_path: Path) -> None:
    db_file = tmp_path / "migration_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)

    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(db_url)
    try:
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        assert EXPECTED_TABLES.issubset(tables)

        for table in STORE_SCOPED_TABLES:
            columns = {col["name"] for col in inspector.get_columns(table)}
            assert "store_id" in columns, f"Thieu store_id tren bang {table}"
            indexes = inspector.get_indexes(table)
            indexed_cols = {
                col for idx in indexes for col in (idx.get("column_names") or [])
            }
            assert "store_id" in indexed_cols, f"Thieu chi muc store_id tren bang {table}"
    finally:
        engine.dispose()
