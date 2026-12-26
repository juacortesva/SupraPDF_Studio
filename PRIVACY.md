# Declaración de Privacidad y Soberanía Local — SupraPDF Studio

**Versión:** 1.1.2 Onyx  
**Licencia:** GNU AGPL-3.0-only  
**Estado:** Activa y Vigente  
**Titular y Autor:** Juan David Cortés Vaca  
**Canal de Contacto:** juacortesva@unal.edu.co  

---

## 1. Compromiso Fundamental de Privacidad: Aplicación 100% Offline (Zero-Telemetry)

La aplicación de escritorio **SupraPDF Studio** (`SupraPDF_Studio.exe`) ha sido concebida, estructurada y programada bajo el principio de **Privacidad por Diseño y por Defecto (Privacy by Design and by Default)**. A diferencia de las suites PDF basadas en la web o servicios SaaS con procesamiento en la nube, **SupraPDF Studio opera 100% offline y nunca envía tus documentos ni telemetría de uso**.

### 1.1. Inexistencia de Transmisión Saliente en la Aplicación
- **Cero Telemetría en Tiempo de Ejecución:** `SupraPDF_Studio.exe` no incluye código, librerías ni hooks destinados a la recopilación de telemetría de uso, métricas de rendimiento, hábitos de navegación, eventos de clic o identificadores de hardware.
- **Sin Conexiones a la Nube:** La aplicación no establece conexiones salientes de red HTTP, HTTPS, WebSockets ni sockets TCP/UDP para sus herramientas. Ninguna función documental requiere acceso a Internet para operar (las únicas aperturas de enlaces externos ocurren únicamente cuando el usuario hace clic voluntariamente en botones de GitHub o del sitio web oficial).
- **Cero Exfiltración Documental (Zero-Exfiltration Guarantee):** Ningún archivo cargado, manipulado, generado, convertido, reconocido por OCR o firmado en la aplicación es transmitido jamás fuera del equipo local.

---

## 2. Transparencia del Instalador de Windows (Ping Anónimo Único de Instalación)

Para mantener transparencia total sobre el comportamiento de red de todo el ciclo de distribución, se distingue explícitamente entre la **aplicación instalada** y el **instalador de Windows**:

- **Aplicación (`SupraPDF_Studio.exe`):** Funciona **100% offline** y **nunca** envía documentos ni telemetría de uso.
- **Instalador de Windows (`SupraPDF_Studio_Setup_v1.1.2_Onyx.exe`):** Al completar la fase de instalación (`ssPostInstall`), el instalador envía **un único evento HTTP anónimo (`installer_completed`)** mediante **Google Analytics 4 Measurement Protocol**, **únicamente para contabilizar instalaciones** (incluyendo instalaciones silenciosas como WinGet).
- **Qué datos exactos se envían en el payload JSON:**
  - `client_id`: un UUID v4 aleatorio efímero generado en el momento y descartado inmediatamente (nunca se almacena ni se vincula al equipo).
  - `name`: `"installer_completed"`.
  - `params`: `app_version` (`"1.1.2"`), `app_codename` (`"Onyx"`), `os_platform` (`"Windows"`).
- **Qué NO se envía:** No se recopilan ni transmiten nombres de usuario, correos electrónicos, nombres de equipo, identificadores de hardware, rutas locales, documentos ni métricas de uso posterior.
- **Comportamiento offline y no bloqueante:** La petición es asíncrona con timeout máximo de 1.5 segundos y falla de forma completamente silenciosa; si instalas sin conexión a Internet o tras un firewall corporativo, la instalación concluye normalmente sin errores ni reintentos.

---

## 3. Tratamiento de Documentos y Memoria Volátil

### 3.1. Procesamiento en Espacio de Usuario Local
- Todo el procesamiento documental mediante `PyMuPDF` (`fitz`), `pikepdf` (`qpdf`), `Pillow`, `img2pdf`, `pdf2docx`, `opencv-python-headless` y el motor OCR nativo de Windows (`Windows.Media.Ocr` vía `winsdk`) ocurre exclusivamente en la memoria RAM volátil y el almacenamiento local del usuario.
- Al cerrar `SupraPDF_Studio.exe` o limpiar las colas de trabajo, la memoria RAM asociada a los buffers de documentos se libera inmediatamente.

### 3.2. Asistente IA y NLU 100% Desconectados
- Los módulos de Asistente IA y análisis de intención heurística (NLU) operan de forma estrictamente local en CPU.
- Ninguna instrucción de usuario, prompt ni contenido de documento se envía a APIs externas de inteligencia artificial.

---

## 4. Persistencia de Datos y Auditoría Local

SupraPDF Studio únicamente almacena información localmente bajo el control del usuario:

1. **Configuración de Preferencias (`config/user_settings.json` o `%APPDATA%/SupraPDF_Studio/config/`):**
   - Almacena únicamente preferencias locales como el tema visual (Oscuro/Claro/Sistema), el idioma de interfaz y la carpeta de salida predeterminada.
2. **Historial de Auditoría y Conversaciones Locales (`%APPDATA%\SupraPDF_Studio\history.db`):**
   - Base de datos SQLite 100% local que almacena el historial de operaciones y, en tablas dedicadas con índice FTS5 (`ADR-015`), las conversaciones locales del Asistente IA para conveniencia del usuario; puede eliminarse en cualquier momento.

---

## 5. Derechos del Usuario, Código Abierto y Soberanía Documental

- **Propiedad Exclusiva:** Los derechos de autor, secretos comerciales y contenidos de los documentos procesados pertenecen exclusivamente al usuario.
- **Auditoría Abierta (GNU AGPL-3.0):** SupraPDF Studio es software libre bajo **GNU AGPL-3.0-only** (`LICENSE`), por lo que cualquier usuario o equipo de seguridad puede inspeccionar el código fuente y auditar `SupraPDF_Studio.exe` con herramientas como Wireshark, TCPView o Windows Defender Firewall.

---

## 6. Contacto y Consultas de Cumplimiento

- **Contacto Oficial y Soporte:** `juacortesva@unal.edu.co`
- **Sitio Web Oficial:** `https://suprapdf.studio`
- **Repositorio Oficial:** `https://github.com/juacortesva/suprapdf-studio-releases`
