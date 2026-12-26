# Estándar de Estilo de Código y Convenciones de Ingeniería — SupraPDF Studio

**Versión de referencia:** `v1.1.2 Onyx`  
**Licencia del proyecto:** `GNU AGPL-3.0-only` ([`LICENSE`](../LICENSE), [`ADR-023`](adr/ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md))  
**Stack oficial:** Python 3.11+ · PySide6 (Qt 6) · PyMuPDF (`fitz`) · `pikepdf` (QPDF) · SQLite 3 (WAL + FTS5) · Windows 10/11 x64  

---

## 1. Principios Innegociables del Repositorio

Todo código, script y documentación que ingrese a `SupraPDF_Studio` debe cumplir cuatro invariantes:

1. **Aislamiento 100% offline en la aplicación (`SupraPDF_Studio.exe`):** cero llamadas de red, cero SDKs de telemetría y cero APIs cloud en tiempo de ejecución. *(El único evento anónimo permitido es `installer_completed` en `installer/setup.iss` conforme a [`ADR-023`](adr/ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md) y [`PRIVACY.md`](../PRIVACY.md)).*
2. **Soberanía local y no-corrupción de archivos del usuario:** nunca sobrescribir salidas existentes sin protección incremental `(1)/(2)` y nunca tocar ni versionar datos reales del usuario (`config/user_settings.json`, `%APPDATA%\SupraPDF_Studio\history.db`).
3. **Interfaz reactiva y no bloqueante:** toda tarea `> 50 ms` se ejecuta en `QThread` / `PDFWorker`, con i18n en caliente en los 6 idiomas y paridad visual Onyx en temas Claro y Oscuro.
4. **Cobertura verificable en modo headless:** toda corrección o característica nueva debe contar con pruebas `pytest` deterministas bajo `QT_QPA_PLATFORM=offscreen`.

---

## 2. Convenciones de Nombres (*Case*) y Estructura de Carpetas

### 2.1 Mapa de convenciones por directorio

| Ámbito | Convención obligatoria | Ejemplos válidos |
| :--- | :--- | :--- |
| **Raíz — Estándares comunitarios/legales** | `UPPER_CASE.md` / `LICENSE` | `LICENSE`, `README.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, `PRIVACY.md`, `THIRD_PARTY_NOTICES.md` |
| **Raíz — Configuración y arranque** | `lower_snake_case` | `main.py`, `requirements.txt`, `pytest.ini`, `version_info.txt` |
| **Paquetes y módulos (`core/`, `ui/`, `utils/`, `tests/`)** | `snake_case.py` | `core/history_repository.py`, `ui/widgets/onyx_combo_popup.py`, `tests/ui/test_about_dialog.py` |
| **Scripts de build y utilidad (`scripts/`)** | `snake_case.py` / `snake_case.bat` | `scripts/build_assets.py`, `scripts/build.bat`, `scripts/run_dev.bat`, `scripts/run_exe.bat` |
| **Localizaciones (`locales/`)** | `<iso639-1>.json` | `locales/es.json`, `locales/en.json`, `locales/fr.json`, `locales/pt.json`, `locales/ru.json`, `locales/zh.json` |
| **Documentos maestros en `docs/`** | `UPPER_SNAKE_CASE.md` | `docs/CODE_STYLE.md`, `docs/DEVELOPMENT.md`, `docs/PROJECT_STATE_SCAN.md`, `docs/ROADMAP.md` |
| **ADRs (`docs/adr/`)** | `ADR-NNN-kebab-case.md` | `docs/adr/ADR-024-popup-vectorial-onyx-combo-popup.md`, `docs/adr/README.md` |
| **Arquitectura viva (`docs/architecture/`)** | `snake_case.md` | `docs/architecture/c4_model.md`, `docs/architecture/ui_theming_and_i18n.md` |
| **Requisitos (`docs/requirements/`)** | `{RF\|RNF\|SYS}-NNN-kebab-case.md` | `docs/requirements/functional/RF-080-sqlite-audit-trail.md` |
| **Textos legales localizados (`docs/legal/`)** | `{LICENSE\|TERMS_AND_PRIVACY}_<lang>.{txt\|md}` | `docs/legal/LICENSE_es.txt`, `docs/legal/TERMS_AND_PRIVACY_en.md` |

### 2.2 Símbolos dentro de Python

- **Clases y excepciones:** `PascalCase` (`LazyPanelFactory`, `OnyxComboPopup`, `HistoryRepository`).
- **Constantes de módulo y tokens:** `UPPER_SNAKE_CASE` (`APP_VERSION`, `TOOL_COLORS`, `CARD_RADIUS_PX`).
- **Funciones, métodos, variables, señales Qt y claves de registro:** `snake_case` (`resolve_panel_id`, `language_changed`, `auto_scrub_metadata`).
- **Miembros privados/internos:** prefijo `_` (`_apply_style`, `_theme_dirty`, `_close_and_release_document`).
- **Clases y funciones de prueba (`tests/`):** `test_<comportamiento>` y `Test<Componente>`.

```python
# ✅ Hacer
from ui.widgets.onyx_combo_popup import OnyxComboPopup

