# SupraPDF Studio

<p align="center">
  <img src="assets/icon.png" alt="SupraPDF Studio Logo" width="128" height="128">
</p>

<p align="center">
  <strong>Suite Profesional de Escritorio para Gestión, Seguridad y Transformación Documental PDF</strong><br>
  Versión Oficial v1.1.2 Onyx • 100% Offline • Privacidad Absoluta • Motor Nativo C++ • Windows 10/11
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Versi%C3%B3n-v1.1.2%20Onyx-22C55E?style=for-the-badge&logo=git&logoColor=white" alt="Versión v1.1.2 Onyx">
  <img src="https://img.shields.io/badge/Plataforma-Windows%2010%20%2F%2011%20x64-0078D4?style=for-the-badge&logo=windows&logoColor=white" alt="Windows 10/11 x64">
  <img src="https://img.shields.io/badge/Arquitectura-100%25%20Offline%20%2F%20Local--First-22C55E?style=for-the-badge&logo=shield&logoColor=white" alt="100% Offline / Local-First">
  <img src="https://img.shields.io/badge/Licencia-GNU%20AGPL--3.0-22C55E?style=for-the-badge&logo=gnu&logoColor=white" alt="Licencia GNU AGPL-3.0">
</p>

---

## Solución Definitiva para el Flujo Documental Empresarial

**SupraPDF Studio** (`v1.1.2 Onyx`) es una suite de escritorio nativa y de código abierto diseñada para profesionales independientes, estudios jurídicos, áreas financieras y organizaciones corporativas que exigen autonomía operativa total y protección inquebrantable de su información.

Permite editar, organizar, convertir, comparar, inspeccionar metadatos forenses, foliar, reparar, aplicar OCR nativo en Windows y asegurar documentos PDF directamente en la máquina local, con asistencia conversacional inteligente (NLU), **sin requerir conexión a Internet, sin enviar un solo byte de tus documentos a servidores remotos y sin cuotas periódicas de suscripción**.

---

## Beneficios y Capacidades Principales

### 1. Manipulación Masiva y Edición Visual de Alta Velocidad
- **Fusión y División Inteligente:** Combine docenas de archivos respetando marcadores o segmente por rangos y capítulos con renderizado en milisegundos.
- **Mesa de Trabajo Interactiva:** Reorganice, gire en cuadrantes y suprima páginas con vista previa fluida de miniaturas en alta resolución.
- **Conversión Multiformato y Markdown (.md):** Convierta bidireccionalmente documentos PDF con Office (Word, Excel, PowerPoint), imágenes rasterizadas y archivos Markdown estructurados.
- **Comparador Visual y Textual & OCR Nativo de Windows:** Compare PDFs a nivel de texto y píxeles con mapa de calor diferencial y genere PDFs buscables mediante la API nativa `Windows.Media.Ocr` (`winsdk`).

### 2. Suite de Seguridad Criptográfica y Saneamiento Forense
- **Cifrado Militar AES-256:** Proteja documentos confidenciales con contraseñas de lectura y de propietario, definiendo permisos específicos para impresión, copiado y edición (`pikepdf` / `qpdf` + `PyMuPDF`).
- **Inspección y Purga Forense de Metadatos:** Audite diccionarios `/Info`, flujos XML XMP, permisos, fuentes e imágenes incrustadas con sanitización irreversible.
- **Saneamiento y Rescate XRef:** Repare y recupere archivos PDF dañados o corruptos mediante reconstrucción profunda de tablas de referencias cruzadas y descarte seguro de flujos huérfanos.
- **Foliado Paramétrico y Marcas de Agua:** Numere expedientes automáticamente en 6 posiciones y estampe sellos vectoriales con transparencia y rotación precisa.

### 3. Asistente Inteligente Desconectado (Offline NLU)
- **Control por Lenguaje Natural:** Solicite transformaciones complejas en lenguaje ordinario (*"une estos tres reportes"*, *"extrae de la página 4 a la 10"*, *"agrega marca de agua CONFIDENCIAL"*).
- **Motor Heurístico y POS Local:** Análisis multilingüe en 6 idiomas ejecutado 100% en CPU local sin depender de APIs externas.
- **Diálogo Interactivo:** El asistente solicita parámetros de forma conversacional si detecta instrucciones incompletas.

