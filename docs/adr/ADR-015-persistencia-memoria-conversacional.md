# ADR-015: Persistencia y Aislamiento de Memoria Conversacional del Asistente IA

**Estado:** Aceptado  
**Fecha:** 2026-10-25  
**Decisión Atómica Asociada:** `DEC-008`  
**Resolución:** Alternativa C (Tablas dedicadas en history.db con FTS5 para chats, separadas de la tabla de archivos recientes)  
**Requisitos Vinculados:** `F11` (Historial y Memoria por Chat), `F20` (RAG/QA Local), `TEC07` (Persistencia ACID)  
**Autor:** Especialista en Bases de Datos y Experiencia Conversacional  

---

### Contexto y Problema
En SupraPDF Studio v1.0.3, las interacciones con el Asistente IA son efímeras y volátiles. El estado del chat reside en una simple variable en memoria RAM (`self.active_session_context` en [ui/panels/ai_chat_panel.py](file:///c:/Projects/SupraPDF_Studio/ui/panels/ai_chat_panel.py#L776-L785)). Al cerrar la aplicación o pulsar "Nueva Sesión", todo el diálogo, los archivos adjuntos y el contexto de las operaciones previas se destruyen irreversiblemente. Asimismo, no existe la posibilidad de gestionar múltiples conversaciones paralelas por proyecto ni de buscar en el historial de mensajes pasados.

Para la versión 1.1.0 se requiere: (1) Persistencia local estructurada y transaccional de múltiples hilos de conversación; (2) Interfaz lateral en el panel de chat para listar, renombrar, cambiar y borrar conversaciones; (3) Aislamiento estricto de memoria contextual entre hilos (para que las variables y archivos del Chat A jamás contaminen las respuestas del Chat B); y (4) Garantía de privacidad absoluta en disco local.

---

### Alternativas Evaluadas

#### Alternativa A: Base de Datos Relacional Dedicada `chat_history.db` (SQLite 3 con Índices FTS5)
1. **Descripción técnica:** Creación de una base de datos SQLite independiente ubicada en `%APPDATA%/SupraPDF_Studio/chat_history.db`. Esquema relacional en tercera forma normal con tablas `threads` (id, title, created_at, updated_at, is_pinned), `messages` (id, thread_id, sender, text, intent_badge, timestamp, metadata_json), `attachments` (id, message_id, file_path, file_name, file_size) y tabla virtual `messages_fts` con módulo FTS5 para búsqueda de texto completo instantánea.
2. **Cómo funcionaría en la app:** `core/chat_repository.py` ofrece un servicio thread-safe con conexión WAL. `AIChatPanel` se divide en dos columnas: un panel lateral izquierdo colapsable con la lista de hilos ordenados por fecha y el área principal de chat a la derecha. Al hacer clic en un hilo, se cargan los mensajes de forma asíncrona.
3. **Ventajas:** Integridad referencial ACID estricta; búsqueda instantánea mediante FTS5 en miles de mensajes pasados; separación física entre el log de auditoría operativa de la suite (`history.db`) y las conversaciones humanas (`chat_history.db`), permitiendo al usuario purgar o respaldar sus chats de forma independiente; esquema de migración de versiones transparente mediante `PRAGMA user_version`.
4. **Desventajas:** Añade un segundo archivo `.db` en la carpeta de AppData.
5. **Coste y esfuerzo:** Medio (M). El patrón de repositorio ya está probado con éxito en `HistoryRepository`.
6. **Impacto en arquitectura:** Mínimo. Encapsulado en un repositorio desacoplado.
7. **Dependencias y licencias:** `sqlite3` estándar (Dominio Público). Cero dependencias externas.
8. **Rendimiento:** Ultrarrápido: inserciones en < 2 ms y lecturas de 100 mensajes en < 5 ms con índices B-Tree.
9. **Impacto UX:** El estándar de oro esperado por usuarios de asistentes modernos (ChatGPT / Claude / Copilot).
10. **Efecto en instalador:** Cero MiB adicionales.
11. **Privacidad y Offline:** 100% Offline. Los datos permanecen estrictamente bajo el control del usuario en su disco local.
12. **Riesgos y regresión:** Fugas de transacciones si no se usa context manager; mitigado con `with conn:` automático.
13. **Mantenibilidad:** Máxima. El SQL relacional es universal, robusto y fácil de auditar.
14. **Pruebas necesarias:** Pruebas unitarias de concurrencia multihilo, borrado en cascada y transacciones fallidas con rollback.
15. **Documentación a actualizar:** Diagrama de entidad-relación y especificación del historial de chat.
16. **Viabilidad v1.1.0:** Totalmente viable y recomendada.

#### Alternativa B: Almacenamiento Transaccional en Archivos JSON por Hilo (`data/chats/{uuid}.json`)
1. **Descripción técnica:** Almacenar cada conversación como un archivo JSON individual dentro de la carpeta `%APPDATA%/SupraPDF_Studio/chats/`, donde el nombre del archivo es un identificador único UUIDv4 y su contenido es la lista serializada de mensajes y adjuntos.
2. **Cómo funcionaría en la app:** Al listar conversaciones, la app lee los encabezados de todos los archivos `.json` de la carpeta. Al enviar un mensaje, sobreescribe atómicamente el archivo del hilo activo.
3. **Ventajas:** Inspección trivial en texto plano; fácil exportación o importación manual de chats copiando un archivo.
4. **Desventajas:** No escalable: buscar texto a través de 50 chats requiere abrir y parsear 50 archivos JSON en disco; riesgo de corrupción de datos si la aplicación se cierra abruptamente a mitad de la escritura; sin soporte para consultas relacionales o índices.
5. **Coste y esfuerzo:** Bajo-Medio (S-M).
6. **Impacto en arquitectura:** Desorden en el sistema de archivos con múltiples archivos sueltos.
7. **Dependencias y licencias:** `json` estándar.
8. **Rendimiento:** Se degrada progresivamente conforme el usuario acumula decenas de conversaciones.
9. **Impacto UX:** Búsqueda lenta de mensajes antiguos.
10. **Efecto en instalador:** Cero MiB.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Corrupción de JSON por escrituras concurrentes o cortes de energía.
13. **Mantenibilidad:** Media.
14. **Pruebas necesarias:** Pruebas de escritura atómica con archivo temporal + rename.
15. **Documentación a actualizar:** Estructura del directorio de almacenamiento.
16. **Viabilidad v1.1.0:** Funcional pero frágil frente a SQLite.

#### Alternativa C: Esquema Unificado en la Base de Datos Existente `history.db`
1. **Descripción técnica:** Extender la base de datos existente `history.db` (gestionada actualmente por `HistoryRepository`) añadiendo dos tablas adicionales: `chat_threads` y `chat_messages`.
2. **Cómo funcionaría en la app:** Se reutiliza la conexión y clase existente en `core/history_repository.py`, ampliando sus métodos con `create_chat_thread()`, `add_chat_message()`, etc.
3. **Ventajas:** Un solo archivo de base de datos en AppData para toda la suite; menor código de inicialización de conexiones.
4. **Desventajas:** Acopla fuertemente el registro de auditoría de herramientas PDF (que suele purgarse en entornos empresariales con la opción de "Borrar Historial") con las conversaciones del usuario, provocando que si el usuario limpia el historial de archivos procesados, borre inadvertidamente sus conversaciones del asistente.
5. **Coste y esfuerzo:** Bajo (S).
6. **Impacto en arquitectura:** Regular. Viola el principio de responsabilidad única (SRP).
7. **Dependencias y licencias:** `sqlite3`.
8. **Rendimiento:** Alto.
9. **Impacto UX:** Confuso: los usuarios no distinguen si "Limpiar Historial" borra solo registros de archivos o también los chats.
10. **Efecto en instalador:** Cero MiB.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Borrado accidental de chats valiosos durante la purga de auditoría.
13. **Mantenibilidad:** Media.
14. **Pruebas necesarias:** Pruebas de migración del schema existente de `history.db`.
15. **Documentación a actualizar:** `core/history_repository.py`.
16. **Viabilidad v1.1.0:** Viable pero con riesgo de mala experiencia de usuario.

---

### Tabla Comparativa Multicriterio

| Criterio de Evaluación | Alternativa A (SQLite `chat_history.db` Dedicada) | Alternativa B (JSON Individual por Hilo) | Alternativa C (Unificado en `history.db`) |
| :--- | :---: | :---: | :---: |
| **Integridad Transaccional ACID** | **100% Garantizada (WAL Mode)** | Pobre (Riesgo de corrupción) | 100% Garantizada |
| **Búsqueda de Texto Completo** | **Instantánea (FTS5 Index)** | Muy Lenta (O(N) parseos) | Instantánea (FTS5) |
| **Aislamiento de Purga de Datos** | **Excelente (Independiente)** | Excelente (Por archivo) | **Peligroso (Riesgo de purga mixta)** |
| **Escalabilidad (1000+ mensajes)** | **Sobresaliente** | Pobre | Sobresaliente |
| **Separación de Responsabilidades** | **Máxima (SRP)** | Media | Baja |
| **Facilidad de Migración de Esquema** | **Alta (`PRAGMA user_version`)** | Compleja | Alta |

---

### Decisión Adoptada y Dictamen Técnico
**Decisión Aprobada:** **Alternativa C (Tablas dedicadas en history.db con FTS5 para chats, separadas de la tabla de archivos recientes)**.  
*Justificación:* Se aprueba mantener un único archivo de base de datos SQLite `history.db` en el perfil de usuario para centralizar la persistencia de la aplicación, implementando tablas dedicadas e independientes (`chat_conversations`, `chat_messages`) con índice `chat_messages_fts` (FTS5). Las rutinas de limpieza de archivos recientes (`operations`) no afectarán las tablas de chat, manteniendo simplicidad operativa sin dispersión de archivos en disco.

*Estado de la Decisión: Aceptado.*
