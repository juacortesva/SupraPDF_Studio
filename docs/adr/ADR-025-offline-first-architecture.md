# ADR-025: Arquitectura 100% Offline (Air-Gapped) y Soberanía Local de Datos

> **Nota de trazabilidad:** Renumerado desde `ADR-001` a `ADR-025` durante la normalización documental de `v1.1.2 Onyx` para resolver colisión de numeración (ver [`README.md`](README.md)).

**Estado:** Aceptado  
**Fecha:** Octubre 2026  
**Autor:** SupraPDF Studio Core Team (`juacortesva@unal.edu.co`)  
**Contexto Técnico:** Arquitectura General de SupraPDF Studio  

---

## Contexto

El mercado de software para manipulación y gestión de archivos PDF está saturado de herramientas web tipo SaaS (Smallpdf, iLovePDF, Adobe Acrobat Web) y utilidades de escritorio que envían los documentos de los usuarios a servidores externos para su procesamiento o recopilan telemetría intensiva de uso y comportamiento.

En entornos corporativos, departamentos jurídicos, entidades financieras, organismos de defensa y usuarios particulares conscientes de la privacidad, subir documentos que contengan contratos, estados contables, historiales médicos o secretos comerciales a nubes de terceros constituye una infracción crítica de marcos regulatorios internacionales (GDPR, HIPAA, CCPA, directivas de soberanía de datos y secreto profesional).

Se requería definir el modelo de despliegue y topología de red para SupraPDF Studio: ¿debe tener un backend complementario en la nube o ser una solución estrictamente aislada (Air-Gapped)?

---

## Decisión

Hemos decidido que **SupraPDF Studio operará bajo una arquitectura estrictamente 100% Desconectada (Offline-First / Zero-Telemetry Guarantee)**:

1. **Aislamiento Total de Red:**
   - La aplicación no abrirá sockets de red salientes, no realizará peticiones HTTP/HTTPS, ni dependerá de microservicios o APIs de terceros para ninguna de sus funciones principales ni complementarias.
2. **Procesamiento Nativo Local en C++:**
   - Todo el trabajo de análisis, renderizado, fusión, división, compresión, cifrado, foliado, reparación y conversión se ejecuta de forma local mediante librerías de alto rendimiento en C++ vinculadas a Python (`PyMuPDF`/`fitz` y `pikepdf`/`qpdf`).
3. **Persistencia Local y Controlable:**
   - La persistencia de auditoría e historial se confina a una base de datos SQLite local (`%APPDATA%/SupraPDF_Studio/history.db`), accesible y purgante por el usuario en cualquier momento.
4. **Cero Telemetría:**
   - Queda terminantemente vetada la inclusión de SDKs de analítica (Google Analytics, Sentry, Mixpanel, etc.). La retroalimentación es 100% voluntaria mediante enlaces de navegación externa controlados por el usuario.

---

## Consecuencias

### Positivas
- **Inmunidad Regulatoria y Privacidad Absoluta:** Cumplimiento automático con regulaciones de privacidad de datos (GDPR, HIPAA) al no existir transferencia transfronteriza ni almacenamiento externo.
- **Latencia Cero de Red:** Las operaciones no dependen del ancho de banda de subida o bajada, procesando archivos pesados a velocidades nativas de disco y bus PCIe (hasta gigabytes por segundo).
- **Cero Costes de Infraestructura Recurrente:** No existen gastos de hosting, bases de datos remotas ni servidores cloud para el mantenimiento de la aplicación.
- **Operación Continua en Entornos Críticos:** Funciona perfectamente en instalaciones industriales, buques, aeronaves o recintos de alta seguridad sin acceso a Internet.

### Desafíos y Mitigaciones
- **Tamaño del Instalador:** Al embeber todos los motores, binarios C++ y recursos en el instalador local, el paquete resultante ronda los ~103 MB.
  - *Mitigación:* Se utiliza compresión sólida avanzada `lzma2/ultra64` en Inno Setup para minimizar la huella de descarga.
- **Actualizaciones Manuales:** Sin un servicio de autoupdate intrusivo, el usuario debe descargar nuevas versiones deliberadamente.
  - *Mitigación:* Se proveen avisos limpios no intrusivos en el diálogo Acerca de y canal formal de versiones en GitHub.
