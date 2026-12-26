# SupraPDF Studio — Especificación de Arquitectura Empresarial (`v1.1.2 "Onyx"`)
### Arquitectura de Software, Design System Onyx y Documentación Técnica de Referencia

**Versión del Documento:** `1.1.2`  
**Lanzamiento Oficial:** `v1.1.2 "Onyx"` (`master` `9f73775`, tag `v1.1.2`)  
**Autor y Arquitecto Principal:** Juan David Cortés Vaca (`juacortesva`)  
**Licencia:** `GNU AGPL-3.0-only` (Copyright (c) 2026 Juan David Cortés Vaca — ver [`LICENSE`](../LICENSE) y [`ADR-023`](adr/ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md))  
**Estado:** Producción (Release publicado y WinGet enviado)  

---

## 1. Visión General del Proyecto

**SupraPDF Studio `v1.1.2 Onyx`** es una suite de escritorio nativa y de código abierto para Microsoft Windows 10 y Windows 11 (64 bits), **100% offline en tiempo de ejecución**, diseñada para la manipulación, visualización, comparación, inspección forense de metadatos, seguridad criptográfica AES-256, reparación XRef, edición vectorial y asistencia NLU/RAG local sobre documentos PDF.

Concebida como alternativa soberana a plataformas SaaS en la nube, **garantiza que ningún documento, metadato o consulta conversacional salga jamás del equipo local (Zero-Exfiltration)**. *(Únicamente el instalador de Windows envía un evento HTTP anónimo y no bloqueante `installer_completed` para conteo de instalaciones; ver [`PRIVACY.md`](../PRIVACY.md) y [`ADR-023`](adr/ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md)).*

---

## 2. Arquitectura del Sistema (Layered & Lazy Modular Architecture)

El sistema separa estrictamente la capa de presentación (`ui/` + `utils/theme.py`), la capa de dominio/motores C++ (`core/`) y la capa de almacenamiento unificado (`%APPDATA%\SupraPDF_Studio\history.db` + `config/user_settings.json`).

### Mapa Documental de Referencia
- **Estándar de ingeniería y estilo:** [`docs/CODE_STYLE.md`](CODE_STYLE.md)
- **Manual de desarrollo y build:** [`docs/DEVELOPMENT.md`](DEVELOPMENT.md)
- **Radiografía y estado operativo:** [`docs/PROJECT_STATE_SCAN.md`](PROJECT_STATE_SCAN.md)
- **Hoja de ruta:** [`docs/ROADMAP.md`](ROADMAP.md)
- **Índice de ADRs (`ADR-001` a `ADR-033`):** [`docs/adr/README.md`](adr/README.md)
- **Suite de arquitectura viva (`docs/architecture/`):**
  - [`c4_model.md`](architecture/c4_model.md) — Niveles C4 (Contexto, Contenedores, Componentes reales `v1.1.2`)
  - [`data_flow.md`](architecture/data_flow.md) — Flujo en memoria, esquema unificado `history.db` y frontera `ADR-023`
  - [`nlu_pipeline.md`](architecture/nlu_pipeline.md) — Pipeline NLU, `ToolRegistry`, `RAGEngine`, `POSTagger` e índices `0–16`
  - [`packaging_and_release.md`](architecture/packaging_and_release.md) — `PyInstaller`, `Inno Setup`, `SHA256SUMS` y WinGet
  - [`ui_theming_and_i18n.md`](architecture/ui_theming_and_i18n.md) — `LazyPanelFactory`, `BasePanel._theme_dirty`, `OnyxComboPopup` e i18n reactivo
- **Textos legales localizados (6 idiomas):** [`docs/legal/`](legal/)

---

## 3. Design System "Onyx" (Oscuro y Claro)

### 3.1 Tokens Semánticos Oficiales ([`utils/theme.py`](../utils/theme.py))

| Token (`ThemeTokens`) | Onyx Dark | Onyx Light | Propósito |
| :--- | :---: | :---: | :--- |
| `bg_app` | `#121215` | `#F8FAFC` | Fondo exterior de ventana y barra superior |
| `bg_card` | `#18181B` | `#FFFFFF` | Superficie principal de paneles, tarjetas y sidebar |
| `bg_input` | `#18181B` | `#FFFFFF` | Campos de entrada, spinboxes y comboboxes |
| `bg_table_alt` | `#1E1E22` | `#F1F5F9` | Filas alternas en tablas (`HistoryPanel`, `MetadataPanel`) |
| `bg_table_header` | `#27272A` | `#E2E8F0` | Cabeceras de tabla y separadores neutros |
| `text_primary` | `#F8FAFC` | `#0F172A` | Títulos y texto principal (WCAG AA) |
| `text_secondary` | `#94A3B8` | `#475569` | Subtítulos y metadatos |
| `border_subtle` | `#27272A` | `#E2E8F0` | Bordes perimetrales y divisores |
| `accent` | `#22C55E` | `#16A34A` | **Verde Verdant Oficial** — acento corporativo |

