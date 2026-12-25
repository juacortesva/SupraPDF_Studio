# Manual de Desarrollo, Compilación y Distribución
## SupraPDF Studio — Guía Técnica para Desarrolladores
### v1.0.0 "Verdant" • Windows 10/11 (64-bit)

---

## 1. Requisitos Previos del Sistema

Para compilar, depurar y generar los instaladores oficiales de **SupraPDF Studio**, el entorno de desarrollo debe contar con:

1. **Sistema Operativo:** Microsoft Windows 10 (versión 1903 o superior) o Windows 11 (arquitectura de 64 bits x86_64).
2. **Python:** Python 3.11.x o 3.12.x de 64 bits (añadido al `PATH` del sistema).
3. **Git:** Git para Windows (versión 2.40+).
4. **Inno Setup:** Inno Setup 6.2+ instalado en su ruta estándar:  
   `C:\Program Files (x86)\Inno Setup 6\iscc.exe` (requerido para la generación del instalador final).

---

## 2. Configuración del Entorno de Desarrollo (Setup)

### Paso 1: Clonación del Repositorio
Abre PowerShell o Windows Terminal y clona el código fuente:

```powershell
git clone https://github.com/juacortesva/suprapdf-studio-releases.git
cd SupraPDF_Studio
```

### Paso 2: Creación y Activación del Entorno Virtual
Es indispensable utilizar un entorno virtual aislado para evitar colisiones con librerías del sistema:

```powershell
# Crear el entorno virtual en la carpeta venv
python -m venv venv

# Habilitar ejecución de scripts si PowerShell lo restringe (una sola vez)
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Activar el entorno virtual
.\venv\Scripts\Activate.ps1
```

### Paso 3: Instalación de Dependencias
Instala los paquetes requeridos especificados en `requirements.txt`:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

#### Lista de Dependencias Clave:
- **`PySide6` (>= 6.7.0):** Framework gráfico oficial Qt6 para Python (ventanas sin marco, QSS, `QThread`).
- **`PyMuPDF` (`fitz` >= 1.24.0):** Motor C++ ultra-rápido de lectura, renderizado y marcado vectorial.
- **`pikepdf` (>= 8.15.0):** Manipulación de bajo nivel de árboles de objetos PDF y compresión basada en QPDF en C++.
- **`pypdf` (>= 4.2.0):** Procesamiento estructural y preservación de marcadores jerárquicos.
- **`python-docx`, `openpyxl`, `python-pptx`:** Motores de síntesis y extracción para Microsoft Office (Word, Excel, PowerPoint).
- **`reportlab` (>= 4.2.0):** Generador de canvas y ensamblado dinámico de imposiciones de página (2-up).
- **`Pillow` (>= 10.3.0):** Procesamiento de imágenes rasterizadas y conversión multi-resolución a `.ico`.
- **`qtawesome` (>= 1.3.1):** Generador de iconos vectoriales nítidos (FontAwesome 5 Solid y Brands).
- **`comtypes` (>= 1.4.0):** Integración nativa con la API COM de Windows Shell para JumpLists.

---

## 3. Estructura del Proyecto

