# Roadmap de Desarrollo — SupraPDF Studio

Este documento establece el mapa de evolución técnica y estratégica de **SupraPDF Studio**, consolidando los logros de ingeniería completados y definiendo los objetivos de los próximos lanzamientos mayores y menores.

---

## 1. Cronograma de Hitos y Versiones

| Versión | Nombre Clave | Estado | Enfoque Principal |
| :--- | :--- | :--- | :--- |
| **v1.0.0** | Verdant | **Completado (100%)** | Lanzamiento inicial 100% Offline con 10 herramientas base y asistencia NLU. |
| **v1.0.1** | Verdant | **Completado (100%)** | Paridad funcional, saludo nativo Win32, i18n inicial en 6 idiomas y ADRs formales. |
| **v1.0.2** | Verdant | **Completado (100%)** | Geometría responsiva, permisos HKA en instalador Inno Setup y Win32 JumpList. |
| **v1.0.3** | Verdant Mainline | **Completado (100%)** | Hotfix de producción: Hit-testing High-DPI en portátiles, selectores seguros y editor 768p. |
| **v1.1.0** | **Onyx (2026)** | **Completado (100%)** | **Evolución mayor integral:** Visor nativo, Extracción lossless, Reparación PDF de 1er nivel, i18n total en 6 idiomas, Herramientas Recientes dinámicas y paleta Onyx. |
| **v1.1.1** | Oleada A | *En preparación (`master`)* | Migración legal `GNU AGPL-3.0-only` (`ADR-023`), estabilidad de rotación y `QPdfSearchModel` en `ViewerPanel`, `Recent Activity` + `utils/tool_catalog.py` + `QMessageBox` en tema claro, adjuntos acumulativos en `AIChatPanel`. *(Pendiente cerrar 2 tests obsoletos de Tesseract y publicar + PR WinGet).* |
| **v1.1.2** | Oleada B | *Planificado* | Pulido de ergonomía UI (incl. desactivar cambio accidental con rueda del mouse en `QComboBox` en Configuración y paneles con scroll). |
| **v1.2.0** | — | *Planificado* | OCR offline maduro en CPU, indexación local de carpetas y firma digital criptográfica con certificados X.509. |
| **v2.0.0** | — | *Futuro* | Motor híbrido de maquetación avanzada, sincronización P2P local cifrada y plugins offline sandboxed. |

---

## 2. Hito Mayor: v1.1.0 "Onyx" (2026) — 100% Completado

El ciclo de desarrollo de **SupraPDF Studio 1.1.0 Onyx** ha sido ejecutado satisfactoriamente en su totalidad, superando las 13 fases de ingeniería del plan maestro y alcanzando **264 pruebas automatizadas con un 100% de éxito**.

### Resumen de Metas Alcanzadas:
- [x] **Módulo de Extracción de Imágenes Lossless (`ImageExtractorPanel`):** Extracción directa de streams XObjects y compresión ZIP sin recompresión destructiva.
- [x] **Módulo Dedicado de Reparación (`RepairPanel`):** Promoción a panel de primer nivel con reconstrucción física de tablas xref y flujos de contenido corruptos.
- [x] **Visor PDF Nativo Vectorial (`ViewerPanel`):** Integración con `QPdfView`, modos de página, miniaturas y búsqueda integrada.
- [x] **Internacionalización y Reactividad Hexagonal (6 Idiomas):** Paridad simétrica al 100% en ES, EN, FR, PT, RU y ZH, con barrido total de cadenas quemadas en la interfaz.
- [x] **Diálogo de Primer Inicio Frameless (`FirstRunDialog`):** Selector de idioma y tema interactivo antes de cargar la sesión principal.
- [x] **Herramientas Recientes Dinámicas en Home:** Rastreador FIFO de las últimas 5 herramientas utilizadas con tarjetas interactivas y tematizadas.
- [x] **Pestaña de Metadatos Documentales (`MetadataPanel`):** Inspección exhaustiva y purga forense de propiedades confidenciales.
- [x] **Comparador Visual de PDFs (`ComparePanel`):** Detección lado a lado de discrepancias visuales y estructurales.
- [x] **Editor Visual Enriquecido (`VisualEditorPanel`):** Firmas manuscritas con remoción de fondo blanco, sellos y formas vectoriales.
- [x] **Confinamiento Seguro de Funciones Beta:** Feature flag `enable_beta_features` para aislar herramientas preliminares como OCR.
- [x] **Diseño Visual Onyx:** Paleta de grafito neutro y obsidiana con acentos esmeralda y cero dependencias de servicios externos.

---

## 3. Próximos Pasos: Objetivos v1.2.0

- [ ] **Maduración del Motor de OCR 100% Offline:**
  - Optimización de segmentación por columnas y bloques de lectura en documentos con maquetación compleja sin requerir Language Packs externos.
  - Generación de capas de texto invisible incrustadas directamente en el PDF escaneado (PDF/A searchable).
- [ ] **Firmas Digitales Criptográficas PAdES (X.509):**
  - Firma documental digital mediante certificados de clave pública locales (`.pfx` / `.p12`) y validación de sellos de tiempo locales.
- [ ] **Indexación y Búsqueda en Lotes (Desktop Search):**
  - Motor de búsqueda local ultrarrápido sobre colecciones de PDFs en carpetas del usuario con índice invertido en SQLite FTS5.
- [ ] **Conversión Avanzada a Formato PDF/A:**
  - Preservación a largo plazo con validación de conformidad PDF/A-1b y PDF/A-2b para archivo legal.

---

## 4. Visión de Futuro: v2.0.0

- [ ] **Arquitectura de Plugins Offline Aislados:**
  - API de extensiones para permitir a la comunidad incorporar nuevos procesadores de documentos en entornos protegidos (sandbox local).
- [ ] **Sincronización P2P Cifrada Local (Air-Gapped Sync):**
  - Transferencia segura de documentos procesados entre equipos de la misma red de área local (LAN) sin tocar internet.
- [ ] **Soporte Multiplataforma (Linux / macOS):**
  - Desacoplamiento de las llamadas nativas Win32 hacia abstracciones POSIX nativas conservando PySide6.
