"""
Pruebas unitarias para core/history_repository.py.
Usa una base de datos SQLite temporal aislada vía monkeypatch sin tocar %APPDATA%.
"""

import os
import pytest

import core.history_repository as hr_module
from core.history_repository import HistoryRepository


@pytest.fixture
def temp_history_repo(tmp_path, monkeypatch):
    """Aísla el singleton HistoryRepository apuntando a una BD temporal."""
    db_file = str(tmp_path / "test_history.db")
    monkeypatch.setattr(hr_module, "get_db_path", lambda: db_file)
    monkeypatch.setattr(HistoryRepository, "_instance", None)

    repo = HistoryRepository(db_path=db_file)
    yield repo


class TestHistoryRepository:
    """Verifica el contrato de persistencia y consulta de HistoryRepository."""

    def test_add_record_and_get_history_schema_and_order(self, temp_history_repo, tmp_path):
        in_file = tmp_path / "origen.pdf"
        out_file = tmp_path / "resultado.pdf"
        in_file.write_bytes(b"%PDF-1.4 origen")
        out_file.write_bytes(b"%PDF-1.4 out")

        id1 = temp_history_repo.add_record(
            tool_id="merge",
            input_path=str(in_file),
            output_path=str(out_file),
            status="SUCCESS",
        )
        id2 = temp_history_repo.add_record(
            tool_id="compress",
            input_path=str(in_file),
            output_path=str(out_file),
            status="SUCCESS",
        )
        id3 = temp_history_repo.add_record(
            tool_id="split",
            input_path=str(in_file),
            output_path=str(out_file),
            status="FAILED",
        )

        assert id1 < id2 < id3

        rows = temp_history_repo.get_history(limit=2)
        assert isinstance(rows, list)
        assert len(rows) == 2

        # Orden id DESC
        assert rows[0]["id"] == id3
        assert rows[1]["id"] == id2

        expected_keys = {
            "id",
            "timestamp",
            "tool_id",
            "input_path",
            "output_path",
            "file_size_before",
            "file_size_after",
            "status",
        }
        assert set(rows[0].keys()) == expected_keys
        assert rows[0]["tool_id"] == "split"
        assert rows[0]["input_path"] == str(in_file)
        assert rows[0]["output_path"] == str(out_file)
        assert rows[0]["file_size_before"] == os.path.getsize(in_file)
        assert rows[0]["file_size_after"] == os.path.getsize(out_file)

    def test_status_normalized_to_uppercase(self, temp_history_repo):
        temp_history_repo.add_record(tool_id="compress", status="success")
        temp_history_repo.add_record(tool_id="repair", status="failed")

        rows = temp_history_repo.get_history(limit=10)
        assert rows[0]["status"] == "FAILED"
        assert rows[1]["status"] == "SUCCESS"

    def test_none_paths_stored_as_empty_strings(self, temp_history_repo):
        temp_history_repo.add_record(
            tool_id="ai_assistant",
            input_path=None,
            output_path=None,
            status="SUCCESS",
        )

        rows = temp_history_repo.get_history(limit=5)
        assert len(rows) == 1
        assert rows[0]["input_path"] == ""
        assert rows[0]["output_path"] == ""

    def test_clear_history_commits_without_vacuum_transaction_error_and_preserves_chats(
        self, temp_history_repo
    ):
        from core.database.chat_repository import ChatRepository

        chat_repo = ChatRepository(db_path=temp_history_repo.db_path)
        conv_id = chat_repo.create_conversation("Hilo de prueba")
        chat_repo.add_message(conv_id, "user", "Mensaje persistente")

        temp_history_repo.add_record(tool_id="merge", status="SUCCESS")
        temp_history_repo.add_record(tool_id="compress", status="SUCCESS")
        assert len(temp_history_repo.get_history(limit=10)) == 2

        assert temp_history_repo.clear_history() is True
        assert temp_history_repo.get_history(limit=10) == []

        # ADR-015: limpiar auditoría nunca debe borrar conversaciones del chat
        assert chat_repo.get_conversation(conv_id) is not None
        assert len(chat_repo.get_messages(conv_id)) == 1
