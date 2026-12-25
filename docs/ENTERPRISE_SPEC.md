# SupraPDF Studio — Especificación de Arquitectura Empresarial (v1.0.0 "Verdant")
### Arquitectura de Software, Design System y Documentación Técnica de Referencia

**Versión del Documento:** 1.0.0  
**Lanzamiento Oficial:** v1.0.0 "Verdant"  
**Autor y Arquitecto Principal:** Juan David Cortés Vaca  
**Licencia:** GNU AGPL-3.0-only (Copyright (c) 2026 Juan David Cortés Vaca)  
**Estado:** Aprobado / Producción  

---

## 1. Visión General del Proyecto
**SupraPDF Studio** es una suite de escritorio nativa para Microsoft Windows 10 y Windows 11 (64 bits), **100% offline, privada y de alto rendimiento**, diseñada para la manipulación, conversión, seguridad criptográfica, auditoría y edición interactiva de documentos en formato PDF. 

Diseñada como la alternativa corporativa definitiva a plataformas SaaS en la nube (como iLovePDF, Smallpdf o Adobe Acrobat Cloud), **garantiza contractualmente y por diseño que ningún documento sensible, metadato o consulta en lenguaje natural abandone el equipo local (Zero-Exfiltration)**.

---

## 2. Arquitectura del Sistema (Layered Architecture)

El sistema implementa un patrón de arquitectura modular en capas con separación estricta entre la interfaz gráfica (UI), los motores de procesamiento documental (Core) y la capa de almacenamiento/localización:

```
SupraPDF_Studio/
├── main.py                     # Punto de entrada, configuración High-DPI y bootstrap Qt6
├── requirements.txt            # Dependencias oficiales del entorno
├── SupraPDF_Studio.spec        # Configuración de empaquetado optimizada para PyInstaller
├── CONTRIBUTING.md             # Guía de contribución y estándares de código
├── LICENSE                     # Licencia oficial GNU AGPL-3.0-only (ver ADR-023)
├── THIRD_PARTY_NOTICES.md      # Inventario y atribuciones de licencias de terceros
├── TERMS_AND_PRIVACY.md        # Política de privacidad y términos 100% offline
├── docs/                       # Suite de Documentación Técnica Corporativa
│   ├── ENTERPRISE_SPEC.md      # Especificación técnica y arquitectura (este documento)
│   ├── DEVELOPMENT.md          # Manual de desarrollo, pruebas y compilación
│   ├── requirements/
│   │   └── srs.md              # Requisitos de software bajo estándar ISO/IEC/IEEE 29148
│   ├── architecture/
│   │   ├── c4_model.md         # Diagramas de Contexto, Contenedores y Componentes C4
│   │   ├── nlu_pipeline.md     # Flujo NLU offline y diagrama de secuencia de ejecución
│   │   └── data_flow.md        # Flujo de datos en memoria y ciclo de vida sin fugas en disco
│   └── adr/                    # Architecture Decision Records
│       ├── ADR-001-pyside6-frameless-ui.md
│       ├── ADR-002-offline-local-nlu.md
│       ├── ADR-003-inno-setup-distribution.md
│       ├── ADR-004-json-persistent-settings.md
│       ├── ADR-005-win32-jumplist-com-integration.md
│       ├── ADR-006-reactive-i18n-framework.md
│       └── ADR-007-home-dashboard-architecture.md
├── core/                       # Capa de Dominio y Motores de Procesamiento
│   ├── config.py               # Metadatos globales y resolución de rutas multiplataforma
│   ├── history_repository.py   # Repositorio SQLite WAL thread-safe (%APPDATA%/SupraPDF_Studio/history.db)
│   ├── i18n.py                 # Gestor reactivo de internacionalización (6 idiomas: ES, EN, FR, PT, ZH, RU)
│   ├── jumplist.py             # Integración COM nativa con Windows Shell JumpList
│   ├── pipeline_manager.py     # Gestor de continuidad y transferencia de archivos entre módulos
│   ├── settings_manager.py     # Singleton de preferencias de usuario persistidas en JSON
│   ├── converter.py            # Motor híbrido de conversión bidireccional (Office, PDF, Imágenes)
│   ├── editor.py               # Motor de renderizado vectorial, marcas, firmas y redacciones
│   ├── nlu_agent.py            # Orquestador del asistente conversacional
│   └── nlu_engine.py           # Motor determinista NLU (Regex + Lexer local sub-milisecond)
├── locales/                    # Diccionarios de traducción JSON (es, en, fr, pt, zh, ru)
├── ui/                         # Capa de Presentación (PySide6 / Qt6 Fluent UI)
│   ├── main_window.py          # Ventana Frameless Antigravity, WM_NCHITTEST y Aero Snap
│   ├── sidebar.py              # Barra lateral de navegación con iconos vectoriales (11 módulos)
│   ├── about_dialog.py         # Diálogo Acerca de con visor de licencia AGPL-3.0, avisos de terceros y política offline
│   ├── feedback_dialog.py      # Diálogo corporativo de calificación y feedback local
│   ├── drop_zone.py            # Componente Drag & Drop adaptativo y responsivo
│   ├── output_name_widget.py   # Selector de plantillas de nombres dinámicas y carpetas
│   ├── progress_panel.py       # Barra de progreso, menú de continuidad y estados
│   └── panels/                 # Vistas especializadas por módulo funcional
│       ├── home_panel.py       # Panel 0: Inicio / Dashboard principal y actividad reciente
│       ├── merge_panel.py      # Panel 1: Unir PDFs
│       ├── split_panel.py      # Panel 2: Dividir PDF
│       ├── compress_panel.py   # Panel 3: Comprimir PDF
│       ├── security_panel.py   # Panel 4: Seguridad AES-256
│       ├── organize_panel.py   # Panel 5: Organizar Páginas
│       ├── convert_panel.py    # Panel 6: Conversiones Bidireccionales
│       ├── editor_panel.py     # Panel 7: Editor Visual Interactivo
│       ├── history_panel.py    # Panel 8: Historial y Auditoría Local
│       ├── ai_chat_panel.py    # Panel 9: Asistente IA Offline
│       └── settings_panel.py   # Panel 10: Configuración y Preferencias
└── utils/                      # Design System y Utilidades Transversales
    ├── theme.py                # Design System Verdant (#22C55E) y estilos QSS
    └── helpers.py              # Validación de archivos, parseo de rangos y formateadores
```