```
SupraPDF_Studio/
├── assets/                  # Iconos (.ico, .png) e imágenes oficiales de la aplicación
│   ├── icon.png             # Logotipo corporativo de alta resolución
│   ├── icon.ico             # Icono de aplicación multi-resolución (16x16 a 256x256)
│   ├── installer_setup.ico  # Icono oficial del instalador y desinstalador
│   └── icons/               # Iconos individuales de tareas para la JumpList
├── config/                  # Archivo de configuración en ejecución (user_settings.json)
├── core/                    # Lógica de negocio y motores de ingeniería documental
│   ├── config.py            # Metadatos globales (versión, autor, rutas)
│   ├── converter.py         # Motor de conversión Office / PDF / Imágenes
│   ├── editor.py            # Motor de renderizado y anotaciones del Editor Visual
│   ├── history_repository.py# Repositorio SQLite WAL thread-safe (%APPDATA%)
│   ├── i18n.py              # Gestor reactivo de internacionalización (6 idiomas)
│   ├── jumplist.py          # Integración COM nativa con Windows Shell JumpList
│   ├── nlu_agent.py         # Orquestador del asistente conversacional
│   ├── nlu_engine.py        # Motor determinista de reglas léxicas y regex
│   ├── pipeline_manager.py  # Gestor de continuidad y transferencia entre herramientas
│   └── settings_manager.py  # Singleton de preferencias de usuario persistidas en JSON
├── docs/                    # Documentación técnica corporativa
│   ├── adr/                 # Architecture Decision Records (ADR-001 a ADR-023)
│   ├── architecture/        # Modelos C4, pipeline NLU y flujos de datos
│   ├── requirements/        # Especificación SRS bajo norma ISO/IEC/IEEE 29148
│   └── DEVELOPMENT.md       # Esta guía técnica de desarrollo
├── installer/               # Scripts y recursos de empaquetado Inno Setup
│   └── setup.iss            # Script principal del instalador multi-idioma
├── locales/                 # Diccionarios de traducción JSON (es, en, fr, pt, zh, ru)
├── ui/                      # Capa de presentación gráfica PySide6
│   ├── main_window.py       # Ventana principal Frameless Fluent Antigravity
│   ├── sidebar.py           # Barra lateral de navegación con iconos vectoriales
│   ├── about_dialog.py      # Diálogo corporativo Acerca de con visor legal
│   ├── feedback_dialog.py   # Diálogo de feedback 100% offline
│   ├── drop_zone.py         # Widget interactivo de arrastrar y soltar archivos
│   ├── output_name_widget.py# Selector de nombre dinámico y carpetas
│   ├── progress_panel.py    # Barra de progreso y estado de operaciones
│   └── panels/              # Los 11 paneles correspondientes a cada herramienta
│       ├── home_panel.py    # Panel de Inicio (Dashboard, índice 0)
│       ├── merge_panel.py   # Unir PDFs (índice 1)
│       ├── split_panel.py   # Dividir PDF (índice 2)
│       ├── compress_panel.py# Comprimir PDF (índice 3)
│       ├── security_panel.py# Seguridad AES-256 (índice 4)
│       ├── organize_panel.py# Organizar Páginas (índice 5)
│       ├── convert_panel.py # Conversiones bidireccionales (índice 6)
│       ├── editor_panel.py  # Editor Visual interactivo (índice 7)
│       ├── history_panel.py # Historial y auditoría local (índice 8)
│       ├── ai_chat_panel.py # Asistente IA Offline (índice 9)
│       └── settings_panel.py# Configuración y preferencias (índice 10)
├── utils/                   # Utilidades transversales (`theme.py`, `tool_catalog.py`, formateadores)
├── CONTRIBUTING.md          # Guía de contribución y código de conducta
├── LICENSE                  # Licencia GNU AGPL-3.0-only (Copyright (c) 2026 Juan David Cortés Vaca)
├── THIRD_PARTY_NOTICES.md   # Inventario de licencias de terceros distribuidos
├── main.py                  # Punto de entrada principal de la aplicación
├── SupraPDF_Studio.spec     # Especificación de PyInstaller optimizada
└── TERMS_AND_PRIVACY.md     # Términos y política de privacidad 100% offline
```

---

## 4. Ejecución en Modo Desarrollo

### Lanzamiento Directo
Para ejecutar la aplicación en caliente con la consola interactiva:

```powershell
python main.py
```
O ejecutando el archivo por lotes provisto en la raíz:
```cmd
Ejecutar.bat
```

### Prueba de Argumentos JumpList / CLI
Puedes probar la navegación directa a cualquier herramienta desde la terminal:

```powershell
# Abrir directamente en el módulo de Compresión
python main.py --panel=compress

# Abrir directamente en el Asistente IA
python main.py --panel=ai_assistant

# Abrir directamente en Conversiones
python main.py --panel=convert
```

