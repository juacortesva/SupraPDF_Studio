# SupraPDF Studio — Especificación de Arquitectura Empresarial (v1.0.0 "Verdant")

## 1. Visión General del Proyecto
**SupraPDF Studio** es una suite de escritorio nativa para Windows 11, 100% offline y de alto rendimiento para la manipulación, conversión, seguridad y edición interactiva de documentos PDF. Diseñada como una alternativa empresarial privada a plataformas en la nube (como iLovePDF), garantiza que ningún documento sensible abandone el equipo local.

---

## 2. Arquitectura del Sistema (Layered Architecture)

El sistema sigue un patrón de arquitectura modular por capas con separación estricta entre la interfaz gráfica (UI) y la lógica de negocio / procesamiento documental (Core):

```
SupraPDF_Studio/
├── main.py                     # Punto de entrada, configuración High-DPI y bootstrap Qt6
├── requirements.txt            # Dependencias congeladas del entorno
├── SupraPDF_Studio.spec        # Configuración de empaquetado PyInstaller
├── docs/
│   └── ENTERPRISE_SPEC.md      # Especificación técnica y arquitectura (este documento)
├── core/                       # Capa de Dominio y Motores de Procesamiento
│   ├── worker.py               # Hilo asíncrono QThread universal (PDFWorker)
│   ├── history_repository.py   # Repositorio SQLite thread-safe de auditoría (%APPDATA%/SupraPDF_Studio/history.db)
│   ├── pipeline_manager.py     # Gestor de continuidad y transferencia de archivos entre herramientas
│   ├── merger.py               # Motor de unión de PDFs
│   ├── splitter.py             # Motor de división por rangos, intervalos y páginas
│   ├── compressor.py           # Motor de compresión con perfiles de remuestreo y flate
│   ├── security.py             # Motor criptográfico AES-256 (pikepdf)
│   ├── organizer.py            # Motor de rotación y eliminación de páginas
│   ├── converter.py            # Motor híbrido de conversión bidireccional (COM + Nativo)
│   ├── editor.py               # Motor de renderizado HD, marcas de agua, firmas y anotaciones
│   └── nlu_engine.py           # Motor NLU Local Offline (Regex + Imposición N-up, Rotación, Marcas)
├── ui/                         # Capa de Presentación (PySide6 / Qt6)
│   ├── main_window.py          # Ventana principal, navegación y receptor del pipeline
│   ├── sidebar.py              # Navegación lateral con indicadores cromáticos por herramienta
│   ├── drop_zone.py            # Componente Drag & Drop adaptativo y responsivo
│   ├── progress_panel.py       # Barra de progreso, menú de continuidad y registro de auditoría
│   └── panels/                 # Vistas especializadas por dominio funcional
│       ├── merge_panel.py      # Panel Unir PDFs (#3B82F6)
│       ├── split_panel.py      # Panel Dividir PDF (#F97316)
│       ├── compress_panel.py   # Panel Comprimir PDF (#EF4444)
│       ├── security_panel.py   # Panel Seguridad AES-256 (#EAB308)
│       ├── organize_panel.py   # Panel Organizar Páginas (#8B5CF6)
│       ├── convert_panel.py    # Panel Conversiones Bidireccionales (#10B981)
│       ├── editor_panel.py     # Panel Editor y Visor Interactivo (#06B6D4)
│       ├── history_panel.py    # Panel de Historial y Auditoría Local (#64748B)
│       └── ai_chat_panel.py    # Panel de Asistente IA y Chat NLU (#34D399)
└── utils/                      # Utilidades Transversales y Design System
    ├── theme.py                # Design System, paleta cromática y estilos QSS
    └── helpers.py              # Validación de archivos, parseo de rangos y formatos
```

---

## 3. Design System Ejecutivo (v1.2.0-dev)

### 3.1 Paleta Base (Modo Oscuro Windows 11)
| Token | Valor Hex | Propósito |
| :--- | :--- | :--- |
| `bg_primary` | `#1C1C1E` | Fondo principal del área de trabajo |
| `bg_secondary` | `#2C2C2E` | Tarjetas, contenedores y superficies elevadas |
| `bg_tertiary` | `#3A3A3C` | Estados hover y controles secundarios |
| `bg_input` | `#242426` | Campos de texto, listas y selectores |
| `sidebar_bg` | `#111113` | Fondo de barra de navegación lateral |
| `accent_primary` | `#10B981` | **Verde Ejecutivo (Emerald)** — Acento global primario |
| `accent_hover` | `#34D399` | Estado hover del acento principal |
| `accent_pressed` | `#059669` | Estado activo/presionado del acento principal |

