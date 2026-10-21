# SupraPDF Studio 1.0.1 Verdant — Official Production Release
SupraPDF Studio es una suite documental de escritorio de alto rendimiento, nativa para Windows, enfocada en la privacidad absoluta del usuario (100% Offline / Air-Gapped) con asistencia orquestada mediante procesamiento de lenguaje natural (NLU) local.
---
### Novedades Principales en 1.0.1 Verdant Mainline
- **Identidad de Marca & UI Polish:**
  - Estandarización oficial a **SupraPDF Studio** y codename **Verdant** sin sufijos ni guiones.
  - Título superior integrado y limpio sin líneas fantasma.
  - Saludo en pantalla de inicio con nombres de pila extraídos nativamente vía Win32 (`Secur32.dll`).
  - Desacoplamiento estructural del botón de Configuración en la barra lateral.
- **Paridad Funcional 1:1 (Herramientas Clásicas y Asistente IA):**
  - **Reparación XRef:** Saneamiento de documentos dañados o corruptos con pikepdf y PyMuPDF.
  - **Foliado Paramétrico:** Numeración flexible (`Página X de Y`) con selección de cuadrantes y tipografía.
  - **Marcas de Agua:** Estampado morfológico en ángulo con control de opacidad alfa y color.
- **Motor NLU Resiliente & Diálogos Interactivos:**
  - Soporte multilingüe en 6 idiomas (`es`, `en`, `fr`, `pt`, `zh`, `ru`).
  - Detección de parámetros faltantes y diálogos de clarificación proactiva en lugar de fallos genéricos.
  - Memoria conversacional de sesión y particionado multi-output tolerante a erratas.
- **Ingeniería & Arquitectura Formal (`docs/`):**
  - Matriz de Requisitos de Software formal (SRS) con 12 RFs y 8 RNFs.
  - Registros de Decisiones de Arquitectura (ADR-001 a ADR-004) bajo el estándar Michael Nygard.
  - Políticas de Privacidad (`PRIVACY.md`), Seguridad (`SECURITY.md`) y Licencia (`LICENSE`).
---
### Información del Instalador Oficial
- **Archivo:** `SupraPDF_Studio_Setup_v1.0.1.exe`
- **Plataforma:** Windows 10 / Windows 11 (x64)
- **Empaquetado:** Inno Setup 6 (Compresión LZMA2 Ultra)
- **Tamaño:** ~103.2 MB
- **Integridad (SHA-256):** `FC773F60DE3DA9377D0D744C5044014972B7BAE572331ACD6C3794EF474E6DE8`
