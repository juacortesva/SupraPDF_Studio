"""
Repositorio thread-safe de historial y auditoría local para SupraPDF Studio (v1.1.2 Onyx).
Gestiona la persistencia de operaciones en %APPDATA%/SupraPDF_Studio/history.db
(compartiendo archivo con ChatRepository en tablas independientes conforme a ADR-015).
"""

import os
import sqlite3
import shutil
import threading
from contextlib import contextmanager
from datetime import datetime
from typing import Optional, List, Dict, Any, Generator


def get_db_path() -> str:
    """Retorna la ruta absoluta a la base de datos de historial en AppData."""
    appdata = os.getenv("APPDATA") or os.path.expanduser("~")
    base_dir = os.path.join(appdata, "SupraPDF_Studio")
    os.makedirs(base_dir, exist_ok=True)
    target_db = os.path.join(base_dir, "history.db")

    # Migración transparente de base de datos previa si existe
    legacy_db = os.path.join(appdata, "SupraPDF Studio", "history.db")
    if not os.path.exists(target_db) and os.path.exists(legacy_db):
        try:
            shutil.copy2(legacy_db, target_db)
        except Exception:
            pass

    return target_db


class HistoryRepository:
    """Manejador SQLite thread-safe para registrar y consultar operaciones."""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self, db_path: Optional[str] = None):
        if getattr(self, "_initialized", False):
            return
        self.db_path = db_path or get_db_path()
        self._db_lock = threading.Lock()
        self._init_db()
        self._initialized = True

    def _get_connection(self) -> sqlite3.Connection:
        """Crea una conexión con timeout y soporte de concurrencia."""
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 10000;")
        return conn

    @contextmanager
    def _connection(self) -> Generator[sqlite3.Connection, None, None]:
        """Administra transacción (commit/rollback) y garantiza el cierre del handle SQLite."""
        conn = self._get_connection()
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_db(self):
        """Inicializa el esquema de la base de datos si no existe."""
        with self._db_lock:
            with self._connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS operations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        tool_id TEXT NOT NULL,
                        input_path TEXT,
                        output_path TEXT,
                        file_size_before INTEGER DEFAULT 0,
                        file_size_after INTEGER DEFAULT 0,
                        status TEXT NOT NULL
                    )
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_operations_timestamp 
                    ON operations (timestamp DESC)
                """)

    def add_record(
        self,
        tool_id: str,
        input_path: Optional[str] = None,
        output_path: Optional[str] = None,
        file_size_before: int = 0,
        file_size_after: int = 0,
        status: str = "SUCCESS",
        timestamp: Optional[str] = None
    ) -> int:
        """
        Inserta un nuevo registro de auditoría. Thread-safe.
        Calcula tamaños de archivo automáticamente si no se especifican y existen en disco.
        """
        if file_size_before == 0 and input_path and os.path.exists(input_path):
            try:
                file_size_before = os.path.getsize(input_path)
            except Exception:
                pass

        if file_size_after == 0 and output_path and os.path.exists(output_path):
            try:
                file_size_after = os.path.getsize(output_path)
            except Exception:
                pass

        ts = timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with self._db_lock:
            with self._connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO operations (
                        timestamp, tool_id, input_path, output_path,
                        file_size_before, file_size_after, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    ts,
                    str(tool_id),
                    str(input_path) if input_path else "",
                    str(output_path) if output_path else "",
                    int(file_size_before),
                    int(file_size_after),
                    str(status).upper()
                ))
                return cursor.lastrowid

    def get_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Consulta el historial ordenado de forma descendente por fecha."""
        with self._db_lock:
            with self._connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, timestamp, tool_id, input_path, output_path,
                           file_size_before, file_size_after, status
                    FROM operations
                    ORDER BY id DESC
                    LIMIT ?
                """, (int(limit),))
                rows = cursor.fetchall()
                return [dict(row) for row in rows]

    def clear_history(self) -> bool:
        """Elimina todos los registros de auditoría sin afectar otras tablas (p. ej. chat_*)."""
        with self._db_lock:
            with self._connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM operations")

            # Reclamación opcional de espacio fuera de transacción (SQLite prohíbe VACUUM dentro de BEGIN).
            conn_vac = None
            try:
                conn_vac = self._get_connection()
                conn_vac.isolation_level = None
                conn_vac.execute("VACUUM")
            except sqlite3.OperationalError:
                # Si otro lector WAL mantiene la BD abierta, el DELETE ya quedó confirmado.
                pass
            finally:
                if conn_vac is not None:
                    conn_vac.close()
            return True

    def delete_record(self, record_id: int) -> bool:
        """Elimina un registro específico por su id."""
        with self._db_lock:
            with self._connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM operations WHERE id = ?", (int(record_id),))
                return cursor.rowcount > 0


# Instancia compartida global
history_repo = HistoryRepository()
