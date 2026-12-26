# ADR-027: Invariante Estricto de Dominio Documental PDF

> **Nota de trazabilidad:** Renumerado desde `ADR-003` a `ADR-027` durante la normalización documental de `v1.1.2 Onyx` para resolver colisión de numeración (ver [`README.md`](README.md)).

**Estado:** Aceptado  
**Fecha:** Octubre 2026  
**Autor:** SupraPDF Studio Core Team (`juacortesva@unal.edu.co`)  
**Contexto Técnico:** Tubería Documental y Pipeline Manager (`core/pipeline_manager.py` y `core/converter.py`)  

---

## Contexto

SupraPDF Studio soporta la ingesta y manipulación de una variedad heterogénea de formatos: documentos PDF nativos, archivos Markdown (`.md`), imágenes (`.png`, `.jpg`, `.jpeg`, `.bmp`, `.webp`) y documentos ofimáticos (`.docx`, `.xlsx`, `.pptx`).

En suites tradicionales, el manejo multiformato suele generar fragmentación de flujos de salida: los conversores devuelven múltiples tipos de archivo intermedios y el usuario debe re-importar manualmente el resultado a visores externos o herramientas secundarias.

Se requería definir una regla rectora de diseño para la orquestación de datos entre herramientas y la salida de cualquier proceso automatizado o conversacional.

---

## Decisión

Hemos adoptado el **Invariante Estricto de Dominio Documental PDF**:

1. **La Salida Canónica es Invariablemente un Documento PDF:**
   - Todo flujo de trabajo multitarea, orquestación del Asistente IA, generación de reportes o transformación documental heterogénea (`.docx`, `.pptx`, `.md`, imágenes) debe culminar **invariablemente** en la producción o actualización de un artefacto `.pdf` válido.
2. **Estandarización Tipográfica y de Página:**
   - Los documentos generados sintéticamente (como reportes, traducciones completas o conversiones de Markdown) deben adoptar una geometría estándar Carta (*Letter*, 612 $\times$ 792 puntos), márgenes simétricos de 36 puntos, encabezados sobrios con acento Verdant (`#22C55E`) y numeración en pie de página.
3. **Continuidad en Tubería (Pipeline Manager):**
   - El artefacto PDF resultante queda cargado de inmediato en el estado de la aplicación, habilitando el encadenamiento fluido hacia herramientas posteriores (ej. *Convertir .md a PDF $\rightarrow$ Foliar páginas $\rightarrow$ Cifrar con contraseña AES-256*) sin requerir guardar en disco y re-abrir manualmente.
4. **Erradicación de Metadatos Invasivos:**
   - Los archivos PDF producidos deben mantener saneados sus diccionarios de metadatos (`/Info` y `/Metadata` XMP), eliminando encabezados de depuración, rutas locales del host o marcas de agua no solicitadas.

---

## Consecuencias

### Positivas
- **Previsibilidad Arquitectónica:** Cada componente del sistema sabe con certeza matemática que la salida de cualquier módulo antecesor es un stream o archivo PDF válido bajo el estándar ISO 32000.
- **Experiencia de Usuario Unificada:** El usuario nunca lidia con formatos huérfanos o incompatibles al terminar una tarea orquestada por el Asistente IA.
- **Encadenamiento Fluido:** El módulo `PipelineManager` puede transferir sin fricción el estado de una herramienta a otra.

### Desafíos y Mitigaciones
- **Formatos de Exportación Pura:** Algunas herramientas permiten la exportación a Markdown (`pdf_to_md`) o imágenes (`pdf_to_images`).
  - *Mitigación:* Se admite la exportación selectiva como acción terminal explícita, pero en cualquier tubería conversacional multitarea o combinada, el artefacto de retorno primario se preserva siempre como documento PDF.
