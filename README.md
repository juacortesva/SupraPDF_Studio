# SupraPDF Studio

<p align="center">
  <img src="assets/icon.png" alt="SupraPDF Studio Logo" width="128" height="128">
</p>

<p align="center">
  <strong>Suite Empresarial de Ingeniería Documental y Manipulación PDF de Alta Fidelidad</strong><br>
  v1.0.0 "Verdant" • 100% Offline • Cero Fuga de Datos (Zero-Exfiltration) • Motor C++ Nativo • Windows JumpList Nativo
</p>

<p align="center">
  <a href="https://github.com/juacortesva/pdf-suite/releases"><img src="https://img.shields.io/badge/Versi%C3%B3n-v1.0.0--Verdant-22C55E?style=for-the-badge&logo=git" alt="Versión"></a>
  <a href="https://github.com/juacortesva/pdf-suite/actions"><img src="https://img.shields.io/github/actions/workflow/status/juacortesva/pdf-suite/build.yml?branch=master&style=for-the-badge&logo=github-actions&label=CI%2FCD" alt="Build Status"></a>
  <img src="https://img.shields.io/badge/Licencia-MIT-06B6D4?style=for-the-badge&logo=open-source-initiative" alt="Licencia MIT">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3B82F6?style=for-the-badge&logo=python" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/Arquitectura-100%25%20Offline-22C55E?style=for-the-badge&logo=shield" alt="100% Offline / Privado">
  <img src="https://img.shields.io/badge/Plataforma-Windows%2010%20%2F%2011%20x64-64748B?style=for-the-badge&logo=windows" alt="Windows Platform">
</p>

---

