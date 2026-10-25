# ADR-017: Arquitectura de Ampliación del Editor Visual, Formas Geométricas Avanzadas y Gestión de Firmas

**Estado:** Aceptado  
**Fecha:** 2026-10-25  
**Decisión Atómica Asociada:** `DEC-010`  
**Resolución:** Alternativa A (PDFGraphicsScene vectorial + SignaturePadWidget con splines Catmull-Rom y canal alfa)  
**Requisitos Vinculados:** `F04` (Encabezados/Pies), `F05` (Firmas), `F06` (Editor Visual), `F09` (Editor en Asistente), `UX01` (Responsividad)  
**Autor:** Especialista en Interfaces Gráficas Vectoriales y Experiencia de Usuario  

---

### Contexto y Problema
En SupraPDF Studio v1.0.3, el Editor Visual ([ui/panels/editor_panel.py](file:///c:/Projects/SupraPDF_Studio/ui/panels/editor_panel.py)) cuenta con una arquitectura basada en `QGraphicsView` + `QGraphicsScene` que soporta únicamente herramientas básicas de dibujo: lápiz libre, texto flotante y tres formas cerradas simples (rectángulo, círculo y línea recta). Carece de flechas indicativas (esenciales para revisión de documentos técnicos y legales), elipses libres, estrellas/polígonos, control de opacidad en el trazo, rotación con manejadores angulares y previsualización ergonómica en pantallas compactas (720p/768p).

Asimismo, en el área de firmas (Pestaña 3), solo permite cargar un archivo PNG externo en 5 posiciones fijas. No existe un pad interactivo para dibujar la rúbrica a mano alzada con suavizado de curvas, no hay almacenamiento local de firmas frecuentes, no hay supresión de fondo blanco de fotos de firmas escaneadas y no existe una advertencia clara que distinga la **rúbrica gráfica visual** de una **firma digital criptográfica (PAdES/X.509)**.

---

### Alternativas Evaluadas

#### Alternativa A: Ampliación Vectorial de `PDFGraphicsScene` con Clases Derivadas de `QGraphicsItem` + `SignaturePadWidget` Nativo
1. **Descripción técnica:** Desarrollo de elementos vectoriales enriquecidos que heredan de `QGraphicsItem` en `ui/canvas_items.py`:
   - `PDFArrowItem`: Flecha vectorial con puntas configurables (simple, doble, grosor, ángulo de saeta).
   - `PDFEllipseItem`: Elipse arbitraria con manejadores de proporción y rotación.
   - `PDFStarPolygonItem`: Figuras poliédricas y estrellas con vértices parametrizables.
   - Incorporación de un canal de opacidad flotante ($0.0 \dots 1.0$) en la paleta de dibujo y control interactivo de rotación con `QTransform`.
   - Componente `SignaturePadWidget` basado en captura de eventos de ratón/stylus con interpolación de splines Catmull-Rom para trazos ultra-suaves, algoritmo de remoción automática de fondo blanco por umbralización de luminancia en Pillow, y almacén local encriptado con DPAPI de Windows en `%APPDATA%/SupraPDF_Studio/signatures/`.
2. **Cómo funcionaría en la app:** Se integra directamente sobre el canvas existente en `editor_panel.py`, añadiendo los nuevos botones en la barra de herramientas y reorganizando la columna derecha con pestañas colapsables ergonómicas para evitar desbordamientos en 720p/768p. Al exportar, cada elemento vectorial se mapea a su primitiva correspondiente en PyMuPDF (`page.draw_line`, `draw_rect`, `draw_curve`, `draw_circle`) garantizando vectores puros de alta resolución sin aplanamiento pixelado.
3. **Ventajas:** Aprovecha y respeta la arquitectura existente de `QGraphicsView`; máxima fluidez a 60 FPS; vectores puros en el PDF final; soporte táctil y de ratón; trazado de firmas estéticamente impecable.
4. **Desventajas:** Requiere implementar la lógica matemática de transformación matricial y manejadores (*selection handles*) para rotar y escalar figuras libremente en el canvas de Qt.
5. **Coste y esfuerzo:** Medio (M). Patrón ampliamente documentado en Qt6.
6. **Impacto en arquitectura:** Mínimo. Desacopla los items del lienzo en módulos independientes (`ui/canvas_items.py`, `ui/signature_pad.py`).
7. **Dependencias y licencias:** `PySide6.QtWidgets`, `Pillow`. Cero dependencias externas.
8. **Rendimiento:** Excelente. `QGraphicsScene` está altamente optimizada con partición espacial BSP (*Binary Space Partitioning*).
9. **Impacto UX:** Transformación radical: convierte el editor en una herramienta de nivel profesional comparable con editores comerciales líderes.
10. **Efecto en instalador:** Cero MiB adicionales.
11. **Privacidad y Offline:** 100% Offline. Las firmas del usuario se guardan localmente cifradas.
12. **Riesgos y regresión:** Asegurar que las coordenadas vectoriales de exportación coincidan con el renderizado de PyMuPDF en todas las resoluciones de DPI.
13. **Mantenibilidad:** Muy alta. Código modular y testeable.
14. **Pruebas necesarias:** Pruebas de trazado de firma, persistencia de elementos exportados y verificación de no-desbordamiento en resolución 1366x768 con escala 125%.
15. **Documentación a actualizar:** SRS de edición visual, manual de firmas y advertencia legal de rúbrica gráfica vs PAdES.
16. **Viabilidad v1.1.0:** Totalmente viable y prioritaria.

#### Alternativa B: Reescritura del Lienzo sobre `QPainter` en un `QWidget` Plano Personalizado
1. **Descripción técnica:** Sustituir `QGraphicsView` por un `QWidget` personalizado que sobreescribe `paintEvent()` gestionando una lista plana de objetos geométricos y pintándolos manualmente mediante llamadas a `QPainter`.
2. **Cómo funcionaría en la app:** La aplicación redibuja todo el lienzo en cada evento de ratón.
3. **Ventajas:** Aparentemente más simple conceptualmente al prescindir de la complejidad de la escena de gráficos de Qt.
4. **Desventajas:** Desperdicia toda la infraestructura ya probada y estabilizada en la v1.0.3; pésimo rendimiento al redibujar páginas de alta resolución en cada movimiento del ratón; reinvención de la rueda para detección de colisiones, selección y redimensionamiento.
5. **Coste y esfuerzo:** Alto (L) y con alto riesgo de regresiones graves.
6. **Impacto en arquitectura:** Negativo (reescritura innecesaria).
7. **Dependencias y licencias:** PySide6.
8. **Rendimiento:** Pobre con documentos grandes.
9. **Impacto UX:** Tartamudeo visual en equipos modestos.
10. **Efecto en instalador:** Cero MiB.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Muy Alto.
13. **Mantenibilidad:** Baja.
14. **Pruebas necesarias:** Pruebas complejas de clipping y repintado.
15. **Documentación a actualizar:** Toda la arquitectura de UI del editor.
16. **Viabilidad v1.1.0:** Descartada.

#### Alternativa C: Adopción de un Componente Web Embebido para Edición (Fabric.js / Konva en WebEngine)
1. **Descripción técnica:** Utilizar una librería web madura de dibujo vectorial en HTML5 Canvas (como Fabric.js o Konva) incrustada en un `QWebEngineView`.
2. **Cómo funcionaría en la app:** El lienzo se ejecuta en JavaScript y exporta JSON/SVG hacia Python.
3. **Ventajas:** Gran riqueza de formas prediseñadas y manejadores visuales web modernos.
4. **Desventajas:** Mismos problemas críticos detallados en el ADR-011: peso astronómico (+90 MiB de Chromium), arranque lento (+1.5 s), consumo masivo de memoria RAM (> 250 MiB) y complejidad extrema para sincronizar coordenadas vectoriales con el PDF subyacente.
5. **Coste y esfuerzo:** Muy Alto (XL).
6. **Impacto en arquitectura:** Inaceptable para la suite nativa de escritorio.
7. **Dependencias y licencias:** QtWebEngine, Fabric.js.
8. **Rendimiento:** Elevado consumo de CPU/RAM.
9. **Impacto UX:** Desconexión visual con el tema nativo Fluent de Windows.
10. **Efecto en instalador:** +90 MiB.
11. **Privacidad y Offline:** Offline si es local, pero con sobrecarga Chromium.
12. **Riesgos y regresión:** Alto.
13. **Mantenibilidad:** Baja.
14. **Pruebas necesarias:** Auditoría de memoria y puentes IPC web.
15. **Documentación a actualizar:** Especificación híbrida web-desktop.
16. **Viabilidad v1.1.0:** Descartada.

---

### Tabla Comparativa Multicriterio

| Criterio de Evaluación | Alternativa A (Ampliación QGraphicsScene Nativa) | Alternativa B (Reescritura QWidget PaintEvent) | Alternativa C (Lienzo Web Fabric.js/Chromium) |
| :--- | :---: | :---: | :---: |
| **Fidelidad Vectorial en Exportación** | **100% Nativa (PyMuPDF Draw Calls)** | Variable | SVG a PDF complejo |
| **Rendimiento de Dibujo (FPS)** | **60 FPS Constantes (GPU / BSP)** | < 30 FPS en documentos pesados | 60 FPS (Alto consumo RAM) |
| **Peso Añadido al Instalador** | **0 MiB** | 0 MiB | +90 MiB |
| **Consumo de Memoria RAM** | **Bajo (~30 MiB)** | Muy Bajo | Muy Alto (> 250 MiB) |
| **Firma Manuscrita Suave (Splines)** | **Nativa con Catmull-Rom** | Manual | Nativa en JS |
| **Preservación de Código v1.0.3** | **Máxima (Extiende la base)** | Nula (Destructiva) | Nula (Reemplazo total) |

---

### Decisión Adoptada y Dictamen Técnico
**Decisión Aprobada:** **Alternativa A (PDFGraphicsScene vectorial + SignaturePadWidget con splines Catmull-Rom y canal alfa)**.  
*Justificación:* Extiende directamente la arquitectura validada en v1.0.3 manteniendo 0 MiB adicionales en el instalador, asegura renderizado vectorial fluido a 60 FPS, permite curvas suaves Catmull-Rom en firmas manuscritas con canal alfa y advertencia legal de rúbrica visual frente a firma criptográfica.

*Estado de la Decisión: Aceptado.*
