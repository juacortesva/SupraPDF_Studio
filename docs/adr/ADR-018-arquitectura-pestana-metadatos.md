# ADR-018: Arquitectura de la Pestaña Dedicada de Metadatos PDF e Inspección Forense

**Estado:** Aceptado *(Superado parcialmente por [ADR-023](ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md) en lo relativo a referencias a EULA propietaria)*  
**Fecha:** 2026-10-25  
**Decisión Atómica Asociada:** `DEC-011`  
**Resolución:** Alternativa A (pikepdf QPDF nativo para XMP, sanitización profunda y lectura rápida de UI en PyMuPDF)  
**Requisitos Vinculados:** `F18` (Pestaña de Metadatos), `TEC01` (Separación Capas), `REL03` (Seguridad/Privacidad)  
**Autor:** Especialista en Criptografía, Metadatos Documentales y UX  

---

### Contexto y Problema
En SupraPDF Studio v1.0.3, la visualización de metadatos está restringida a una función oculta de inspección por texto en el Asistente IA (`COPYPASTE_INSPECTOR` en [core/nlu_engine.py](file:///c:/Projects/SupraPDF_Studio/core/nlu_engine.py#L300-L400)). No existe un módulo gráfico interactivo en la barra lateral donde el usuario pueda revisar de forma clara los metadatos estándar (Título, Autor, Asunto, Palabras Clave, Fechas, Software Productor), editar campos para corregir títulos erróneos, auditar metadatos forenses técnicos (versión de especificación PDF, cajas de corte MediaBox/CropBox, permisos de cifrado, listado de fuentes incrustadas, flujos XML/XMP estructurados) y ejecutar una **sanitización o limpieza rápida en 1 clic** antes de compartir el documento para prevenir fugas de información personal corporativa.

---

### Alternativas Evaluadas

#### Alternativa A: Servicio Forense Basado en `pikepdf` (QPDF C++) + `QTableView` / Modelo de Árbol XMP
1. **Descripción técnica:** Desarrollo de `core/metadata_service.py` utilizando `pikepdf` para interactuar directamente con el diccionario de información `/Info` y el árbol de metadatos XML avanzado `/Root /Metadata` (especificación XMP de Adobe). La capa de interfaz en `ui/panels/metadata_panel.py` implementa un diseño dividido en dos secciones: (1) Formulario editable para metadatos estándar (Título, Autor, etc.) y botón de acción rápida *"Sanitizar Metadatos (Remover Datos Personales)"*; (2) Panel de pestañas técnicas con tabla de diagnóstico forense (`QTableView` con `QAbstractTableModel`) listando fuentes, cajas de página, cifrado, y un visor colapsable en árbol (`QTreeView`) para inspección de esquemas XMP sin procesar.
2. **Cómo funcionaría en la app:** `MetadataPanel` se añade al `QStackedWidget` y a la barra lateral de navegación con su icono qtawesome propio. Al soltar o seleccionar un PDF, se extraen instantáneamente tanto el diccionario clásico como los flujos XMP en paralelo, distinguiendo claramente en la interfaz entre **metadatos explícitos**, **metadatos ausentes** y **diagnósticos calculados** (ej. presencia de texto invisible o versiones mixtas).
3. **Ventajas:** Máximo rigor forense; `pikepdf` sincroniza automáticamente los cambios entre el diccionario `/Info` y los esquemas XMP (evitando inconsistencias que lectores como Adobe o Chrome muestran cuando ambos flujos discrepan); la sanitización es 100% destructiva y segura a nivel de objetos de bajo nivel; cero dependencias nuevas (usa `pikepdf` ya en el proyecto).
4. **Desventajas:** La manipulación de árboles XMP crudos requiere validar esquemas XML para evitar inyecciones de sintaxis no válida al guardar.
5. **Coste y esfuerzo:** Medio (M). La API de metadatos de pikepdf (`doc.open_metadata()`) es muy expresiva.
6. **Impacto en arquitectura:** Limpio. Desacopla la lógica forense en un servicio reutilizable también por el Asistente IA (`TOOL-17` y `TOOL-18`).
7. **Dependencias y licencias:** `pikepdf` (MPL-2.0).
8. **Rendimiento:** Ultrarrápido: la extracción de metadatos toma < 10 ms por archivo sin requerir rasterizar ninguna página.
9. **Impacto UX:** Muy valorado por abogados, peritos informáticos, auditores y funcionarios públicos que exigen certificar o limpiar la procedencia de un PDF.
10. **Efecto en instalador:** Cero MiB adicionales.
11. **Privacidad y Offline:** 100% Offline y orientado específicamente a proteger la privacidad del usuario.
12. **Riesgos y regresión:** Advertir claramente al usuario que sanitizar metadatos en un PDF firmado digitalmente romperá la validez de la firma criptográfica existente.
13. **Mantenibilidad:** Alta. QPDF gestiona la especificación ISO 32000 internamente.
14. **Pruebas necesarias:** Pruebas unitarias de lectura, edición y sanitización de documentos con metadatos XMP complejos (Dublin Core, Photoshop, Rights).
15. **Documentación a actualizar:** Especificación técnica del panel de metadatos y guía de seguridad de datos.
16. **Viabilidad v1.1.0:** Inmediata y altamente deseable.

#### Alternativa B: Editor de Metadatos Básico Exclusivo con `PyMuPDF` (`doc.metadata`)
1. **Descripción técnica:** Utilizar exclusivamente el diccionario `doc.metadata` de PyMuPDF para leer y asignar los campos estándar (`title`, `author`, `subject`, `keywords`, `creator`, `producer`).
2. **Cómo funcionaría en la app:** Formulario simple con 6 campos de texto que se sobrescriben con `doc.set_metadata()`.
3. **Ventajas:** Implementación muy simple y rápida (~150 líneas de código).
4. **Desventajas:** `PyMuPDF` maneja de forma limitada los flujos XMP personalizados y no sincroniza fielmente extensiones complejas; no proporciona visores de diagnóstico forense profundo ni auditoría de fuentes a nivel de objeto; si un documento contiene metadatos XMP disociados del diccionario `/Info`, PyMuPDF puede ignorarlos dejando información sensible oculta en el archivo final.
5. **Coste y esfuerzo:** Bajo (S).
6. **Impacto en arquitectura:** Mínimo.
7. **Dependencias y licencias:** `PyMuPDF`.
8. **Rendimiento:** Rápido.
9. **Impacto UX:** Básico; no satisface las expectativas de una suite "Studio" empresarial.
10. **Efecto en instalador:** Cero MiB.
11. **Privacidad y Offline:** 100% Offline pero con riesgo de retención de flujos XMP ocultos.
12. **Riesgos y regresión:** Fugas inadvertidas de metadatos en flujos secundarios.
13. **Mantenibilidad:** Media.
14. **Pruebas necesarias:** Verificación de campos clásicos.
15. **Documentación a actualizar:** Guía básica de edición de metadatos.
16. **Viabilidad v1.1.0:** Insuficiente para el alcance propuesto.

#### Alternativa C: Componente Externo de Terceros Embebido (ExifTool CLI Wrapper)
1. **Descripción técnica:** Empaquetar el ejecutable de Windows `exiftool.exe` de Phil Harvey y ejecutarlo mediante subprocesos para volcar y escribir etiquetas de metadatos en formato JSON.
2. **Cómo funcionaría en la app:** La app llama a `exiftool -json` en segundo plano para leer y aplicar cambios.
3. **Ventajas:** Soporte exhaustivo para absolutamente cualquier tipo de metadato existente en cualquier formato.
4. **Desventajas:** Requiere empaquetar un binario ejecutable externo de Perl compilado (+15 MiB); tiempo de ejecución lento debido a creación de procesos de SO; problemas de permisos y bloqueos antivirus comunes con ExifTool en Windows 11.
5. **Coste y esfuerzo:** Medio (M).
6. **Impacto en arquitectura:** Negativo (introduce binarios ajenos teniendo ya pikepdf).
7. **Dependencias y licencias:** ExifTool (GPL / Artistic License). Posibles conflictos con la EULA propietaria de la suite.
8. **Rendimiento:** Lento comparado con llamadas C++ directas en memoria.
9. **Impacto UX:** Retardos perceptibles al cargar metadatos.
10. **Efecto en instalador:** Añade ~15 MiB al instalador.
11. **Privacidad y Offline:** Offline.
12. **Riesgos y regresión:** Falsos positivos de Windows Defender sobre binarios de Perl empaquetados.
13. **Mantenibilidad:** Baja.
14. **Pruebas necesarias:** Pruebas de ejecución de subprocesos y parsing JSON.
15. **Documentación a actualizar:** Especificación de licencias de ExifTool.
16. **Viabilidad v1.1.0:** Descartada.

---

### Tabla Comparativa Multicriterio

| Criterio de Evaluación | Alternativa A (`pikepdf` QPDF + XMP Nativo) | Alternativa B (`PyMuPDF` Básico) | Alternativa C (Wrapper ExifTool CLI) |
| :--- | :---: | :---: | :---: |
| **Profundidad de Diagnóstico Forense** | **Muy Alta (/Info + XMP + Fonts)** | Baja (Solo 6 campos básicos) | Extrema |
| **Garantía de Sanitización Total** | **100% (Purga XMP y Diccionario)** | Parcial (Riesgo XMP residual) | 100% |
| **Sincronización Info <-> XMP** | **Automática Bidireccional** | No garantizada | Manual |
| **Velocidad de Lectura / Escritura** | **Instantánea (< 10 ms)** | Instantánea | Lenta (~350 ms por subproceso) |
| **Dependencias y Licencias** | **MPL-2.0 (Ya instalada)** | AGPLv3 (Ya instalada) | GPL (Riesgo legal distribución) |
| **Peso Añadido al Instalador** | **0 MiB** | 0 MiB | +15 MiB |

---

### Decisión Adoptada y Dictamen Técnico
**Decisión Aprobada:** **Alternativa A (pikepdf QPDF nativo para XMP, sanitización profunda y lectura rápida de UI en PyMuPDF)**.  
*Justificación:* Utiliza pikepdf / QPDF para inspección forense de bajo nivel, manipulación y sanitización profunda de paquetes XMP sin recodificación destructiva, combinada con PyMuPDF para lecturas instantáneas en UI, garantizando 0 MiB adicionales y cumplimiento forense estricto.

*Estado de la Decisión: Aceptado.*
