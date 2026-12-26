# Manual de Desarrollo, Compilación y Distribución
## SupraPDF Studio — Guía Técnica para Desarrolladores
### `v1.1.2 "Onyx"` • Windows 10/11 (64-bit) • `GNU AGPL-3.0-only`

---

## 1. Requisitos Previos del Sistema

Para compilar, depurar y generar los instaladores oficiales de **SupraPDF Studio `v1.1.2 Onyx`**, el entorno de desarrollo debe contar con:

1. **Sistema Operativo:** Microsoft Windows 10 (versión 1903 o superior) o Windows 11 (arquitectura de 64 bits `x86_64`).
2. **Python:** Python `3.11.x` de 64 bits (añadido al `PATH`).
3. **Git:** Git para Windows (versión 2.40+).
4. **Inno Setup:** Inno Setup 6.2+ instalado en `C:\Program Files (x86)\Inno Setup 6\iscc.exe` (requerido para compilar el instalador `.exe`).

Antes de escribir código, revisa el estándar formal de ingeniería en [`docs/CODE_STYLE.md`](CODE_STYLE.md).

---

## 2. Configuración del Entorno de Desarrollo (Setup)

### Paso 1: Clonación del Repositorio
```powershell
git clone https://github.com/juacortesva/SupraPDF_Studio.git
cd SupraPDF_Studio
```

### Paso 2: Creación y Activación del Entorno Virtual
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### Paso 3: Instalación de Dependencias
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pytest pyinstaller
```

#### Dependencias Reales (`requirements.txt`):
- **`PySide6` (`>= 6.6.0`):** Framework gráfico Qt 6 (`QtWidgets`, `QtPdf`, `QtPdfWidgets`, `QtPrintSupport`).
- **`PyMuPDF` (`fitz >= 1.23.0`, AGPL-3.0):** Motor C++ de renderizado, anotación vectorial, extracción de imágenes, comparación y manipulación de contenido.
- **`pikepdf` (`>= 8.0.0`, MPL-2.0):** Motor C++ basado en QPDF + OpenSSL para cifrado AES-256, reparación XRef y optimización estructural.
- **`pdf2docx`, `python-docx`, `openpyxl`, `python-pptx`, `markdown`, `comtypes`:** Conversiones bidireccionales Office / Markdown y soporte COM Windows (JumpList y automatización Office local).
- **`Pillow`, `img2pdf`:** Conversión y procesamiento de imágenes sin pérdida.
- **`qtawesome` (`>= 1.3.0`):** Iconografía vectorial nítida (`fa5s.*`, `fa5b.*`).
- **`winsdk` (`sys_platform == "win32"`):** API nativa `Windows.Media.Ocr` para el módulo experimental `[BETA]` de OCR.

---

## 3. Estructura del Proyecto (`v1.1.2 Onyx`)

```text
SupraPDF_Studio/
├── assets/                     # Iconos (.ico, .png) y chevrons vectoriales (dark/light)
├── config/                     # Configuración en ejecución (`user_settings.json` — NO commitear)
├── core/                       # Motores de dominio 100% offline (merger, splitter, compressor,
│   │                           # security, pdf_repair, organizer, converter, editor, image_extractor,
│   │                           # history_repository, i18n, settings_manager, nlu_engine/agent,
│   │                           # comparison/, converters/, history/, metadata/, nlp/, ocr/, pdf/, rag/, tools/)
├── docs/                       # Documentación viva
│   ├── CODE_STYLE.md           # Estándar de nombres, Python/PySide6, SQLite, i18n, temas y Git
│   ├── DEVELOPMENT.md          # Este manual técnico
│   ├── ENTERPRISE_SPEC.md      # Especificación de arquitectura empresarial (v1.1.2)
│   ├── PROJECT_STATE_SCAN.md   # Estado canónico del proyecto
│   ├── ROADMAP.md              # Mapa de ruta e hitos
│   ├── adr/                    # Índice (`README.md`) y ADRs `ADR-001` a `ADR-033`
│   ├── architecture/           # C4, data flow, NLU/RAG, packaging & release, UI theming & i18n
│   ├── legal/                  # Fuente única de `LICENSE_*.txt` y `TERMS_AND_PRIVACY*.md` (6 idiomas)
│   ├── requirements/           # Especificación SRS (`SRS_INDEX.md`)
│   └── archive/                # Histórico de planificación v1.1.0 y notas v1.0.x
├── installer/                  # `setup.iss` (apunta a `../docs/legal/LICENSE_*.txt`) y `ChineseSimplified.isl`
├── locales/                    # Diccionarios simétricos JSON (`es`, `en`, `fr`, `pt`, `ru`, `zh`)
├── scripts/                    # Utilidades de build y lanzamiento (`build.bat`, `run_dev.bat`, `run_exe.bat`, `build_assets.py`)
├── tests/                      # Suite `pytest` (`conftest.py`, `core/`, `ui/`)
├── ui/                         # Capa PySide6 (`main_window.py`, `lazy_panel_factory.py`, `sidebar.py`,
│   │                           # `about_dialog.py`, `dialogs/`, `widgets/onyx_combo_popup.py`, `panels/`)
├── utils/                      # `theme.py`, `wheel_guard.py`, `tool_catalog.py`, `helpers.py`, `tooltip.py`
├── LICENSE                     # Licencia oficial GNU AGPL-3.0-only (raíz GitHub/SPDX)
├── PRIVACY.md                  # Declaración de privacidad y transparencia del instalador
├── SECURITY.md                 # Política de seguridad y divulgación responsable
├── THIRD_PARTY_NOTICES.md      # Inventario de licencias de terceros
├── CONTRIBUTING.md             # Guía de contribución
├── CHANGELOG.md                # Registro de cambios (Keep a Changelog)
├── SupraPDF_Studio.spec        # Especificación PyInstaller (`onedir`)
├── version_info.txt            # Metadatos PE (`1.1.2.0`)
└── main.py                     # Punto de entrada principal
```

---

## 4. Ejecución en Modo Desarrollo

### Lanzamiento Directo
```powershell
python main.py
```
O mediante el script de conveniencia en `scripts/`:
```cmd
scripts\run_dev.bat
```

### Prueba de Argumentos JumpList / CLI
```powershell
python main.py --panel=compress
python main.py --panel=ai_assistant
python main.py --panel=convert
python main.py --panel=viewer
```

---

## 5. Pruebas y Validación Automatizada (`pytest` Offscreen)

La suite completa corre en modo headless con aislamiento automático de `config/user_settings.json` y `%APPDATA%\SupraPDF_Studio\history.db` gracias a [`tests/conftest.py`](../tests/conftest.py):

```powershell
$env:QT_QPA_PLATFORM="offscreen"
venv\Scripts\python.exe -m pytest -q
```

Estado verificado en `v1.1.2 Onyx`: **`335 passed, 0 failed`** (`334` en tag `v1.1.2` + nueva validación de documentos legales en los 6 idiomas).

---

## 6. Proceso de Compilación y Empaquetado

Ver detalle arquitectónico completo en [`docs/architecture/packaging_and_release.md`](architecture/packaging_and_release.md).

```mermaid
flowchart LR
    Source["Código Fuente Python\n+ Motores C++ / Qt6"] -->|"PyInstaller onedir\n(SupraPDF_Studio.spec)"| DistDir["dist/SupraPDF_Studio/\nSupraPDF_Studio.exe"]
    DistDir -->|"Inno Setup 6\n(iscc installer/setup.iss)"| InstallerExe["installer/Output/\nSupraPDF_Studio_Setup_v1.1.2_Onyx.exe"]