### 4. Rendimiento Nativo y Experiencia Windows 11
- **Arquitectura de Baja Latencia (Lazy Loading):** Procesamiento multi-hilo en C++ (`PyMuPDF`, `pikepdf`, `Qt 6`) con carga diferida de paneles para arranque rápido.
- **Integración Fluida:** Soporte nativo para Aero Snap magnético, temas Oscuro y Claro de alto contraste con acento Verdant Green (`#22C55E`), internacionalización en 6 idiomas y menú contextual **JumpList** en la barra de tareas de Windows.

---

## Soberanía de Datos: SupraPDF Studio frente a Herramientas en la Nube

| Factor Clave | Herramientas Web en la Nube (iLovePDF, Smallpdf) | SupraPDF Studio (`v1.1.2 Onyx`) |
| :--- | :--- | :--- |
| **Privacidad y Exfiltración** | Archivos subidos a servidores y procesados en la nube. | **Cero exfiltración:** 100% procesado en la memoria local del equipo. |
| **Cumplimiento Legal** | Riesgo de violación en normativas de confidencialidad y RGPD. | **Cumplimiento automático:** La aplicación no transfiere documentos a terceros. |
| **Telemetría y Rastreo** | Seguimiento continuo de clics, IP y hábitos de uso. | **Cero telemetría en la app:** `SupraPDF_Studio.exe` es 100% offline. *(Nota: únicamente el instalador de Windows envía un evento anónimo único de conteo de instalación; ver [`PRIVACY.md`](PRIVACY.md)).* |
| **Velocidad y Productividad** | Dependiente de subida/bajada de red y colas de espera. | **Rendimiento instantáneo:** Procesamiento acelerado a velocidad de bus local. |
| **Disponibilidad** | Inoperable sin internet o ante caídas del proveedor. | **Autonomía total:** Funciona en entornos aislados (*air-gapped*). |
| **Licencia y Costes** | Planes de suscripción mensual recurrentes y límites por uso. | **Software Libre (`GNU AGPL-3.0`):** Sin cuotas por página ni suscripciones. |

---

## Requisitos del Sistema e Instalación

### Requisitos Mínimos
- **Sistema Operativo:** Windows 10 (64 bits, versión 1903+) o Windows 11.
- **Procesador:** CPU x86_64 compatible de doble núcleo a 1.6 GHz o superior.
- **Memoria RAM:** 4 GB de RAM (8 GB recomendados para documentos de gran volumen).
- **Espacio en Disco:** 350 MB de almacenamiento disponible.
- **Conexión de Red:** Ninguna (la aplicación `SupraPDF_Studio.exe` opera 100% offline).

### Instalación Rápida

#### Opción 1 — Instalador oficial (GitHub Releases)
1. Descargue el instalador oficial: **`SupraPDF_Studio_Setup_v1.1.2_Onyx.exe`** desde [Releases](https://github.com/juacortesva/suprapdf-studio-releases/releases/latest).
2. Ejecute el instalador con un solo clic (no requiere privilegios elevados de administrador).
3. Inicie **SupraPDF Studio** desde el acceso directo del Escritorio o el Menú Inicio.

#### Opción 2 — Windows Package Manager (WinGet)
```powershell
winget install JuanCortes.SupraPDFStudio
```

---

## Soporte y Licencia Open Source (`GNU AGPL-3.0-only`)

- **Titular y Autor:** Juan David Cortés Vaca
- **Soporte Oficial y Contacto:** [juacortesva@unal.edu.co](mailto:juacortesva@unal.edu.co)
- **Repositorio Oficial:** [https://github.com/juacortesva/suprapdf-studio-releases](https://github.com/juacortesva/suprapdf-studio-releases)
- **Licencia:** Software libre distribuido bajo **GNU Affero General Public License v3.0 (`GNU AGPL-3.0-only`)**. Consulte [`LICENSE`](LICENSE) para el texto oficial completo y [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) para el inventario de componentes de terceros.
- **Privacidad y Seguridad:** Consulte [`PRIVACY.md`](PRIVACY.md), [`SECURITY.md`](SECURITY.md) y los avisos localizados en [`docs/legal/`](docs/legal/).
- **Documentación Técnica y Contribución:** Consulte [`docs/CODE_STYLE.md`](docs/CODE_STYLE.md), [`docs/architecture/`](docs/architecture/c4_model.md), [`docs/adr/README.md`](docs/adr/README.md) y [`CONTRIBUTING.md`](CONTRIBUTING.md).

---

<p align="center">
  <sub>Para especificaciones técnicas, estándar de código y arquitectura viva, consulte <a href="docs/CODE_STYLE.md"><code>docs/CODE_STYLE.md</code></a> y <a href="docs/architecture/c4_model.md"><code>docs/architecture/</code></a>.</sub>
</p>
