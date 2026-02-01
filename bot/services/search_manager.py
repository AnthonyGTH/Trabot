"""Manage active searches per chat with SQLite persistence."""

import json
import os
import sqlite3
from datetime import datetime
from typing import List, Optional
import uuid

from bot.models import SearchConfig
from config.settings import settings


def _get_db_path() -> str:
    path = settings.DB_PATH
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    return path


def _init_db(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS searches (
            id TEXT PRIMARY KEY,
            chat_id INTEGER NOT NULL,
            config_json TEXT NOT NULL,
            status TEXT DEFAULT 'active',
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_searches_chat ON searches(chat_id)")
    conn.commit()


def add_search(chat_id: int, config: SearchConfig) -> tuple[str, Optional[str]]:
    """
    Add a search. Returns (search_id, error_message).
    error_message is set if limit exceeded.
    """
    path = _get_db_path()
    with sqlite3.connect(path) as conn:
        _init_db(conn)
        count = conn.execute(
            "SELECT COUNT(*) FROM searches WHERE chat_id = ? AND status = 'active'",
            (chat_id,),
        ).fetchone()[0]
        if count >= settings.MAX_ACTIVE_SEARCHES_PER_CHAT:
            return (
                "",
                f"Ya tienes {count} búsquedas activas. Elimina una con /remove antes de agregar otra.",
            )
        search_id = str(uuid.uuid4())[:8]
        config_dict = config.model_dump_json_compat()
        conn.execute(
            "INSERT INTO searches (id, chat_id, config_json, status, created_at) VALUES (?, ?, ?, 'active', ?)",
            (search_id, chat_id, json.dumps(config_dict), datetime.utcnow().isoformat()),
        )
        conn.commit()
    return search_id, None


def list_searches(chat_id: int) -> List[tuple[str, SearchConfig, str]]:
    """Return list of (search_id, config, created_at) for active searches."""
    path = _get_db_path()
    with sqlite3.connect(path) as conn:
        _init_db(conn)
        rows = conn.execute(
            "SELECT id, config_json, created_at FROM searches WHERE chat_id = ? AND status = 'active' ORDER BY created_at DESC",
            (chat_id,),
        ).fetchall()
    result = []
    for row in rows:
        search_id, config_json, created_at = row
        try:
            data = json.loads(config_json)
            config = SearchConfig.from_storage(data)
            result.append((search_id, config, created_at))
        except Exception:
            continue
    return result


def remove_search(chat_id: int, search_id: str) -> bool:
    """Remove a search. Returns True if found and removed."""
    path = _get_db_path()
    with sqlite3.connect(path) as conn:
        _init_db(conn)
        cur = conn.execute(
            "UPDATE searches SET status = 'removed' WHERE id = ? AND chat_id = ? AND status = 'active'",
            (search_id, chat_id),
        )
        conn.commit()
        return cur.rowcount > 0


def get_search(chat_id: int, search_id: str) -> Optional[tuple[SearchConfig, str]]:
    """Get a search by id. Returns (config, created_at) or None."""
    path = _get_db_path()
    with sqlite3.connect(path) as conn:
        _init_db(conn)
        row = conn.execute(
            "SELECT config_json, created_at FROM searches WHERE id = ? AND chat_id = ? AND status = 'active'",
            (search_id, chat_id),
        ).fetchone()
    if not row:
        return None
    try:
        data = json.loads(row[0])
        config = SearchConfig.from_storage(data)
        return config, row[1]
    except Exception:
        return None


def get_all_active_searches_for_cron() -> List[tuple[int, str, SearchConfig]]:
    """Return all active searches across all chats for cron processing. (chat_id, search_id, config)."""
    path = _get_db_path()
    with sqlite3.connect(path) as conn:
        _init_db(conn)
        rows = conn.execute(
            "SELECT chat_id, id, config_json FROM searches WHERE status = 'active'"
        ).fetchall()
    result = []
    for row in rows:
        chat_id, search_id, config_json = row
        try:
            data = json.loads(config_json)
            config = SearchConfig.from_storage(data)
            result.append((chat_id, search_id, config))
        except Exception:
            continue
    return result