```

### Fase 1: Compilación con PyInstaller (`onedir`)
```powershell
python -m PyInstaller SupraPDF_Studio.spec --noconfirm --clean
```
O ejecutando:
```cmd
scripts\build.bat
```
El binario queda en `dist\SupraPDF_Studio\SupraPDF_Studio.exe` y puede probarse con:
```cmd
scripts\run_exe.bat
```

### Fase 2: Generación del Instalador Oficial con Inno Setup
```powershell
& "C:\Program Files (x86)\Inno Setup 6\iscc.exe" installer\setup.iss
```
- **Salida:** `installer\Output\SupraPDF_Studio_Setup_v1.1.2_Onyx.exe`.
- **Compresión:** `lzma2/ultra64` sólida.
- **Permisos:** `PrivilegesRequired=lowest` (instalación sin privilegios de administrador).
- **Suite Legal Multi-Idioma:** consume directamente `..\docs\legal\LICENSE_{es,en,fr,pt,zh,ru}.txt` (fuente única compartida con `AboutDialog`).
- **Transparencia:** `SupraPDF_Studio.exe` es 100% offline; únicamente `installer/setup.iss` envía el evento anónimo no bloqueante `installer_completed` ([`ADR-023`](adr/ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md)).

---

## 7. Solución de Problemas Comunes

1. **`ModuleNotFoundError: No module named 'PySide6'`:** Activa el entorno virtual (`.\venv\Scripts\Activate.ps1`) antes de invocar `python` o `pytest`.
2. **Error al invocar `iscc`:** Verifica la instalación de Inno Setup 6 en `C:\Program Files (x86)\Inno Setup 6\iscc.exe`.
3. **Caché de iconos en Windows Explorer:** Si los iconos `.ico` del instalador o JumpList no refrescan tras compilar, reinicia `explorer.exe`.