---

## 5. Pruebas y Validación Automatizada

Para verificar la integridad del sistema sin abrir ventanas gráficas (modo headless / offscreen):

```powershell
# Ejecución en modo headless usando el backend offscreen de Qt
$env:QT_QPA_PLATFORM="offscreen"
$env:PYTHONIOENCODING="utf-8"

python -c "
from ui.main_window import MainWindow
from PySide6.QtWidgets import QApplication
import sys

app = QApplication(sys.argv)
win = MainWindow()
print('✓ Ventana principal cargada correctamente:', win.windowTitle())
print('✓ Total de paneles registrados:', len(win.panels))
assert win.stack.currentIndex() == 0, 'El panel inicial debe ser HomePanel (0)'
print('✓ Validación de inicialización exitosa!')
"
```

---

## 6. Proceso de Compilación y Empaquetado

La distribución oficial se genera mediante un pipeline de dos fases:

```mermaid
flowchart LR
    Source["Código Fuente Python\n+ Dependencias C++"] -->|PyInstaller onedir| DistDir["Directorio Compilado\ndist/SupraPDF_Studio/"]
    DistDir -->|Inno Setup Compiler iscc| InstallerExe["Instalador Oficial\nSupraPDF_Studio_Setup_v1.0.0.exe"]
```

### Fase 1: Compilación con PyInstaller (`onedir`)
Ejecuta el script de empaquetado optimizado:

```powershell
# Ejecutar compilación con PyInstaller
python -m PyInstaller SupraPDF_Studio.spec --noconfirm --clean
```
O simplemente haciendo doble clic en:
```cmd
Compilar.bat
```

El binario resultante se alojará en `dist\SupraPDF_Studio\SupraPDF_Studio.exe`. Puedes probar su ejecución directa mediante:
```cmd
Lanzar_Ejecutable.bat
```

### Fase 2: Generación del Instalador Oficial con Inno Setup
Una vez generado el directorio `dist\SupraPDF_Studio\`:

```powershell
# Compilar el script ISCC desde la línea de comandos
& "C:\Program Files (x86)\Inno Setup 6\iscc.exe" installer\setup.iss
```

#### Características del Instalador Generado:
- **Ruta de Salida:** `installer\Output\SupraPDF_Studio_Setup_v1.0.0.exe`.
- **Compresión Ultra:** Algoritmo `lzma2/ultra64` con compresión sólida activada.
- **Permisos Flexibles (`PrivilegesRequired=lowest`):** Permite a usuarios de oficinas corporativas instalar la suite en su perfil local (`%LOCALAPPDATA%\Programs`) sin exigir elevación administrativa obligatoria.
- **Soporte Multi-Idioma en el Asistente:** Cuadro de diálogo inicial para seleccionar entre los 6 idiomas soportados.
- **Suite Legal:** Muestra `TERMS_AND_PRIVACY.md` para requerir aceptación explícita de términos previa a la copia de binarios.
- **Accesos Directos:** Crea accesos en el Menú Inicio con iconos dedicados tanto para la aplicación como para el desinstalador limpio.

---

## 7. Solución de Problemas Comunes

1. **`ModuleNotFoundError: No module named 'PySide6'`**:
   - Asegúrate de haber activado el entorno virtual (`.\venv\Scripts\Activate.ps1`) antes de ejecutar cualquier comando.
2. **Error al invocar `iscc`**:
   - Verifica que Inno Setup 6 esté instalado en la ruta `C:\Program Files (x86)\Inno Setup 6\iscc.exe`. Si está en otra ubicación, añade dicha ruta a las variables de entorno del sistema (`PATH`).
3. **Caché de iconos de Windows no se actualiza**:
   - En Windows, el explorador a veces almacena en caché versiones antiguas de los iconos. Puedes reiniciar el proceso del Explorador de Windows desde el Administrador de Tareas o ejecutar:
     ```powershell
     taskkill /f /im explorer.exe; Start-Process explorer.exe
     ```