MAX_RECENT_TOOLS = 5

class MetadataInspector:
    def extract_summary(self, pdf_path: str) -> dict[str, object]:
        return self._read_info_dict(pdf_path)

# ❌ Evitar
# Archivo: ui/widgets/OnyxComboPopup.py  (PascalCase en nombre de archivo)
maxRecentTools = 5  # camelCase en constante/variable Python
class metadata_inspector:  # snake_case en clase
    def ExtractSummary(self, pdfPath): ...
```

---

## 3. Estilo Python 3.11+ y PySide6 (Qt 6)

### 3.1 Imports (PEP 8) y compatibilidad de anotaciones
Usar `from __future__ import annotations` en módulos nuevos y agrupar imports en **tres bloques separados por una línea en blanco**:
1. Biblioteca estándar (`os`, `pathlib`, `sqlite3`, `typing`, ...).
2. Terceros (`PySide6.*`, `fitz`, `pikepdf`, `qtawesome`, ...).
3. Módulos internos (`core.*`, `utils.*`, `ui.*`).

```python
# ✅ Hacer
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QWidget
import qtawesome as qta

from core.config import get_asset_path
from core.i18n import tr
from utils.theme import get_resolved_theme

# ❌ Evitar
from PySide6.QtWidgets import *
import os, sys, json
from ui.theme import COLORS  # preferir la ruta canónica utils.theme
```

### 3.2 Tipado estático y docstrings
- Anotar todos los parámetros y valores de retorno en funciones públicas de `core/` y `utils/` y en métodos de contrato de `ui/`.
- Incluir un docstring conciso en cada módulo, clase y método público explicando **propósito y garantías** (no repetir banners de versiones históricas como `v1.0.2 Verdant` en código nuevo).

```python
# ✅ Hacer
def build_non_overwriting_path(target_path: str) -> str:
    """Devuelve una ruta libre añadiendo sufijos incrementales `(1)`, `(2)` si el archivo existe."""
    ...

# ❌ Evitar
def build_path(p):
    # SupraPDF v1.0.0 Verdant helper
    ...
```

### 3.3 Concurrencia en `QThread` / `PDFWorker`
- Toda lectura pesada, conversión, compresión, OCR o renderizado `> 50 ms` debe correr en `PDFWorker` o un `QThread` dedicado.
- Comunicar progreso y resultados únicamente vía `Signal`; nunca mutar widgets desde un hilo secundario.
- En el cierre de ventana o cambio de archivo, detener timers/hilos activos (`cancel()` / `requestInterruption()` + `wait()`).

```python
# ✅ Hacer
worker = PDFWorker(compress_pdf, input_path, output_path, level=preset)
worker.progress.connect(self._on_progress)
worker.finished.connect(self._on_finished)
worker.start()

