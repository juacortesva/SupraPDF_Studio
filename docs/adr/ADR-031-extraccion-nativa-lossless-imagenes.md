# ADR-031: Implementación de Extracción Nativa Lossless de Imágenes

> **Nota de trazabilidad:** Renumerado desde `ADR-007` a `ADR-031` durante la normalización documental de `v1.1.2 Onyx` para resolver colisión de numeración (ver [`README.md`](README.md)).

**Estado:** Aceptado  
**Fecha:** 2026-10-27  
**Decisión Atómica Asociada:** `DEC-018` (Ampliación de capacidades en `F04` / Recursos Documentales)  
**Requisitos Vinculados:** `CAL02` (Fidelidad e Integridad de Recursos), `TEC01` (Rendimiento PyMuPDF / fitz), `UX01` (Experiencia Asistida y Desacoplada)  
**Autor:** Juan David Cortés (`juacortesva`) / Comité de Arquitectura  

---

### Contexto y Problema

Uno de los casos de uso más solicitados en auditorías técnicas, diseño gráfico y preparación documental es la recuperación de imágenes rasterizadas incrustadas dentro de archivos PDF (fotografías, logotipos, diagramas, esquemas y capturas de pantalla).

En versiones previas o en soluciones convencionales de terceros, este proceso adolece de problemas críticos:
1. **Re-renderizado destructivo (Rasterización de Página Completa):**
   Muchas herramientas no extraen la imagen original, sino que rasterizan la página PDF a una resolución arbitraria (ej. 150 o 300 DPI) y recortan áreas, lo que degrada drásticamente la fidelidad original, altera el espacio de color (CMYK/RGB) e introduce artefactos de compresión no deseados.
2. **Inversión de Espacios Monocromáticos:**
   En documentos que contienen imágenes binarias en escala de grises o monocromo con matrices de decodificación `/Decode [1 0]`, los algoritmos ingenuos invierten los colores (blanco a negro y negro a blanco), arruinando firmas o planos arquitectónicos.
3. **Bloqueo del Hilo Principal (UI Freezing):**
   Procesar documentos extensos con cientos de imágenes en el hilo principal de PySide6 congela la interfaz gráfica de usuario, impidiendo la cancelación o el seguimiento fluido del progreso.

---

### Decisión de Arquitectura

1. **Recorrido Directo de Streams Binarios XObjects vía PyMuPDF (`fitz`):**
   - El extractor nativo (`core/image_extractor.py`) analiza la estructura interna del archivo PDF a nivel de objetos de página y recursos XObject (`page.get_images()`).
   - Recupera el flujo binario puro de la imagen original (`doc.extract_image(xref)`), conservando el formato nativo original (JPEG, PNG, JPX, TIFF) sin aplicar ninguna recompresión que deteriore los píxeles (*lossless extraction*).
   - Manejo estricto de metadatos de color: verificación defensiva de `/Decode` y conversión de máscaras de transparencia asociadas (`smask`).
2. **Procesamiento Asíncrono desacoplado con `PDFWorker`:**
   - La extracción se delega a hilos secundarios con el worker canónico `PDFWorker`, emitiendo señales granulares de progreso de 0% a 100% (`progress(int)`), contadores de recursos procesados y mensajes descriptivos en tiempo real.
3. **Empaquetado Automático en Archivo ZIP y Carpeta Estructurada:**
   - El motor ofrece almacenamiento directo de las imágenes extraídas en un subdirectorio dedicado o empaquetado automático en un archivo `.zip` comprimido, con nombres de archivo deterministas basados en el número de página e índice de recurso (`img_p{page}_{index}.{ext}`).
4. **Interfaz de Usuario Dedicada (`ImageExtractorPanel`):**
   - Incorporación de un panel específico en la barra lateral con zona de soltar archivos, tabla de resultados con dimensiones en píxeles, espacio de color y tamaño en disco, además de acceso rápido para abrir la carpeta contenedora.

---

### Consecuencias

#### Positivas:
- **Calidad y Pureza de Imagen al 100%:** Extracción fidedigna de las imágenes con sus dimensiones nativas y resolución original.
- **Rendimiento Excepcional en Memoria:** Al extraer flujos binarios existentes en lugar de re-renderizar lienzos gráficos, el proceso consume una fracción mínima de CPU y finaliza en segundos.
- **Flujo de Usuario Impecable:** Barra de progreso reactiva sin bloqueos ni caídas de fotogramas en la interfaz.

#### Negativas / Mitigaciones:
- Archivos PDF con imágenes fragmentadas en mosaicos o franjas (*tiling*) se extraen como fragmentos individuales de acuerdo con su estructura interna en el PDF.
- *Mitigación:* Se informa claramente en el tooltip y la documentación técnica que la extracción refleja la arquitectura física exacta de los XObjects incrustados por el software emisor del PDF.
