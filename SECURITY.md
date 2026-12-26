# Política de Seguridad y Protocolo Criptográfico — SupraPDF Studio

**Versión:** 1.1.2 Onyx  
**Licencia:** GNU AGPL-3.0-only  
**Estado:** Activa  
**Equipo de Respuesta:** SupraPDF Studio Security Team  
**Contacto Seguro:** juacortesva@unal.edu.co  

---

## 1. Alcance y Arquitectura de Seguridad

La aplicación de escritorio **SupraPDF Studio** (`SupraPDF_Studio.exe`) es una suite de manipulación de documentos diseñada con una superficie de ataque mínima gracias a su arquitectura **100% desconectada (Zero-Attack Surface from Cloud)**. Al no exponer puertos de red, endpoints HTTP/REST ni servicios remotos en tiempo de ejecución, los vectores de explotación tradicionales por inyección de paquetes, secuestro de sesión (MITM) o denegación de servicio distribuido (DDoS) quedan inherentemente neutralizados.

> **Transparencia del instalador:** Mientras que `SupraPDF_Studio.exe` no realiza ninguna llamada de red en tiempo de ejecución, el instalador de Windows (`SupraPDF_Studio_Setup_v1.1.2_Onyx.exe`) envía una única petición HTTPS asíncrona y anónima (`installer_completed`) al finalizar la instalación únicamente para contabilizar instalaciones, sin datos personales ni bloqueo en entornos sin red (ver [`PRIVACY.md`](PRIVACY.md)).

La postura de seguridad del software se centra en:
1. Resistencia al procesamiento de archivos PDF maliciosos o malformados (parsing nativo con `pikepdf`/`qpdf` y `PyMuPDF`).
2. Implementación estricta de estándares criptográficos PDF para protección de documentos en reposo.
3. Tratamiento seguro de claves y contraseñas en memoria volátil.

---

## 2. Tratamiento Criptográfico Local

### 2.1. Cifrado y Descifrado con AES-256
- **Estándar:** Se implementa cifrado simétrico conforme a la especificación estándar PDF ISO 32000-1 (ExtensionLevel 3) e ISO 32000-2, utilizando **AES-256 (Advanced Encryption Standard con longitud de clave de 256 bits)**.
- **Bibliotecas Verificadas:** El cifrado, descifrado y control de permisos documentales se realiza a través de primitivas C++ auditadas en `pikepdf 10.17.0` (respaldado por `qpdf 12.4.2` con el backend criptográfico `QPDFCrypto_openssl` enlazado estáticamente a `OpenSSL 3.6.0` en Windows) y `PyMuPDF 1.28.2`. *(SupraPDF Studio v1.1.2 Onyx no depende ni empaqueta `pycryptodome` ni `cryptography`.)*
- **Niveles de Permisos Granulares:** Se soportan contraseñas de usuario (apertura del documento) y contraseñas de propietario (restricción de impresión, copiado de contenido, extracción de formularios y anotación).

### 2.2. Gestión de Secretos en Memoria Volátil
- Las contraseñas introducidas por el usuario no se persisten en disco ni en archivos de configuración ni en bases de datos de historial (`history.db`).
- Las credenciales se gestionan únicamente en estructuras volátiles de corta duración durante el ciclo de vida de la tarea criptográfica en curso (`PDFWorker`) y son recolectadas una vez finalizado el cifrado/descifrado.

### 2.3. Saneamiento Forense y Rescate XRef
- Para mitigar vulnerabilidades derivadas de corrupción de árboles de objetos o inyecciones de payloads ocultos en streams no referenciados, el motor `core/pdf_repair.py` reconstruye la tabla de referencias cruzadas (XRef) y purga streams huérfanos o corruptos antes de devolver el archivo al usuario.

---

## 3. Protocolo de Divulgación Responsable (Coordinated Vulnerability Disclosure)

SupraPDF Studio se compromete con la comunidad de investigadores de seguridad y la protección de los usuarios. Si identifica una vulnerabilidad de seguridad en la aplicación:

### 3.1. Procedimiento de Reporte
1. **No abra un issue público en GitHub** para informar sobre vulnerabilidades de seguridad críticas o exploits potenciales.
2. Envíe un reporte detallado por correo electrónico a:  
   **`juacortesva@unal.edu.co`**
3. Incluya en su comunicación:
   - Descripción detallada de la vulnerabilidad o falla de seguridad.
   - Pasos reproducibles o prueba de concepto (PoC) mínima sin código destructivo.
   - Versión de SupraPDF Studio y versión de Windows evaluada.
   - Impacto estimado (ej: evasión de contraseña, corrupción de memoria en parsing).

### 3.2. Compromiso de Respuesta y Tiempos
- **Recepción y Acuse de Recibo:** En un plazo máximo de 48 horas hábiles.
- **Evaluación y Reproducción Inicial:** En un plazo máximo de 5 días hábiles.
- **Publicación de Corrección (Patch):** Se coordinará un plazo de divulgación responsable (habitualmente entre 30 y 60 días) para desarrollar la mitigación y liberar la actualización antes de la publicación técnica pública.

---

## 4. Versiones Soportadas para Parches de Seguridad

| Versión | Nombre Clave | Estado de Soporte | Nivel de Mantenimiento |
| :--- | :--- | :--- | :--- |
| **1.1.2** | **Onyx** | **Soportada (Actual)** | Parches críticos y mitigaciones activas |
| 1.1.1 | Onyx | Retirada | Actualizar a 1.1.2 |
| 1.1.0 | Onyx | Retirada | Actualizar a 1.1.2 |
| 1.0.3 | Verdant | Retirada | Actualizar a 1.1.2 |
| 1.0.2 | Verdant | Retirada | Actualizar a 1.1.2 |
| 1.0.1 | Verdant | Retirada | Actualizar a 1.1.2 |
| 1.0.0 | Verdant | Retirada | Actualizar a 1.1.2 |
| < 1.0.0 | Legacy | Obsoleta | Sin soporte |