# ❌ Evitar
def _on_compress_clicked(self):
    # Bloquea el event loop de Qt y congela la ventana
    compress_pdf(self.input_path, self.output_path)
    self.status_label.setText("Listo")
```

### 3.4 Manejo seguro de rutas, handles PDF y escritura atómica
- Resolver recursos del proyecto con `get_root_dir()` / `get_asset_path()` (`core/config.py`) para soportar tanto desarrollo como PyInstaller (`sys._MEIPASS` / `onedir`).
- En Windows, **cerrar y liberar handles de PDF** (`doc.close()`, context managers `with`, `_close_and_release_document()`) antes de sobrescribir, rotar o mover un archivo para evitar `PermissionError`.
- Aplicar protección anti-sobrescritura `(1)`, `(2)` en salidas de usuario (`utils/helpers.py`) y escritura atómica mediante archivo temporal hermano + `os.replace()`.

```python
# ✅ Hacer
tmp_path = f"{output_path}.tmp"
try:
    with pikepdf.open(input_path) as pdf:
        pdf.save(tmp_path)
    os.replace(tmp_path, output_path)
finally:
    if os.path.exists(tmp_path):
        os.remove(tmp_path)

# ❌ Evitar
pdf = pikepdf.open(input_path)
pdf.save(input_path)  # Falla en Windows si el handle sigue abierto o corrompe ante corte
```

---

## 4. Persistencia SQLite Unificada (`history.db`)

Conforme a [`ADR-015`](adr/ADR-015-persistencia-memoria-conversacional.md), toda la persistencia relacional de SupraPDF Studio reside en **una única base de datos**:
`%APPDATA%\SupraPDF_Studio\history.db`.

- **Tabla de auditoría operativa (`core/history_repository.py`):** `operations` (con índice `idx_operations_timestamp`).
- **Tablas de memoria conversacional (`core/history/chat_repository.py`):** `chat_conversations`, `chat_messages` y tabla virtual FTS5 `chat_messages_fts` con triggers sincronizados.
- **Reglas obligatorias:**
  1. **Cero `conversations.db` ni `chat_history.db` separados.**
  2. Habilitar `PRAGMA foreign_keys = ON;`, `PRAGMA busy_timeout = ...;` y `PRAGMA journal_mode = WAL;` en disco.
  3. Usar siempre context manager con transacción (`with conn:`) y cerrar la conexión al salir en archivos físicos.
  4. Al limpiar el historial de operaciones (`DELETE FROM operations`), **nunca borrar** las tablas de chat (`chat_conversations`, `chat_messages`).
  5. Jamás almacenar contraseñas de cifrado ni contenido sensible de documentos en `operations`.

```python
# ✅ Hacer
with self._connection() as conn:
    conn.execute("DELETE FROM operations")

# ❌ Evitar
# Crear una segunda base de datos paralela o dejar handles abiertos sin cierre
conn = sqlite3.connect(os.path.join(appdata, "SupraPDF_Studio", "conversations.db"))
conn.execute("DELETE FROM chat_messages")  # al pulsar "Limpiar Historial"
```

---

## 5. Internacionalización Estricta (i18n en 6 Idiomas)

SupraPDF Studio mantiene paridad simétrica del **100%** en `es`, `en`, `fr`, `pt`, `ru` y `zh` ([`ADR-006`](adr/ADR-006-reactive-i18n-framework.md), [`ADR-033`](adr/ADR-033-arquitectura-i18n-hexagonal-reactividad-en-caliente.md)).

- **Prohibido** dejar cadenas visibles al usuario hardcoded en widgets, diálogos, tooltips, placeholders o mensajes de error.
- Toda clave nueva añadida en `locales/es.json` (base canónica) debe añadirse en el mismo cambio a `en.json`, `fr.json`, `pt.json`, `ru.json` y `zh.json`.
- Todo panel o diálogo debe conectar `i18n.language_changed.connect(self.retranslate_ui)` y actualizar **todas** sus etiquetas, botones, cabeceras de tabla y tooltips en caliente sin reiniciar.

```python
# ✅ Hacer
self.btn_clear.setToolTip(tr("merge.clear_list_tooltip", "Limpiar lista de archivos"))
i18n.language_changed.connect(self.retranslate_ui)