> ### 👤 Autor y Desarrollador Principal
> **Desarrollado por Juan Cortés**  
> Repositorio oficial: [https://github.com/juacortesva/pdf-suite](https://github.com/juacortesva/pdf-suite)

---

## 1. Visión General y Propuesta de Valor

**SupraPDF Studio** (Nombre clave: *Verdant*) es una plataforma de software de escritorio concebida para firmas legales, entidades bancarias, instituciones gubernamentales, consultoras y analistas que gestionan información de alta confidencialidad y requieren manipular documentos PDF sin exponer datos a internet.

A diferencia de las herramientas en línea que transfieren archivos a servidores remotos o nubes públicas, SupraPDF Studio garantiza una política estricta de **Soberanía y Privacidad de Datos (Zero-Exfiltration)**:
- **100% Offline / Zero Network Footprint:** La aplicación no abre sockets de red, no utiliza endpoints HTTP/HTTPS ni envía telemetría. Puede ejecutarse con total confianza en estaciones de trabajo aisladas de la red (*air-gapped*).
- **Rendimiento Nativo en C++:** Procesamiento de alta velocidad mediante motores nativos compilados (**MuPDF** y **QPDF**), permitiendo fusionar, dividir, renderizar y reorganizar pliegos documentales en milisegundos.
- **Integración Nativa con Windows (JumpList & Aero Snap):** Menú contextual nativo en la barra de tareas de Windows con iconos de alta resolución (`.ico`) y navegación directa mediante argumentos de línea de comandos (`--panel=<herramienta>`). Registro explícito de `AppUserModelID = "SupraPDFStudio.App.1.0"`.
- **Inteligencia NLU Local Desconectada:** Motor de procesamiento de lenguaje natural integrado que interpreta solicitudes en español e inglés sin recurrir a LLMs remotos ni incurrir en costos de suscripción.
- **Interfaz Frameless Fluent Antigravity:** Experiencia de usuario pulida con paleta gris slate (`#121215`, `#18181B`, `#27272A`), acento Verde Verdant (`#22C55E`, calibrado 1:1 con el icono oficial), bordes redondeados Fluent de 14px y soporte nativo completo para Windows Aero Snap y redimensionamiento dinámico.

---

## 2. Arquitectura y Tecnologías

SupraPDF Studio combina una interfaz moderna en Qt con un núcleo modular de ingeniería documental:

```
┌────────────────────────────────────────────────────────────────────────┐
│                      CAPA DE PRESENTACIÓN (UI/UX)                      │
│     PySide6 (Qt6) • Ventana Frameless Fluent • Paleta Gris Slate       │
│         Encabezado Dual Antigravity • Universal Search (Ctrl+K)        │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Señales Qt / Worker Threads
┌───────────────────────────────────▼────────────────────────────────────┐
│                    CAPA DE CONTROL Y CONTINUIDAD                       │
│    PipelineManager (Orquestador) • PDFWorker (QThread Asíncrono)       │
│    SettingsManager (Singleton JSON) • LocalNLUEngine (Reglas Offline)  │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Invocación Core
┌───────────────────────────────────▼────────────────────────────────────┐
│                    NÚCLEO DE PROCESAMIENTO (CORE)                      │
│                                                                        │
│  ┌─────────────────────────┐  ┌─────────────────────────────────────┐  │
│  │   PyMuPDF (MuPDF en C)  │  │        pikepdf (QPDF en C++)        │  │
│  │  Render, Split, Merge,  │  │      Cifrado/Descifrado AES-256     │  │
│  │  N-up, Editor, Trazados │  │      Integridad Estructural PDF     │  │
│  └─────────────────────────┘  └─────────────────────────────────────┘  │
│  ┌─────────────────────────┐  ┌─────────────────────────────────────┐  │
│  │     LocalNLUEngine      │  │        Enterprise Converters        │  │
│  │  Tokenizer + Rule Match │  │    python-docx, openpyxl, pptx      │  │
│  │  Slot/Entity Extraction │  │    Pillow, reportlab & img2pdf      │  │
│  └─────────────────────────┘  └─────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────┘
```

### Tabla de Dependencias y Tecnologías Clave

| Componente | Versión | Rol Arquitectónico |
| :--- | :---: | :--- |
| **PySide6** | `6.7+` | Framework gráfico nativo Qt6 para la interfaz Frameless Fluent. |
| **PyMuPDF (`fitz`)** | `1.24+` | Motor C de renderizado vectorial ultrarrápido y manipulación geométrica de páginas. |
| **pikepdf (`QPDF`)** | `8.15+` | Manipulación de bajo nivel de árboles de objetos PDF y cifrado AES-256. |
| **python-docx** | `1.1+` | Reconstrucción estructural y exportación a documentos Microsoft Word (`.docx`). |
| **openpyxl** | `3.1+` | Generación de libros y extracción de tablas tabuladas a Microsoft Excel (`.xlsx`). |
| **python-pptx** | `0.6+` | Generación de presentaciones de diapositivas Microsoft PowerPoint (`.pptx`). |
| **Pillow (PIL)** | `10.3+` | Procesamiento, downsampling y optimización de espacios de color en imágenes rasterizadas. |
| **reportlab** | `4.2+` | Ensamblado de lienzos vectoriales, composición de documentos e imposición de páginas. |
| **qtawesome** | `1.3+` | Integración de tipografía vectorial e iconografía FontAwesome 5. |

---

## 3. Matriz de Herramientas de la Suite

La suite incluye 10 herramientas especializadas accesibles desde la barra lateral o mediante el Agente NLU:

1. **Unir PDFs (Merge):** Fusión masiva de documentos con reordenamiento interactivo mediante arrastre.
2. **Dividir PDF (Split):** Extracción por rangos de páginas (ej. `1-3, 5, 8-12`), separación en partes uniformes o páginas sueltas.
3. **Comprimir PDF (Compress):** Optimización adaptativa en 3 perfiles: *Extrema*, *Equilibrada (Recomendada)* y *Ligera*.
4. **Seguridad (Security):** Cifrado robusto AES-256 con contraseñas de apertura/permisos y descifrado offline.
5. **Organizar (Organize):** Rotación de páginas en cuadrantes (90°, 180°, 270°) y supresión permanente de pliegos.
6. **Conversiones (Convert):** Detección multiformato bidireccional (PDF ↔ Word, Excel, PowerPoint, Imágenes PNG/JPG).
7. **Editor Visual (Editor):** Lienzo interactivo de alta resolución para anotaciones, formas vectoriales, firmas y marcas de agua.
8. **Historial de Auditoría (History):** Registro transaccional local de archivos generados y métricas de optimización.
9. **Asistente NLU (AI Agent):** Interfaz conversacional desconectada para orquestar la suite mediante lenguaje natural.
10. **Panel de Configuración (Settings):** Administración de rutas de salida (Downloads o por categorías) y plantillas dinámicas de nombramiento (`{original}_{action}_{date}`).

---

## 4. Guía de Instalación y Puesta en Marcha

### Opción A: Instalador Oficial para Windows (Recomendado)
Descarga la última versión empaquetada lista para instalar desde la sección de **Releases**:
1. Descarga el archivo instalador: `SupraPDF_Studio_Setup_v1.0.0.exe`.
2. Ejecuta el asistente de instalación. No requiere permisos de administrador obligatorios (`PrivilegesRequired=lowest`).
3. El instalador creará automáticamente accesos directos en el Menú Inicio y en el Escritorio.

### Opción B: Ejecución desde Código Fuente (Entorno de Desarrollo)
1. **Clonar el repositorio:**
   ```powershell
   git clone https://github.com/juacortesva/pdf-suite.git
   cd pdf-suite
   ```
2. **Crear y activar un entorno virtual de Python 3.11+:**
   ```powershell
   python -m venv venv
   .\venv\Scripts\activate
   ```
3. **Instalar dependencias:**
   ```powershell
   pip install -r requirements.txt
   ```
4. **Ejecutar la aplicación:**
   ```powershell
   python main.py
   ```
   *Para saltar directamente a una herramienta desde la consola:*
   ```powershell
   python main.py --panel=merge
   python main.py --panel=compress
   ```

---

## 5. Compilación del Instalador y Binarios

Para compilar el binario ejecutable y el instalador Setup oficial de forma local:

1. **Compilación limpia con PyInstaller:**
   ```powershell
   pyinstaller SupraPDF_Studio.spec --noconfirm --clean
   ```
2. **Generación del Instalador Inno Setup:**
   ```powershell
   iscc installer/setup.iss
   ```
   El instalador se generará en `installer/Output/SupraPDF_Studio_Setup_v1.0.0.exe`.

---

## 6. Estructura del Proyecto

```
SupraPDF_Studio/
├── assets/                     # Iconos multicapa (.ico, .png), logotipos y JumpList icons
│   ├── icons/                  # Iconos nativos (.ico) para tareas de Windows JumpList
│   ├── icon.ico                # Icono principal de aplicación y setup
│   └── icon.png                # Logotipo maestro de alta fidelidad
├── config/                     # Configuraciones persistentes del usuario (user_settings.json)
├── core/                       # Núcleo de lógica de negocio y motores documentales
│   ├── config.py               # Metadatos, versión y rutas del sistema
│   ├── jumplist.py             # Integración COM nativa de JumpList en Windows
│   ├── nlu_agent.py            # Motor NLU offline determinista
│   ├── pipeline_manager.py     # Encadenamiento y continuidad entre herramientas
│   ├── settings_manager.py     # Gestor singleton de preferencias y rutas
│   └── ...                     # Motores de compresión, conversión, cifrado y fusión
├── docs/                       # Suite de Documentación de Ingeniería de Software
│   ├── requirements/srs.md     # Software Requirements Specification (IEEE/ISO)
│   ├── architecture/c4_model.md# C4 Architecture Model (Nivel 1, 2 y 3)
│   ├── architecture/nlu_pipeline.md # Pipeline NLU y Diagramas de Secuencia
│   └── adr/                    # Architecture Decision Records (ADR-001 a ADR-004)
├── installer/                  # Script oficial de compilación Inno Setup (setup.iss)
├── ui/                         # Capa de presentación gráfica PySide6 / Qt6
│   ├── main_window.py          # Ventana Frameless Fluent, WM_NCHITTEST, Header Dual y JumpList
│   ├── sidebar.py              # Barra de navegación lateral de 10 herramientas
│   ├── theme.py                # Paleta corporativa Gris Slate y Verde Verdant (#22C55E)
│   └── panels/                 # Paneles especializados (Merge, Split, Convert, etc.)
├── main.py                     # Punto de entrada de la aplicación y AppUserModelID
├── SupraPDF_Studio.spec        # Especificación de compilación congelada de PyInstaller
└── requirements.txt            # Dependencias del ecosistema Python
```

---

## 7. Suite de Documentación de Arquitectura e Ingeniería

Consulte la carpeta [`docs/`](docs/) para acceder a la especificación técnica integral del sistema:
- **[Especificación de Requisitos de Software (SRS)](docs/requirements/srs.md):** Requisitos funcionales (RF01-RF05) y no funcionales (RNF01-RNF04).
- **[Modelo C4 de Arquitectura](docs/architecture/c4_model.md):** Diagramas Mermaid.js de Contexto de Sistema, Contenedores Lógicos y Componentes de Procesamiento.
- **[Pipeline de NLU Offline](docs/architecture/nlu_pipeline.md):** Diagrama de flujo y secuencia del Agente NLU y Despachador de Comandos.
- **Architecture Decision Records (ADRs):**
  - [ADR-001: Selección de PySide6 con Ventana Frameless Fluent](docs/adr/ADR-001-pyside6-frameless-ui.md)
  - [ADR-002: Motor de Lenguaje Natural Offline Basado en Reglas Locales](docs/adr/ADR-002-offline-local-nlu.md)
  - [ADR-003: Empaquetado y Distribución mediante Inno Setup y PyInstaller](docs/adr/ADR-003-inno-setup-distribution.md)
  - [ADR-004: Almacenamiento Desacoplado en JSON con SettingsManager Singleton](docs/adr/ADR-004-json-persistent-settings.md)

---

## 8. Licencia y Privacidad

Distribuido bajo la Licencia **MIT**. Consulte el archivo `LICENSE` para más información.

**Privacidad por Diseño (Privacy by Design):** Ningún dato, archivo o fragmento de texto procesado por SupraPDF Studio sale de su equipo.
