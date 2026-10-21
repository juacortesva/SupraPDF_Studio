# SupraPDF Studio

<p align="center">
  <img src="assets/icon.png" alt="SupraPDF Studio Logo" width="128" height="128">
</p>

<p align="center">
  <strong>Suite Empresarial de Ingeniería Documental y Manipulación PDF de Alta Fidelidad</strong><br>
  Versión Oficial 1.0.1 Verdant • 100% Offline • Cero Fuga de Datos (Zero-Telemetry) • Motor C++ Nativo • Windows JumpList
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Version-1.0.1%20Verdant-22C55E?style=for-the-badge&logo=git&logoColor=white" alt="Versión 1.0.1 Verdant">
  <img src="https://img.shields.io/badge/Build-Passing-22C55E?style=for-the-badge&logo=github-actions&logoColor=white" alt="Build Passing">
  <img src="https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011%20x64-0078D4?style=for-the-badge&logo=windows&logoColor=white" alt="Platform Windows x64">
  <img src="https://img.shields.io/badge/Privacy-100%25%20Offline%20Air--Gapped-22C55E?style=for-the-badge&logo=shield&logoColor=white" alt="100% Offline Air-Gapped">
  <img src="https://img.shields.io/badge/License-Proprietary%20%2F%20EULA-6366F1?style=for-the-badge" alt="Licencia Propietaria">
</p>

---

## 1. Visión General y Propuesta de Valor

**SupraPDF Studio** (Nombre clave: **Verdant**) es una plataforma de escritorio de grado profesional diseñada para firmas legales, instituciones bancarias, dependencias gubernamentales, corporaciones y profesionales exigentes que requieren manipular, proteger y convertir documentos confidenciales con **máxima soberanía de datos**.

### Comparativa: Soberanía Local vs. Suites Web Comerciales

| Dimensión Crítica | Suites Web Comerciales (SaaS / Cloud) | SupraPDF Studio (v1.0.1 Verdant) |
| :--- | :--- | :--- |
| **Exfiltración de Archivos** | Los documentos viajan por internet a servidores remotos. | **Cero exfiltración:** Los archivos jamás abandonan la RAM/disco local. |
| **Cumplimiento Regulatorio** | Riesgo de infracción en GDPR, HIPAA, Secreto Profesional. | **Cumplimiento nativo:** Arquitectura 100% Air-Gapped verificable. |
| **Telemetría y Rastreo** | Rastrean clics, metadatos, IP y comportamiento de uso. | **Cero telemetría:** Sin llamadas de red, sin SDKs analíticos. |
| **Velocidad y Latencia** | Limitada por el ancho de banda y la cola de procesamiento web. | **Rendimiento C++ nativo:** Procesa gigabytes por segundo en bus local. |
| **Modelo Comercial** | Suscripciones mensuales costosas y límites por archivo. | **Licencia de uso perpetuo:** Sin cuotas por página ni costes por token. |
| **Disponibilidad** | Inoperable sin conexión a internet o ante caídas del servidor. | **100% Autónomo:** Funciona en aviones, servidores aislados y plantas. |

---

## 2. Requisitos del Sistema

- **Sistema Operativo:** Windows 10 (versión 1903 o superior) / Windows 11 (64-bit).
- **Procesador:** Intel Core i3 / AMD Ryzen 3 o superior (x86_64).
- **Memoria RAM:** Mínimo 4 GB (Recomendado 8 GB para manipulación de PDFs multicapa de alta resolución).
- **Almacenamiento:** 350 MB de espacio disponible en disco para instalación completa.
- **Conectividad:** **Ninguna.** No requiere conexión a Internet ni en la instalación ni en la ejecución.

---

## 3. Catálogo de Capacidades y Paridad 1:1

La versión **1.0.1 Verdant** ofrece paridad operativa simétrica 1:1 entre las herramientas clásicas de la barra lateral y los comandos de lenguaje natural del **Asistente IA**:

1. **Unir PDFs (Merge):** Fusión de múltiples pliegos con reordenamiento interactivo y preservación de marcadores.
2. **Dividir PDF (Split):** Particionado por rangos (`1-5, 8`), bloques uniformes o extracción individual de páginas.
3. **Comprimir PDF (Compress):** Optimización inteligente de streams con tres perfiles: Extrema, Equilibrada y Ligera.
4. **Seguridad y Cifrado AES-256 (Security):** Cifrado militar con contraseñas de usuario y propietario, control granular de permisos y descifrado local.
5. **Foliado y Numeración de Páginas (Page Numberer):** Estampado tipográfico de folios con 6 cuadrantes de ubicación y formatos dinámicos (`"Página {n} de {total}"`).
6. **Estampado de Marcas de Agua (Watermark Engine):** Sellos de agua rotados y transparentes con control de ángulo y opacidad.
7. **Reparación y Rescate XRef (PDF Repair):** Saneamiento de árboles de objetos rotos y rescate de documentos corruptos mediante `pikepdf`/`qpdf`.
8. **Conversión Multiformato y Markdown (Convert):** Conversión bidireccional entre PDF, Microsoft Office (Word, Excel, PowerPoint), imágenes y sintaxis Markdown (`.md`).
9. **Organizar y Rotar (Organize):** Cuadrícula visual de miniaturas para rotación horaria/antihoraria y eliminación selectiva de páginas.
10. **Asistente IA y Traductor Neuronal (AI Assistant):** Orquestación conversacional mediante NLU determinista y traducción de fragmentos 100% offline.
11. **Historial de Auditoría (History):** Registro transaccional local SQLite de todas las operaciones realizadas.
12. **Configuración del Sistema (Settings):** Gestión de rutas de descarga, plantillas de nombramiento dinámico y alternancia de temas en tiempo real.

---

## 4. Guía Rápida de Instalación y Ejecución

### Opción A: Instalador Oficial para Windows (Recomendado)
Descarga el paquete oficial desde los canales autorizados o la sección de entregables:
1. Ejecuta el instalador: `SupraPDF_Studio_Setup_v1.0.1.exe`.
2. El asistente soporta instalación sin privilegios de administrador (`PrivilegesRequired=lowest`).
3. Disfruta de la integración nativa: acceso directo en el Menú Inicio, icono en el Escritorio y menú contextual en la barra de tareas (**Windows JumpList** con accesos directos rápidos).

### Opción B: Ejecución desde Código Fuente
Para desarrolladores y auditores técnicos:
```powershell
# 1. Clonar el repositorio
git clone https://github.com/juacortesva/pdf-suite.git
cd pdf-suite

# 2. Configurar entorno virtual con Python 3.11+
python -m venv venv
.\venv\Scripts\activate

# 3. Instalar dependencias del proyecto
pip install -r requirements.txt

# 4. Iniciar SupraPDF Studio
python main.py
```

*Lanzamiento directo de paneles mediante argumentos Shell:*
```powershell
python main.py --panel=merge
python main.py --panel=compress
python main.py --panel=security
python main.py --panel=ai
```

---

## 5. Ingeniería de Software y Arquitectura

Consulte el directorio formal [`docs/`](docs/) para examinar la arquitectura del sistema:

- **[Matriz de Requisitos de Software (SRS)](docs/REQUIREMENTS.md):** Especificación completa de Requisitos Funcionales (RF-01 a RF-12) y No Funcionales (RNF-01 a RNF-08).
- **[Radiografía Técnica del Estado del Proyecto](docs/PROJECT_STATE_SCAN.md):** Auditoría viva del código (~18.800 LOC) y verificación previa a release.
- **Registros de Decisiones de Arquitectura (ADRs):**
  - [ADR-001: Arquitectura 100% Offline y Soberanía Local](docs/adr/ADR-001-offline-first-architecture.md)
  - [ADR-002: Orquestador NLU Simbólico y Determinista Local](docs/adr/ADR-002-deterministic-nlu-orchestrator.md)
  - [ADR-003: Invariante Estricto de Dominio Documental PDF](docs/adr/ADR-003-pdf-domain-invariant.md)
  - [ADR-004: Integración Nativa con Windows Shell (ctypes/Win32)](docs/adr/ADR-004-native-windows-integration.md)

---

## 6. Marco Legal y Contacto

- **Licencia:** Distribuido bajo el **Contrato de Licencia de Usuario Final (EULA)**. Consulte [`LICENSE`](LICENSE) para restricciones comerciales y protección de propiedad intelectual.
- **Declaración de Privacidad:** Consulte [`PRIVACY.md`](PRIVACY.md) para detalles sobre el aislamiento Air-Gapped y cero telemetría.
- **Seguridad Criptográfica:** Consulte [`SECURITY.md`](SECURITY.md) para el protocolo de reporte coordinado de vulnerabilidades.

**Canales Oficiales:**
- **Titular y Autor:** Juan Cortés / SupraPDF Studio Core Team
- **Contacto General:** `contact@suprapdf.studio`
- **Soporte Técnico:** `support@suprapdf.studio`
- **Seguridad:** `security@suprapdf.studio`
- **Repositorio:** [https://github.com/juacortesva/pdf-suite](https://github.com/juacortesva/pdf-suite)