### 3.2 Mapa de Módulos (15 Consolidados + 1 `[BETA]` + Configuración)

| Índice Stack | ID Canónico | Panel (`ui/panels/`) | Icono QtAwesome | Clasificación |
| :---: | :--- | :--- | :--- | :--- |
| `0` | `home` | `HomePanel` | `fa5s.home` | Consolidado |
| `1` | `ai_assistant` | `AIChatPanel` | `fa5s.robot` | Consolidado |
| `2` | `viewer` | `ViewerPanel` | `fa5s.book-open` | Consolidado |
| `3` | `merge` | `MergePanel` | `fa5s.link` | Consolidado |
| `4` | `split` | `SplitPanel` | `fa5s.cut` | Consolidado |
| `5` | `compress` | `CompressPanel` | `fa5s.compress-arrows-alt` | Consolidado |
| `6` | `security` | `SecurityPanel` | `fa5s.lock` | Consolidado |
| `7` | `repair` | `RepairPanel` | `fa5s.wrench` | Consolidado |
| `8` | `organize` | `OrganizePanel` | `fa5s.th-large` | Consolidado |
| `9` | `convert` | `ConvertPanel` | `fa5s.exchange-alt` | Consolidado |
| `10` | `editor` | `EditorPanel` | `fa5s.edit` | Consolidado |
| `11` | `image_extractor` | `ImageExtractorPanel` | `fa5s.images` | Consolidado |
| `12` | `history` | `HistoryPanel` | `fa5s.history` | Consolidado |
| `13` | `metadata` | `MetadataPanel` | `fa5s.fingerprint` | Consolidado |
| `14` | `compare` | `ComparePanel` | `fa5s.columns` | Consolidado |
| `15` | `ocr` | `OCRPanel` | `fa5s.eye` | Experimental `[BETA]` |
| `16` | `settings` | `SettingsPanel` | `fa5s.sliders-h` | Footer Sidebar |

---

## 4. Concurrencia, Persistencia Unificada y Rendimiento

1. **Arranque Perezoso (`LazyPanelFactory` — [`ADR-020`](adr/ADR-020-optimizacion-arranque-lazy-loading.md)):** Solo `HomePanel` se instancia al arrancar; los paneles restantes se crean bajo demanda al navegar.
2. **Cambio de Tema Optimizado (`BasePanel._theme_dirty`):** Aplicación única de `Fusion`, caché de QSS/iconos y actualización diferida de paneles ocultos (`~1.2 s` con 7 paneles / `~0.4 s` en arranque fresco).
3. **Controles Vectoriales (`OnyxComboPopup` + `ComboBoxWheelGuard` — [`ADR-024`](adr/ADR-024-popup-vectorial-onyx-combo-popup.md)):** Desplegables antialiaseados de `8 px` sin `setMask` ni cambios accidentales con la rueda del ratón.
4. **Hilos de Trabajo (`PDFWorker` / `QThread`):** Todas las operaciones pesadas ejecutan fuera del hilo UI con liberación explícita de handles PDF en Windows, protección global anti-sobrescritura `(1)/(2)` y escritura atómica (`os.replace()`).
5. **Persistencia SQLite Unificada ([`ADR-015`](adr/ADR-015-persistencia-memoria-conversacional.md)):** Una sola base de datos `%APPDATA%\SupraPDF_Studio\history.db` en modo `WAL` aloja la auditoría (`operations`) y las conversaciones del Asistente IA (`chat_conversations`, `chat_messages`, `chat_messages_fts` FTS5); no existe un `conversations.db` separado.

---

## 5. Integración Nativa con Windows 10 / 11

- **Ventana Frameless Fluent (`WM_NCHITTEST`):** Redimensionamiento High-DPI y Aero Snap magnético nativo.
- **Windows JumpList COM (`core/jumplist.py`):** `AppUserModelID = "juacortesva.suprapdfstudio.desktop.v110"` y saltos directos `--panel=<id>`.
- **i18n Reactivo en 6 Idiomas (`core/i18n.py`):** Español, Inglés, Francés, Portugués, Chino Simplificado y Ruso con actualización en caliente (`retranslate_ui()`).
- **Distribución Nativa:** Instalador Inno Setup `PrivilegesRequired=lowest`, ZIP portable verificado con `SHA256SUMS` y paquete oficial WinGet (`winget install JuanCortes.SupraPDFStudio`).