### 3.2 Identidad Cromática por Herramienta (`TOOL_COLORS`)
Cada módulo cuenta con un color de acento semántico que se aplica a su indicador lateral, encabezado, iconos vectoriales (`qtawesome`), bordes activos y botones de acción:

| Módulo / Herramienta | Identificador | Color Hex | Nombre Semántico | Icono Vectorial |
| :--- | :--- | :--- | :--- | :--- |
| **Unir PDFs** | `merge` | `#3B82F6` | Azul Ejecutivo | `fa5s.link` |
| **Dividir PDF** | `split` | `#F97316` | Naranja Intenso | `fa5s.cut` |
| **Comprimir PDF** | `compress` | `#EF4444` | Rojo Coral | `fa5s.compress-arrows-alt` |
| **Seguridad** | `security` | `#EAB308` | Ámbar Dorado | `fa5s.lock` |
| **Organizar** | `organize` | `#8B5CF6` | Violeta | `fa5s.th-large` |
| **Conversiones** | `convert` | `#10B981` | Verde Esmeralda | `fa5s.exchange-alt` |
| **Editor Visual** | `editor` | `#06B6D4` | Turquesa Cyan | `fa5s.edit` |
| **Historial** | `history` | `#64748B` | Gris Slate | `fa5s.history` |
| **Asistente IA** | `ai_assistant` | `#34D399` | Menta Neon | `fa5s.robot` |

---

## 4. Concurrencia, Rendimiento y Seguridad de Hilos

1. **Procesamiento Asíncrono (`PDFWorker`)**:
   - Todas las operaciones de E/S intensiva (unión, división, compresión, cifrado, conversión y guardado) se ejecutan en un hilo secundario `QThread` mediante `core/worker.py`.
   - El hilo emite señales `progress(int)`, `status_message(str)`, `result_ready(object)` y `finished(bool, str)` hacia la interfaz principal para mantener 60 FPS constantes.
2. **Aislamiento COM en Hilos (`comtypes`)**:
   - Las conversiones con Microsoft Office (Word, Excel, PowerPoint) encapsulan `comtypes.CoInitialize()` y `comtypes.CoUninitialize()` en bloques `try...finally` seguros por hilo.
3. **Renderizado Asíncrono de Miniaturas (`ThumbnailLoaderThread`)**:
   - El visor interactivo carga miniaturas en segundo plano con soporte de interrupción inmediata al cambiar de documento.

---

## 5. Responsividad y Experiencia Post-Procesado

1. **Sistema Scrollable Universal**:
   - Todos los paneles están envueltos en contenedores `QScrollArea` sin bordes (`QFrame.Shape.NoFrame`) con `setWidgetResizable(True)`, garantizando operabilidad completa incluso en resoluciones compactas (`800x600 px`).
2. **Acciones Rápidas Post-Procesado**:
   - Al finalizar exitosamente cualquier operación en `ProgressPanel`, el usuario dispone de botones directos con iconos vectoriales para:
     - **Abrir Archivo**: Ejecución inmediata del documento o carpeta generada mediante `os.startfile`.
     - **Abrir Carpeta**: Apertura del Explorador de Windows seleccionando el archivo resultante (`explorer /select,"<ruta>"`).

---

## 6. Estado de Sprints y Hoja de Ruta (v1.2.0 Enterprise)

| Sprint | Módulo / Alcance | Estado | Cobertura |
| :--- | :--- | :--- | :--- |
| **Sprint 1** | Design System Verde Ejecutivo (`#10B981`), Arquitectura Modular y Responsividad Universal | **COMPLETADO** | 100% |
| **Sprint 2** | Repositorio de Historial y Auditoría SQLite (`history.db`) + Middleware PipelineManager | **COMPLETADO** | 100% |
| **Sprint 3** | Editor y Visor PDF Interactivo HD (`QGraphicsView` + `QGraphicsScene`) con Dibujo Libre, Formas y Texto | **COMPLETADO** | 100% |
| **Sprint 4** | Asistente IA Local Offline, Motor NLU Omnipresente, Detección de Copy-Paste y Extracción | **COMPLETADO** | 100% |
| **Sprint 5** | Limpieza de Entorno, Configuración PyInstaller (`SupraPDF_Studio.spec`) y Empaquetado Producción | **COMPLETADO** | 100% |

**Estado General del Proyecto:** `PRODUCCIÓN LISTA (v1.2.0 Release Candidate 100% Offline)`