# ❌ Evitar
self.btn_clear.setToolTip("Limpiar lista")  # Hardcoded sin tr() ni retranslate_ui()
```

---

## 6. Sistema de Temas Onyx (Claro / Oscuro) e Iconografía

- **Fuente única de tokens:** [`utils/theme.py`](../utils/theme.py) (paleta grafito neutro Onyx `#121215` / `#18181B` / `#27272A` en oscuro; `#F8FAFC` / `#FFFFFF` / `#D1D5DB` en claro; acento Verdant Green `#22C55E`). Evitar tonos azulados (`#1E293B`, `#0F172A`) en superficies Onyx oscuras.
- **Iconografía vectorial exclusiva:** usar `qtawesome` (`fa5s.*`, `fa5b.*`) o los PNG vectoriales generados en `assets/icons/`. **Prohibido usar emojis de texto** (`📄`, `✂️`, `⚙️`, `🚀`) en la UI.
- **QSS acotado:** limitar hojas de estilo de contenedores a su `objectName` (`QWidget#main_body_widget { ... }`) para no pisar estilos hijos ni `QMessageBox`.
- **Rendimiento de cambio de tema:** heredar de `BasePanel` y aprovechar el despacho diferido (`_theme_dirty`) para paneles inactivos; nunca re-invocar `app.setStyle("Fusion")` en cada cambio de tema.
- **Selectores `QComboBox`:** no aplicar `setMask` ni estilos que rompan [`OnyxComboPopup`](../ui/widgets/onyx_combo_popup.py) o [`ComboBoxWheelGuard`](../utils/wheel_guard.py) ([`ADR-024`](adr/ADR-024-popup-vectorial-onyx-combo-popup.md)).

```python
# ✅ Hacer
self.setObjectName("split_mode_card")
self.setStyleSheet("QFrame#split_mode_card { background: #18181B; border: 1px solid #27272A; }")
self.btn_clear.setIcon(qta.icon("fa5s.broom", color="#94A3B8"))

# ❌ Evitar
self.setStyleSheet("QFrame { background: #1E293B; }")  # Afecta a todos los QFrame hijos y usa azulado
self.btn_clear.setText("🧹 Limpiar")  # Emoji prohibido en controles UI
```

---

## 7. Pruebas Automatizadas (`pytest` + Qt Offscreen)

- Ejecutar siempre con backend headless:
  ```powershell
  $env:QT_QPA_PLATFORM="offscreen"
  venv\Scripts\python.exe -m pytest -q
  ```
- [`tests/conftest.py`](../tests/conftest.py) provee garantías automáticas (`autouse=True`) que todo test debe respetar:
  1. `QT_QPA_PLATFORM=offscreen` fijado antes de importar `PySide6`.
  2. Aislamiento de sesión de `settings_manager` (nunca lee/escribe `config/user_settings.json`).
  3. Aislamiento de sesión de `history_repo` (nunca contamina `%APPDATA%\SupraPDF_Studio\history.db`).
  4. Bloqueo rápido de diálogos modales nativos (`QMessageBox`, `QFileDialog`, `QPrintDialog`, `QInputDialog`) si no están mockeados.
  5. Limpieza determinista de widgets top-level, `QTimer`, `QThread` y handles abiertos tras cada test.

```python
# ✅ Hacer
def test_panel_handles_error(qapp, monkeypatch, tmp_path):
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **kw: QMessageBox.StandardButton.Ok)
    pdf_out = tmp_path / "salida.pdf"
    ...

# ❌ Evitar
def test_panel_writes_real_appdata(qapp):
    # Nunca escribir en %APPDATA% ni abrir QFileDialog sin monkeypatch
    panel = MergePanel()
    panel._select_files()
```

