"""
Pruebas unitarias para la capa de persistencia conversacional y búsqueda FTS5 (core/history/chat_repository.py).
Certifica operaciones CRUD, disparadores de sincronización FTS5, integridad referencial y aislamiento.
"""

import os
import tempfile
import threading
import pytest
from core.history.chat_repository import ChatRepository


@pytest.fixture
def repo():
    """Proporciona una instancia limpia y aislada de ChatRepository en memoria."""
    return ChatRepository(":memory:")


class TestChatRepositoryConversations:
    """Pruebas CRUD para la entidad de conversación."""

    def test_create_and_get_conversation(self, repo):
        conv_id = repo.create_conversation(title="Auditoría Contrato 2026", is_pinned=True)
        assert conv_id is not None

        conv = repo.get_conversation(conv_id)
        assert conv is not None
        assert conv["id"] == conv_id
        assert conv["title"] == "Auditoría Contrato 2026"
        assert conv["is_pinned"] is True
        assert conv["created_at"] is not None
        assert conv["updated_at"] is not None

    def test_update_conversation_title(self, repo):
        conv_id = repo.create_conversation(title="Título Inicial")
        updated = repo.update_conversation_title(conv_id, "Título Modificado")
        assert updated is True

        conv = repo.get_conversation(conv_id)
        assert conv["title"] == "Título Modificado"

    def test_toggle_pin_conversation(self, repo):
        conv_id = repo.create_conversation(title="Chat Normal", is_pinned=False)
        conv = repo.get_conversation(conv_id)
        assert conv["is_pinned"] is False

        # Fijar
        repo.toggle_pin_conversation(conv_id, is_pinned=True)
        assert repo.get_conversation(conv_id)["is_pinned"] is True

        # Alternar
        repo.toggle_pin_conversation(conv_id)
        assert repo.get_conversation(conv_id)["is_pinned"] is False

    def test_list_conversations_order(self, repo):
        # Crear 3 conversaciones: una no fijada vieja, una fijada, una no fijada nueva
        c1 = repo.create_conversation("Chat 1 Normal", is_pinned=False)
        c2 = repo.create_conversation("Chat 2 Fijado", is_pinned=True)
        c3 = repo.create_conversation("Chat 3 Normal Reciente", is_pinned=False)

        convs = repo.list_conversations()
        assert len(convs) == 3
        # El fijado debe ser el primero independientemente de su fecha
        assert convs[0]["id"] == c2
        assert convs[0]["is_pinned"] is True

    def test_delete_conversation_cascades(self, repo):
        conv_id = repo.create_conversation("Conversación a borrar")
        m1 = repo.add_message(conv_id, "user", "Mensaje 1 sobre confidencialidad")
        m2 = repo.add_message(conv_id, "assistant", "Respuesta sobre cláusula confidencial")

        assert repo.count_messages(conv_id) == 2
        # Verificar que FTS5 indexó
        assert len(repo.search_messages("confidencialidad")) == 1

        # Borrar conversación
        deleted = repo.delete_conversation(conv_id)
        assert deleted is True

        # Conversación y mensajes deben haber desaparecido
        assert repo.get_conversation(conv_id) is None
        assert repo.count_messages(conv_id) == 0
        assert repo.get_message(m1) is None

        # FTS5 también debe haber limpiado las entradas vía trigger
        assert len(repo.search_messages("confidencialidad")) == 0


class TestChatRepositoryMessagesAndFTS:
    """Pruebas para mensajes y búsqueda de texto completo con FTS5."""

    def test_add_and_get_messages(self, repo):
        conv_id = repo.create_conversation("Chat RAG")
        m1 = repo.add_message(conv_id, "user", "¿Cuál es el plazo de entrega?", metadata={"doc": "anexo.pdf"})
        m2 = repo.add_message(conv_id, "assistant", "El plazo vence el 30 de noviembre según página 4.", metadata={"page": 4})

        messages = repo.get_messages(conv_id)
        assert len(messages) == 2
        assert messages[0]["role"] == "user"
        assert messages[0]["metadata"] == {"doc": "anexo.pdf"}
        assert messages[1]["role"] == "assistant"
        assert messages[1]["metadata"] == {"page": 4}

    def test_auto_create_conversation_on_message(self, repo):
        """Si se agrega un mensaje con un conversation_id nuevo, debe crearse la conversación."""
        new_conv_id = "conv_automatica_123"
        msg_id = repo.add_message(new_conv_id, "user", "Mensaje huérfano que crea hilo")

        conv = repo.get_conversation(new_conv_id)
        assert conv is not None
        assert "Mensaje huérfano" in conv["title"]
        assert repo.count_messages(new_conv_id) == 1

    def test_fts5_search_exact_and_prefix(self, repo):
        c1 = repo.create_conversation("Licitación Pública")
        repo.add_message(c1, "user", "Por favor extrae los requerimientos de ciberseguridad y criptografía.")
        repo.add_message(c1, "assistant", "Se requiere algoritmo AES-256 y firma RSA con certificados X.509.")

        # Búsqueda por palabra exacta
        res1 = repo.search_messages("ciberseguridad")
        assert len(res1) == 1
        assert "<b>ciberseguridad</b>" in res1[0]["snippet"]
        assert res1[0]["conversation_title"] == "Licitación Pública"

        # Búsqueda por prefijo
        res2 = repo.search_messages("cripto")
        assert len(res2) == 1
        assert "<b>criptografía</b>" in res2[0]["snippet"]

        # Búsqueda de palabra no presente
        res3 = repo.search_messages("extraterrestre")
        assert len(res3) == 0

    def test_fts5_update_trigger(self, repo):
        """Verifica que modificar un mensaje actualice su contenido en FTS5."""
        conv_id = repo.create_conversation("Chat Edición")
        msg_id = repo.add_message(conv_id, "user", "Texto original con término clave Alfa")
        assert len(repo.search_messages("Alfa")) == 1

        # Actualizar directamente en base de datos
        with repo._get_connection() as conn:
            conn.execute("UPDATE chat_messages SET content = ? WHERE id = ?", ("Texto editado con término clave Beta", msg_id))
            conn.commit()

        # FTS5 debe haber actualizado: Alfa ya no existe, Beta sí
        assert len(repo.search_messages("Alfa")) == 0
        assert len(repo.search_messages("Beta")) == 1

    def test_thread_safe_concurrency(self):
        """Verifica que múltiples hilos escriban concurrentemente en disco con WAL sin bloqueos."""
        temp_dir = tempfile.mkdtemp()
        db_path = os.path.join(temp_dir, "test_concurrent.db")
        disk_repo = ChatRepository(db_path)

        conv_id = disk_repo.create_conversation("Hilo Concurrente")

        def worker_fn(thread_idx: int):
            for i in range(20):
                disk_repo.add_message(
                    conv_id,
                    "user",
                    f"Mensaje del hilo {thread_idx} iteracion {i}",
                    metadata={"thread": thread_idx, "i": i}
                )

        threads = [threading.Thread(target=worker_fn, args=(t,)) for t in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # Debe haber exactamente 100 mensajes
        total = disk_repo.count_messages(conv_id)
        assert total == 100

        # Limpiar
        if os.path.exists(db_path):
            os.remove(db_path)
        wal_path = db_path + "-wal"
        if os.path.exists(wal_path):
            os.remove(wal_path)
        shm_path = db_path + "-shm"
        if os.path.exists(shm_path):
            os.remove(shm_path)
        os.rmdir(temp_dir)
