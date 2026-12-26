# SupraPDF Studio 1.0.2 Verdant — Official Production Release

**SupraPDF Studio** es una suite documental de escritorio de alto rendimiento, nativa para Windows, enfocada en la privacidad absoluta del usuario (100% Offline / Air-Gapped) con asistencia orquestada mediante procesamiento de lenguaje natural (NLU) local.

---

### Novedades Principales en 1.0.2 Verdant Mainline

- **Distribución Oficial y Releases Satélite:**
  - Migración y consolidación de todos los enlaces públicos hacia el repositorio satélite de releases: `https://github.com/juacortesva/suprapdf-studio-releases`.
  - Establecimiento de `v1.0.2 Verdant Mainline` como la única versión oficial canónica y activa de producción.
- **Identidad de Marca & UI Polish:**
  - Estandarización oficial a **SupraPDF Studio** y codename **Verdant** sin comillas ni sufijos redundantes.
  - Título superior integrado y limpio sin líneas fantasma ni desalineaciones tipográficas.
  - Saludo en pantalla de inicio con nombres de pila extraídos nativamente vía Win32 (`Secur32.dll`) con algoritmo de filtrado hispano.
  - Desacoplamiento estructural del botón de Configuración en la barra lateral con separador horizontal (`sep_settings`).
- **Paridad Funcional 1:1 (Herramientas Clásicas y Asistente IA):**
  - **Reparación XRef:** Saneamiento de documentos dañados o corruptos con doble motor pikepdf y PyMuPDF.
  - **Foliado Paramétrico:** Numeración flexible con selección de cuadrantes, offset, tipografía y plantillas dinámicas.
  - **Marcas de Agua:** Estampado morfológico en ángulo con control de opacidad alfa, escala y color.
- **Motor NLU Resiliente & Diálogos Interactivos:**
  - Soporte multilingüe en 6 idiomas (`es`, `en`, `fr`, `pt`, `zh`, `ru`).
  - Detección de parámetros faltantes y diálogos de clarificación proactiva sin abortar la intención del usuario.
  - Memoria conversacional de sesión volátil y particionado multi-output tolerante a erratas.
- **Ingeniería & Requerimientos Atómicos (ISO/IEC/IEEE 29148):**
  - Matriz formal completa de requerimientos atómicos en `docs/requirements/` (36 RFs, 2 SYS, 3 RNFs).
  - Registros de Decisiones de Arquitectura (ADR-001 a ADR-004) y propuestas evolutivas (ADR-005 OCR, ADR-006 Firma, ADR-007 Conversión bidireccional).
  - Políticas de Privacidad (`PRIVACY.md`), Seguridad (`SECURITY.md`) y Licencia (`LICENSE`).

---

### Información del Instalador Oficial

- **Archivo:** `SupraPDF_Studio_Setup_v1.0.2.exe`
- **Plataforma:** Windows 10 / Windows 11 (x64)
- **Empaquetado:** Inno Setup 6 (Compresión LZMA2 Ultra)
- **Modo:** Instalación sin requerir privilegios de Administrador (opción de elevación dialogada)