---

## 8. Control de Versiones, Ramas y Conventional Commits

### 8.1 Ramas
- `master`: línea estable de producción (releases etiquetados `vX.Y.Z`).
- Ramas de trabajo: `feat/<slug>`, `fix/<slug>`, `refactor/<slug>`, `docs/<slug>`, `chore/<slug>`.

### 8.2 Conventional Commits
Formato obligatorio: `<tipo>(<alcance>): <resumen imperativo en minúsculas>`

| Tipo | Cuándo usarlo | Ejemplo |
| :--- | :--- | :--- |
| `feat` | Nueva capacidad visible o módulo | `feat(viewer): add native printing via QtPrintSupport` |
| `fix` | Corrección de bug o regresión | `fix(history): persist clear-history deletion in sqlite` |
| `docs` | Documentación, ADRs, diagramas, estilo | `docs(architecture): sync c4, data flow and nlu to v1.1.2` |
| `refactor` | Reestructuración sin cambio de comportamiento | `refactor(theme): cache generated qss tokens` |
| `chore` | Empaquetado, CI, higiene de repo, dependencias | `chore(repo): consolidate localized legal files into docs/legal` |
| `test` | Nuevas pruebas o hardening de fixtures | `test(about): verify legal doc resolution in 6 locales` |
| `release` | Bump formal de versión y cierre de release | `release(v1.1.2): close wave B4-B4.5 polish and bump to v1.1.2 Onyx` |

### 8.3 Archivos locales protegidos (nunca stagear)
- `config/user_settings.json` (preferencias locales de desarrollo).
- `%APPDATA%\SupraPDF_Studio\history.db` (historial y chats reales del desarrollador).
- Binarios generados en `dist/`, `build/` e `installer/Output/`.

```powershell
# ✅ Hacer
git status --short
git add docs/ ui/about_dialog.py tests/ui/test_about_dialog.py

# ❌ Evitar
git add .   # Riesgo de incluir config/user_settings.json o temporales locales
```

---

## 9. Excepciones Heredadas Conocidas y Deuda Técnica Registrada

Las siguientes excepciones se mantienen intencionalmente en `v1.1.2 Onyx` para preservar compatibilidad hacia atrás; **no deben replicarse en código nuevo**:

1. **Nombre del archivo `.spec` en raíz:** `SupraPDF_Studio.spec` conserva `PascalCase` con guion bajo por coincidencia con el binario `SupraPDF_Studio.exe` y el workflow `.github/workflows/build.yml`.
2. **Módulos puente (*shims*) de reexportación:** conservar hasta una ventana mayor (`v1.2.0+`), usando siempre la ruta canónica en código nuevo:
   - `ui/dialogs/about_dialog.py` → ruta canónica: `ui/about_dialog.py`
   - `ui/panels/chat_panel.py` → ruta canónica: `ui/panels/ai_chat_panel.py`
   - `ui/panels/visual_editor_panel.py` → ruta canónica: `ui/panels/editor_panel.py`
   - `ui/theme.py` → ruta canónica: `utils/theme.py`
   - `core/database/chat_repository.py` → ruta canónica: `core/history/chat_repository.py`
   - `core/content_manipulator.py` → ruta canónica: `core/pdf/content_manipulator.py`
3. **`core/translator.py`:** módulo heredado aún importado por `core/nlu_engine.py` pese a la purga del lector bilingüe ([`ADR-029`](adr/ADR-029-deprecacion-purga-traduccion-bilingue.md)); pendiente de evaluación/desacople controlado en `v1.2.0`.
4. **Prefijo `v1.0.x` / `v1.1.0` en docstrings internos históricos:** se normalizan progresivamente al tocar cada módulo; no requieren cambios masivos fuera de alcance.
