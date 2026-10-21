# ADR 001: Arquitectura 100% Local y Desconectada (Offline-First)

## Estado
**Aceptado** — Implementado en SupraPDF Studio v1.0.0 "Verdant"

## Contexto
El procesamiento corporativo de documentos en formato PDF involucra frecuentemente información sensible sujeta a secreto profesional, propiedad intelectual, datos financieros y normativas de privacidad de datos (como GDPR, HIPAA y leyes locales de protección de datos personales). 

La proliferación de herramientas de procesamiento de PDF basadas en SaaS o nubes públicas presenta vectores críticos de riesgo:
1. **Fuga de Información Confidencial (Data Exfiltration):** El envío de documentos a servidores de terceros para operaciones básicas (unir, comprimir, firmar, convertir o censurar) expone el contenido a interceptaciones, accesos no autorizados o retención indebida en servidores externos.
2. **Latencia y Dependencia de Conectividad:** La carga y descarga de archivos de gran volumen satura el ancho de banda y detiene el flujo operativo cuando no hay conexión de red disponible o en entornos aislados (air-gapped).
3. **Costos Recurrentes e Incertidumbre Operativa:** Suscripciones recurrentes por volumen de páginas o llamadas a API de nubes públicas.

## Decisión de Arquitectura
Implementar una arquitectura **100% Desconectada (Offline-First)** y soberana en el endpoint del usuario:
- **Cero Telemetría y Cero Conexiones de Red:** La aplicación no incluye sockets salientes, analizadores de tráfico web ni llamadas a APIs de inferencia en la nube.
- **Motores Nativos Compilados en C++:** Las operaciones de lectura, renderizado y reconstrucción de árboles de objetos PDF se ejecutan a nivel de hardware local a través de PyMuPDF (MuPDF en C) y pikepdf (QPDF en C++).
- **Procesamiento de Lenguaje Natural en Endpoint:** El asistente conversacional (NLU) opera exclusivamente mediante coincidencia léxica determinista, patrones regex y gramáticas locales sin transferir texto fuera de la memoria RAM del proceso.
- **Persistencia Aislada:** La base de datos de auditoría e historial se almacena en una base SQLite local en el directorio de usuario (`%APPDATA%/SupraPDF_Studio/history.db`), cifrada y controlada por el propio sistema operativo.

## Consecuencias

### Positivas
- **Soberanía y Seguridad Absoluta:** Cero riesgo de fuga de datos o filtraciones en la nube; apto para despliegues en infraestructura crítica, entornos militares, legales, financieros y gubernamentales (Air-Gapped).
- **Rendimiento Ultrarrápido:** Latencia de red igual a 0 ms; manipulación de documentos de cientos de páginas en fracciones de segundo.
- **Independencia Operativa:** Funcionamiento continuo sin importar el estado de la red o restricciones corporativas de firewall.
- **Cumplimiento Normativo Inmediato:** Simplificación extrema en auditorías de seguridad al no existir transferencia de datos a terceros.

### Desafíos Mitigados
- **Empaquetado y Distribución:** Requiere empaquetar todas las dependencias estáticas (Qt6, librerías compartidas de C++, diccionarios de fuentes y recursos) en un único paquete binario portable para Windows, resuelto mediante la configuración de PyInstaller con exclusión de consolas y recolección controlada de binarios.
