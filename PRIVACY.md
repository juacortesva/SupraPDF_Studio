# Declaración de Privacidad y Soberanía Local — SupraPDF Studio

**Versión:** 1.0.2 Verdant  
**Estado:** Activa y Vigente  
**Entidad Responsable:** SupraPDF Studio Core Team  
**Canal de Contacto:** juacortesva@unal.edu.co  

---

## 1. Compromiso Fundamental de Privacidad: 100% Offline (Zero-Telemetry)

SupraPDF Studio ha sido concebido, estructurado y programado bajo el principio inquebrantable de **Privacidad por Diseño y por Defecto (Privacy by Design and by Default)**. A diferencia de las suites PDF tradicionales basadas en la web o servicios SaaS con procesamiento en la nube, SupraPDF Studio opera como un entorno de ejecución **estrictamente aislado (Air-Gapped)**.

### 1.1. Inexistencia de Transmisión Saliente
- **Cero Telemetría:** La aplicación no incluye ningún código, librería ni hook destinado a la recopilación de telemetría, métricas de rendimiento, hábitos de navegación, eventos de clic o identificadores únicos de hardware.
- **Sin Conexiones a la Nube:** SupraPDF Studio no establece conexiones salientes de red HTTP, HTTPS, WebSockets ni sockets TCP/UDP directos. Ninguna de sus funciones requiere acceso a Internet para operar.
- **Cero Exfiltración Documental (Zero-Exfiltration Guarantee):** Ningún archivo cargado, manipulado, generado, convertido o firmado en la aplicación es transmitido jamás fuera del entorno físico de su máquina local.

---

## 2. Tratamiento de Documentos y Memoria Volátil

### 2.1. Procesamiento en Espacio de Usuario Local
- Todo el procesamiento de parsing, renderizado, renderizado C++ con `PyMuPDF` (`fitz`), reestructuración de árboles de objetos mediante `pikepdf`, foliado tipográfico y compresión ocurre en la memoria RAM volátil del equipo del usuario y en el espacio de usuario local asignado por el sistema operativo.
- Al cerrar el proceso de SupraPDF Studio o al limpiar las colas de trabajo, la memoria RAM asociada a los buffers de documentos se libera inmediatamente mediante los recolectores de basura de Python y los destructores C++ nativos subyacentes.

### 2.2. Inteligencia Artificial y NLU 100% Desconectados
- Los módulos de Asistente IA, análisis de intención heurística (NLU) y traducción de textos operan de forma estrictamente local mediante modelos neuronales embebidos y parseadores sintácticos locales.
- Ninguna instrucción de usuario, prompt, contenido de documento o texto traducido se envía a servidores de OpenAI, Google, Microsoft, Anthropic ni a ninguna API de terceros.

---

## 3. Persistencia de Datos y Auditoría Local

SupraPDF Studio únicamente almacena información en el almacenamiento persistente del usuario bajo su total supervisión y control:

1. **Configuración de Preferencias (`config/user_settings.json` o `%APPDATA%/SupraPDF_Studio/config/`):**
   - Almacena exclusivamente el tema visual seleccionado (Oscuro/Claro/Sistema), el idioma de interfaz preferido y la ruta de descarga predeterminada.
2. **Historial de Auditoría Local (`%APPDATA%/SupraPDF_Studio/history.db`):**
   - Una base de datos SQLite local que registra las operaciones ejecutadas para conveniencia del usuario (nombre de archivo, herramienta empleada, timestamp, estado).
   - Esta base de datos es 100% local, no cifrada para acceso transparente del usuario, y puede ser purgada en cualquier instante desde el panel de Historial o eliminando el archivo manualmente.

---

## 4. Derechos del Usuario y Soberanía Documental

- **Propiedad Exclusiva:** Los derechos de autor, secretos comerciales, marcas y contenidos contenidos en los documentos procesados pertenecen con exclusividad inalienable al Usuario. SupraPDF Studio no ostenta, retiene ni reclama derecho alguno sobre dichos activos.
- **Auditoría Transparente:** El usuario o su equipo de seguridad corporativo pueden monitorear el comportamiento del proceso `SupraPDF_Studio.exe` mediante utilidades del sistema (como Wireshark, Sysinternals TCPView, Process Monitor o Windows Defender Firewall) para verificar la ausencia absoluta de tráfico de red.

---

## 5. Contacto y Consultas de Cumplimiento

Si tiene preguntas sobre las garantías de privacidad de SupraPDF Studio o requiere certificaciones de cumplimiento de soberanía de datos (GDPR, HIPAA, ISO 27001):

- **Contacto Oficial y Soporte:** `juacortesva@unal.edu.co`
- **Sitio Web Oficial:** `https://suprapdf-studio-web.juacortesva.workers.dev/`
- **Repositorio Oficial:** `https://github.com/juacortesva/suprapdf-studio-releases`
