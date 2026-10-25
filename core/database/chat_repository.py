"""
Módulo de repositorio de chat de base de datos relacional SQLite FTS5 (v1.1.0 Onyx).
Punto de acceso oficial conforme a DEC-008 / ADR-015.
"""
from core.history.chat_repository import ChatRepository, _utc_now_iso

__all__ = ["ChatRepository", "_utc_now_iso"]