---

## 3. Design System "Verdant"

### 3.1 Paleta Base Corporativa (Dark Slate & Verdant Green)
| Token | Valor Hex | Propósito |
| :--- | :--- | :--- |
| `bg_root` | `#121215` | Fondo exterior de ventana y barra de título superior |
| `bg_primary` | `#18181B` | Superficie principal de paneles y tarjetas de contenido |
| `bg_secondary` | `#1E1E22` | Superficies elevadas y tarjetas interactivas |
| `bg_tertiary` | `#27272A` | Estados hover y divisores neutros |
| `bg_input` | `#121215` | Campos de entrada de texto, búsqueda y selectores |
| `border` | `#27272A` | Bordes perimetrales y líneas de separación |
| `accent_primary` | `#22C55E` | **Verde Verdant Oficial** — Acento corporativo principal |
| `accent_hover` | `#16A34A` | Estado hover del acento Verde Verdant |
| `accent_pressed` | `#15803D` | Estado activo/presionado del acento principal |
| `accent_secondary` | `#06B6D4` | Turquesa Ejecutivo (Editor Visual) |
| `status_error` | `#EF4444` | Alertas críticas y botón de cierre de ventana |

### 3.2 Identidad Cromática Unificada por Módulo
Para evitar disonancias cromáticas, toda la suite utiliza acentos unificados con base en Verde Verdant (`#22C55E`):

| Módulo / Herramienta | Índice Stack | Identificador | Color Hex | Icono Vectorial QtAwesome |
| :--- | :---: | :--- | :--- | :--- |
| **Inicio / Dashboard** | 0 | `home` | `#22C55E` | `fa5s.home` |
| **Unir PDFs** | 1 | `merge` | `#22C55E` | `fa5s.link` |
| **Dividir PDF** | 2 | `split` | `#22C55E` | `fa5s.cut` |
| **Comprimir PDF** | 3 | `compress` | `#22C55E` | `fa5s.compress-arrows-alt` |
| **Seguridad AES** | 4 | `security` | `#22C55E` | `fa5s.lock` |
| **Organizar Páginas** | 5 | `organize` | `#22C55E` | `fa5s.th-large` |
| **Conversiones** | 6 | `convert` | `#22C55E` | `fa5s.exchange-alt` |
| **Editor Visual** | 7 | `editor` | `#06B6D4` | `fa5s.edit` |
| **Historial y Auditoría**| 8 | `history` | `#64748B` | `fa5s.history` |
| **Asistente IA** | 9 | `ai_assistant` | `#22C55E` | `fa5s.robot` |
| **Configuración** | 10 | `settings` | `#22C55E` | `fa5s.sliders-h` |

---

## 4. Concurrencia, Rendimiento y Seguridad de Hilos

1. **Procesamiento Asíncrono en Hilos de Trabajo (`QThread`)**:
   - Todas las operaciones de E/S pesada (unión, división, compresión, cifrado, conversión y guardado) se ejecutan en subprocesos dedicados `QThread`.
   - El hilo emite señales tipadas `progress(int)`, `status_message(str)` y `finished(bool, str)` hacia la interfaz principal para garantizar 60 FPS ininterrumpidos.
2. **Aislamiento COM en Conversiones Office (`comtypes`)**:
   - La interoperabilidad con aplicaciones de Microsoft Office encapsula `CoInitialize()` y `CoUninitialize()` en bloques `try...finally` por hilo, impidiendo bloqueos de concurrencia o hilos huérfanos.
3. **Escritura Atómica Segura en Disco (`os.replace`)**:
   - Los archivos resultantes se escriben primero en un archivo temporal oculto dentro de la carpeta destino y se sustituyen atómicamente al completarse, evitando la corrupción de documentos ante cortes eléctricos.

---

## 5. Arquitectura de Integración con Windows 10 / 11

1. **Ventana Frameless Fluent con Win32 `WM_NCHITTEST`**:
   - La barra de título y ventana eliminan el marco rígido estándar de Windows, proporcionando esquinas redondeadas de **14px** en estado normal y ajustándose dinámicamente a **0px** al maximizarse.
   - Manejo nativo de Windows Aero Snap, arrastre fluido entre monitores y redimensionamiento en bordes y esquinas con margen de 8px.
2. **Integración con Windows JumpList API (`core/jumplist.py`)**:
   - Registro del `AppUserModelID = "SupraPDFStudio.App.1.0"` en el subsistema Shell de Windows.
   - Creación de tareas de acceso rápido en el menú contextual de la barra de tareas con iconos `.ico` de alta resolución y salto directo vía argumentos `--panel=<nombre>`.
3. **Marco Reactivo de Internacionalización (`core/i18n.py`)**:
   - Soporte para 6 idiomas (Español, Inglés, Francés, Portugués, Chino Simplificado y Ruso) con actualización en caliente instantánea sin reiniciar la aplicación.
