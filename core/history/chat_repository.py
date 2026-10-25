"""
Capa de persistencia relacional y búsqueda semántica/FTS5 para la memoria conversacional
del Asistente IA de SupraPDF Studio (v1.1.0).
Implementa ADR-015: Tablas dedicadas en history.db con aislamiento total de la auditoría.
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, Generator, List, Optional

from core.history_repository import get_db_path


def _utc_now_iso() -> str:
    """Retorna la estampa de tiempo actual en formato ISO 8601 UTC."""
    return datetime.now(timezone.utc).isoformat()


class ChatRepository:
    """
    Repositorio thread-safe de conversaciones y mensajes con índice FTS5.
    Gestiona la persistencia en history.db con soporte para WAL y borrado en cascada.
    """
    _instance: Optional[ChatRepository] = None
    _singleton_lock = threading.RLock()

    def __new__(cls, db_path: Optional[str] = None, *args, **kwargs) -> ChatRepository:
        # Permitir instancias separadas para pruebas unitarias con db_path explícito
        if db_path is not None:
            obj = super().__new__(cls)
            obj._initialized = False
            return obj

        if not cls._instance:
            with cls._singleton_lock:
                if not cls._instance:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self, db_path: Optional[str] = None):
        if getattr(self, "_initialized", False):
            return
        self.db_path = db_path or get_db_path()
        self._lock = threading.RLock()
        self._mem_conn: Optional[sqlite3.Connection] = None
        self._init_db()
        self._initialized = True

    def _get_connection(self) -> sqlite3.Connection:
        """Crea una conexión SQLite con soporte de claves foráneas y timeout."""
        if self.db_path == ":memory:":
            if self._mem_conn is None:
                self._mem_conn = sqlite3.connect(":memory:", timeout=15.0, check_same_thread=False)
                self._mem_conn.row_factory = sqlite3.Row
                self._mem_conn.execute("PRAGMA foreign_keys = ON;")
                self._mem_conn.execute("PRAGMA busy_timeout = 15000;")
            return self._mem_conn

        conn = sqlite3.connect(self.db_path, timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA busy_timeout = 15000;")
        # Habilitar WAL mode si la base de datos es un archivo físico en disco
        conn.execute("PRAGMA journal_mode = WAL;")
        return conn

    @contextmanager
    def _connection(self) -> Generator[sqlite3.Connection, None, None]:
        """Context manager que administra transacciones y cierra handles en disco."""
        conn = self._get_connection()
        try:
            with conn:
                yield conn
        finally:
            if self.db_path != ":memory:":
                conn.close()

    def close(self) -> None:
        """Cierra conexiones activas si existen."""
        with self._lock:
            if self._mem_conn is not None:
                try:
                    self._mem_conn.close()
                except Exception:
                    pass
                self._mem_conn = None

    def _init_db(self) -> None:
        """Crea el esquema relacional, tabla virtual FTS5 y disparadores si no existen."""
        with self._lock:
            with self._connection() as conn:
                cursor = conn.cursor()

                # 1. Tabla de conversaciones
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS chat_conversations (
                        id TEXT PRIMARY KEY,
                        title TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        is_pinned INTEGER DEFAULT 0
                    );
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_chat_conversations_updated 
                    ON chat_conversations (is_pinned DESC, updated_at DESC);
                """)

                # 2. Tabla de mensajes
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS chat_messages (
                        id TEXT PRIMARY KEY,
                        conversation_id TEXT NOT NULL,
                        role TEXT NOT NULL,
                        content TEXT NOT NULL,
                        metadata_json TEXT DEFAULT '{}',
                        created_at TEXT NOT NULL,
                        FOREIGN KEY (conversation_id) REFERENCES chat_conversations(id) ON DELETE CASCADE
                    );
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_chat_messages_conv_created 
                    ON chat_messages (conversation_id, created_at ASC);
                """)

                # 3. Tabla virtual FTS5 para búsqueda de texto completo
                cursor.execute("""
                    CREATE VIRTUAL TABLE IF NOT EXISTS chat_messages_fts USING fts5 (
                        id UNINDEXED,
                        conversation_id UNINDEXED,
                        content,
                        tokenize='unicode61'
                    );
                """)

                # 4. Triggers de sincronización automática FTS5
                cursor.execute("""
                    CREATE TRIGGER IF NOT EXISTS trg_chat_messages_ai 
                    AFTER INSERT ON chat_messages
                    BEGIN
                        INSERT INTO chat_messages_fts(id, conversation_id, content)
                        VALUES (new.id, new.conversation_id, new.content);
                    END;
                """)

                cursor.execute("""
                    CREATE TRIGGER IF NOT EXISTS trg_chat_messages_ad 
                    AFTER DELETE ON chat_messages
                    BEGIN
                        DELETE FROM chat_messages_fts WHERE id = old.id;
                    END;
                """)

                cursor.execute("""
                    CREATE TRIGGER IF NOT EXISTS trg_chat_messages_au 
                    AFTER UPDATE ON chat_messages
                    BEGIN
                        DELETE FROM chat_messages_fts WHERE id = old.id;
                        INSERT INTO chat_messages_fts(id, conversation_id, content)
                        VALUES (new.id, new.conversation_id, new.content);
                    END;
                """)

    # =========================================================================
    # Operaciones sobre Conversaciones
    # =========================================================================

    def create_conversation(
        self,
        title: str = "Nueva conversación",
        conversation_id: Optional[str] = None,
        is_pinned: bool = False
    ) -> str:
        """Crea una nueva conversación y retorna su ID único."""
        conv_id = conversation_id or str(uuid.uuid4())
        now = _utc_now_iso()
        pinned_int = 1 if is_pinned else 0

        with self._lock:
            with self._connection() as conn:
                conn.execute(
                    """
                    INSERT INTO chat_conversations (id, title, created_at, updated_at, is_pinned)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (conv_id, title.strip() or "Conversación sin título", now, now, pinned_int)
                )
        return conv_id

    def get_conversation(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """Obtiene los detalles de una conversación por su ID."""
        with self._lock:
            with self._connection() as conn:
                row = conn.execute(
                    """
                    SELECT id, title, created_at, updated_at, is_pinned
                    FROM chat_conversations
                    WHERE id = ?
                    """,
                    (conversation_id,)
                ).fetchone()
                if row:
                    return {
                        "id": row["id"],
                        "title": row["title"],
                        "created_at": row["created_at"],
                        "updated_at": row["updated_at"],
                        "is_pinned": bool(row["is_pinned"])
                    }
                return None

    def list_conversations(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """Lista las conversaciones ordenadas por fijadas y fecha de actualización más reciente."""
        with self._lock:
            with self._connection() as conn:
                rows = conn.execute(
                    """
                    SELECT id, title, created_at, updated_at, is_pinned
                    FROM chat_conversations
                    ORDER BY is_pinned DESC, updated_at DESC
                    LIMIT ? OFFSET ?
                    """,
                    (limit, offset)
                ).fetchall()
                return [
                    {
                        "id": r["id"],
                        "title": r["title"],
                        "created_at": r["created_at"],
                        "updated_at": r["updated_at"],
                        "is_pinned": bool(r["is_pinned"])
                    }
                    for r in rows
                ]

    def update_conversation_title(self, conversation_id: str, title: str) -> bool:
        """Actualiza el título de una conversación."""
        now = _utc_now_iso()
        with self._lock:
            with self._connection() as conn:
                cursor = conn.execute(
                    """
                    UPDATE chat_conversations
                    SET title = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (title.strip(), now, conversation_id)
                )
                return cursor.rowcount > 0

    def toggle_pin_conversation(self, conversation_id: str, is_pinned: Optional[bool] = None) -> bool:
        """Fija o desfija una conversación."""
        with self._lock:
            with self._connection() as conn:
                if is_pinned is None:
                    current = conn.execute(
                        "SELECT is_pinned FROM chat_conversations WHERE id = ?",
                        (conversation_id,)
                    ).fetchone()
                    if not current:
                        return False
                    new_val = 0 if current["is_pinned"] else 1
                else:
                    new_val = 1 if is_pinned else 0

                cursor = conn.execute(
                    "UPDATE chat_conversations SET is_pinned = ?, updated_at = ? WHERE id = ?",
                    (new_val, _utc_now_iso(), conversation_id)
                )
                return cursor.rowcount > 0

    def delete_conversation(self, conversation_id: str) -> bool:
        """
        Elimina una conversación y, en cascada, todos sus mensajes asociados y entradas FTS5.
        """
        with self._lock:
            with self._connection() as conn:
                cursor = conn.execute(
                    "DELETE FROM chat_conversations WHERE id = ?",
                    (conversation_id,)
                )
                return cursor.rowcount > 0

    def count_conversations(self) -> int:
        """Retorna el número total de conversaciones existentes."""
        with self._lock:
            with self._connection() as conn:
                row = conn.execute("SELECT COUNT(*) AS total FROM chat_conversations").fetchone()
                return int(row["total"]) if row else 0

    # =========================================================================
    # Operaciones sobre Mensajes
    # =========================================================================

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        message_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Inserta un nuevo mensaje en una conversación y actualiza la estampa de la conversación.
        El disparador SQL actualiza automáticamente el índice FTS5.
        """
        msg_id = message_id or str(uuid.uuid4())
        now = _utc_now_iso()
        meta_str = json.dumps(metadata or {}, ensure_ascii=False)

        with self._lock:
            with self._connection() as conn:
                # 1. Asegurar que la conversación existe (si no existe, crearla automáticamente)
                conv_exists = conn.execute(
                    "SELECT 1 FROM chat_conversations WHERE id = ?",
                    (conversation_id,)
                ).fetchone()
                if not conv_exists:
                    conn.execute(
                        """
                        INSERT INTO chat_conversations (id, title, created_at, updated_at, is_pinned)
                        VALUES (?, ?, ?, ?, 0)
                        """,
                        (conversation_id, content[:40].strip() or "Nueva conversación", now, now)
                    )

                # 2. Insertar mensaje
                conn.execute(
                    """
                    INSERT INTO chat_messages (id, conversation_id, role, content, metadata_json, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (msg_id, conversation_id, role, content, meta_str, now)
                )

                # 3. Actualizar updated_at de la conversación
                conn.execute(
                    "UPDATE chat_conversations SET updated_at = ? WHERE id = ?",
                    (now, conversation_id)
                )
        return msg_id

    def get_messages(
        self,
        conversation_id: str,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Obtiene la lista de mensajes de una conversación ordenados cronológicamente."""
        query = """
            SELECT id, conversation_id, role, content, metadata_json, created_at
            FROM chat_messages
            WHERE conversation_id = ?
            ORDER BY created_at ASC
        """
        params: List[Any] = [conversation_id]
        if limit is not None:
            query += " LIMIT ?"
            params.append(limit)

        with self._lock:
            with self._connection() as conn:
                rows = conn.execute(query, tuple(params)).fetchall()
                results: List[Dict[str, Any]] = []
                for r in rows:
                    try:
                        meta = json.loads(r["metadata_json"])
                    except Exception:
                        meta = {}
                    results.append({
                        "id": r["id"],
                        "conversation_id": r["conversation_id"],
                        "role": r["role"],
                        "content": r["content"],
                        "metadata": meta,
                        "created_at": r["created_at"]
                    })
                return results

    def get_message(self, message_id: str) -> Optional[Dict[str, Any]]:
        """Obtiene un mensaje individual por su ID."""
        with self._lock:
            with self._connection() as conn:
                row = conn.execute(
                    """
                    SELECT id, conversation_id, role, content, metadata_json, created_at
                    FROM chat_messages
                    WHERE id = ?
                    """,
                    (message_id,)
                ).fetchone()
                if not row:
                    return None
                try:
                    meta = json.loads(row["metadata_json"])
                except Exception:
                    meta = {}
                return {
                    "id": row["id"],
                    "conversation_id": row["conversation_id"],
                    "role": row["role"],
                    "content": row["content"],
                    "metadata": meta,
                    "created_at": row["created_at"]
                }

    def delete_message(self, message_id: str) -> bool:
        """Elimina un mensaje por su ID. El trigger SQL lo remueve de FTS5."""
        with self._lock:
            with self._connection() as conn:
                cursor = conn.execute("DELETE FROM chat_messages WHERE id = ?", (message_id,))
                return cursor.rowcount > 0

    def count_messages(self, conversation_id: Optional[str] = None) -> int:
        """Retorna el número de mensajes, filtrado opcionalmente por conversación."""
        with self._lock:
            with self._connection() as conn:
                if conversation_id:
                    row = conn.execute(
                        "SELECT COUNT(*) AS total FROM chat_messages WHERE conversation_id = ?",
                        (conversation_id,)
                    ).fetchone()
                else:
                    row = conn.execute("SELECT COUNT(*) AS total FROM chat_messages").fetchone()
                return int(row["total"]) if row else 0

    # =========================================================================
    # Búsqueda de Texto Completo (FTS5)
    # =========================================================================

    def search_messages(
        self,
        query: str,
        conversation_id: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Ejecuta búsqueda de texto completo sobre los mensajes utilizando FTS5.
        Retorna los mensajes coincidentes con el snippet y título de la conversación.
        """
        clean_query = query.strip()
        if not clean_query:
            return []

        tokens = clean_query.split()
        fts_expr = " ".join(f'"{t.replace(chr(34), "")}"*' for t in tokens if t)
        if not fts_expr:
            return []

        sql = """
            SELECT 
                m.id,
                m.conversation_id,
                m.role,
                m.content,
                m.metadata_json,
                m.created_at,
                c.title AS conversation_title,
                snippet(chat_messages_fts, 2, '<b>', '</b>', '...', 15) AS snippet
            FROM chat_messages_fts fts
            JOIN chat_messages m ON m.id = fts.id
            JOIN chat_conversations c ON c.id = m.conversation_id
            WHERE chat_messages_fts MATCH ?
        """
        params: List[Any] = [fts_expr]

        if conversation_id:
            sql += " AND m.conversation_id = ?"
            params.append(conversation_id)

        sql += " ORDER BY rank LIMIT ?"
        params.append(limit)

        with self._lock:
            with self._connection() as conn:
                try:
                    rows = conn.execute(sql, tuple(params)).fetchall()
                except sqlite3.OperationalError:
                    fallback_expr = f'"{clean_query.replace(chr(34), "")}"'
                    params[0] = fallback_expr
                    rows = conn.execute(sql, tuple(params)).fetchall()

                results: List[Dict[str, Any]] = []
                for r in rows:
                    try:
                        meta = json.loads(r["metadata_json"])
                    except Exception:
                        meta = {}
                    results.append({
                        "id": r["id"],
                        "conversation_id": r["conversation_id"],
                        "role": r["role"],
                        "content": r["content"],
                        "metadata": meta,
                        "created_at": r["created_at"],
                        "conversation_title": r["conversation_title"],
                        "snippet": r["snippet"]
                    })
                return results

    def clear_all_chats(self) -> None:
        """
        Purga todas las conversaciones y mensajes de chat.
        NO afecta la tabla 'operations' de auditoría.
        """
        with self._lock:
            with self._connection() as conn:
                conn.execute("DELETE FROM chat_messages;")
                conn.execute("DELETE FROM chat_conversations;")
                conn.execute("DELETE FROM chat_messages_fts;")
