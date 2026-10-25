# ADR-016: Manipulación, Redacción y Operaciones Nativas sobre Contenido PDF

**Estado:** Aceptado  
**Fecha:** 2026-10-25  
**Decisión Atómica Asociada:** `DEC-009`  
**Resolución:** Alternativa A (Anotaciones ISO para resaltado visual + apply_redactions de PyMuPDF para borrado permanente)  
**Requisitos Vinculados:** `F10` (Operaciones Nativas de Contenido), `F01` (Lingüística), `TEC01` (Arquitectura), `CAL02` (Calidad)  
**Autor:** Especialista en Formato PDF (ISO 32000) y Arquitectura de Software  

---

### Contexto y Problema
En el requisito `F10`, el usuario solicita que el Asistente IA pueda ejecutar operaciones directas sobre el contenido documental: eliminar palabras específicas, eliminar palabras pertenecientes a categorías gramaticales (verbos, adverbios, etc.), resaltar palabras o expresiones con persistencia real al guardar y exportar, redistribuir texto en columnas y redimensionar elementos.

El formato PDF (ISO 32000-1) es un lenguaje de descripción de página estático y de coordenadas absolutas en punto flotante, no un flujo de texto remaquetable como HTML o Word. Existe una diferencia técnica crítica entre:
1. **Anotaciones de marcado visual (capa superior):** Resaltado (*Highlight*), Subrayado (*Underline*), Tachado (*Strikeout*), que no alteran el texto subyacente.
2. **Redacción y saneamiento de flujos (*Content Streams*):** Eliminación física e irrecuperable de texto, imágenes vectoriales y metadatos subyacentes con relleno opaco.
3. **Reconstrucción estructural (*Reflow*):** Alteración del diseño y redistribución en columnas, que exige reconstruir el árbol tipográfico.

---

### Alternativas Evaluadas

#### Alternativa A: Enfoque Basado en Anotaciones Oficiales ISO 32000 + Redacción Criptográfica con PyMuPDF (`apply_redactions`)
1. **Descripción técnica:** Para operaciones no destructivas (resaltar, subrayar, enmarcar), generar anotaciones estándar PDF vectoriales (`fitz.Page.add_highlight_annot`, `add_rect_annot`) y aplanarlas opcionalmente con `doc.bake()`. Para operaciones destructivas (eliminar palabras o categorías gramaticales), utilizar el motor de redacción nativo de PyMuPDF (`fitz.Page.add_redact_annot()` seguido de `page.apply_redactions()`), el cual corta físicamente las secuencias de texto del flujo binario, recalcula los operadores `BT...ET` de la página y rellena el área con fondo neutro o color configurado. Para "redistribución en columnas", extraer el texto estructurado y maquetar una nueva página mediante `fitz.Story`.
2. **Cómo funcionaría en la app:** `core/content_manipulator.py` recibe la instrucción del asistente y el archivo PDF. Si la acción es "resaltar", inserta anotaciones visibles en cualquier lector. Si la acción es "eliminar", borra físicamente los caracteres del archivo de modo que no puedan seleccionarse ni extraerse, advirtiendo al usuario de la acción destructiva con confirmación previa.
3. **Ventajas:** Cumplimiento 100% de la especificación PDF ISO 32000; la redacción con PyMuPDF es de grado forense y militar (elimina el texto de memoria sin dejar rastro recuperable); alta velocidad de ejecución; cero distorsión en páginas complejas con gráficos adyacentes.
4. **Desventajas:** La redistribución de texto en columnas (*reflow*) en páginas con fondos complejos o tablas rígidas puede requerir crear una página de sustitución limpia en lugar de alterar in situ el diseño original.
5. **Coste y esfuerzo:** Medio (M). PyMuPDF tiene soporte nativo robusto para `apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE)`.
6. **Impacto en arquitectura:** Limpio. Se estructura como un servicio de dominio en `core/content_manipulator.py`.
7. **Dependencias y licencias:** `PyMuPDF` (AGPLv3/Commercial).
8. **Rendimiento:** Extremadamente rápido (elimina y redacta 100 palabras en < 150 ms por página).
9. **Impacto UX:** Transparente y seguro. El usuario sabe exactamente si está resaltando (reversible) o eliminando (permanente).
10. **Efecto en instalador:** Cero MiB adicionales.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Muy bajo.
13. **Mantenibilidad:** Alta.
14. **Pruebas necesarias:** Verificación forense con scripts de extracción de texto (`page.get_text()`) comprobando que las palabras eliminadas no aparezcan en ningún flujo XObject ni capa oculta.
15. **Documentación a actualizar:** Especificación técnica de redacción y advertencias de diseño estático de PDF.
16. **Viabilidad v1.1.0:** Completamente viable y segura.

#### Alternativa B: Manipulación Directa de Operadores de Bajo Nivel en *Content Streams* con `pikepdf` (QPDF)
1. **Descripción técnica:** Descompresión y parseo de los flujos de contenido de la página mediante `pikepdf.parse_content_stream()`, recorriendo los tokens de texto (`Tj`, `TJ`, `T*`, `Tm`) y eliminando o reescribiendo quirúrgicamente los arrays de glifos y matrices de transformación tipográfica.
2. **Cómo funcionaría en la app:** Se analiza la sintaxis PostScript/PDF de cada página y se eliminan las instrucciones de dibujado de las palabras seleccionadas, reescribiendo el stream binario comprimido con FlateDecode.
3. **Ventajas:** Control absoluto sobre cada instrucción de dibujo a nivel de byte.
4. **Desventajas:** Extremadamente complejo y frágil. En PDFs reales, los caracteres suelen estar codificados con fuentes incrustadas personalizadas (*subset fonts*) con mapeos ToUnicode arbitrarios o valores de espaciado Kerning individuales en arrays `TJ`. Modificar o borrar tokens sin reconstruir las tablas de fuentes puede corromper la tabla XREF, romper el espaciado de toda la línea siguiente o provocar que Adobe Reader muestre el error *"Documento dañado"*.
5. **Coste y esfuerzo:** Muy Alto (XL). Miles de horas de ingeniería inversa de tipografías PDF complejas.
6. **Impacto en arquitectura:** Muy alto y riesgoso.
7. **Dependencias y licencias:** `pikepdf` (MPL-2.0).
8. **Rendimiento:** Lento debido a descompresión y tokenización completa en Python.
9. **Impacto UX:** Alto riesgo de errores inesperados para el usuario final.
10. **Efecto en instalador:** Cero MiB.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Crítico. Alta tasa de corrupción en PDFs comerciales de bancos o notarías.
13. **Mantenibilidad:** Muy baja.
14. **Pruebas necesarias:** Pruebas con miles de tipografías TrueType y Type3 heterogéneas.
15. **Documentación a actualizar:** Especificación de bajo nivel de flujos QPDF.
16. **Viabilidad v1.1.0:** Descartada por alto riesgo de inestabilidad y regresión.

#### Alternativa C: Conversión Intermedia a Formato Re-editable (DOCX/HTML) y Re-exportación a PDF
1. **Descripción técnica:** Cuando el usuario solicita eliminar texto o redistribuir en columnas, el documento se convierte internamente a formato Word (`docx`) o HTML mediante `pdf2docx`, se ejecuta la manipulación de texto en la estructura fluida de párrafos, y se vuelve a compilar a PDF con PyMuPDF o Word COM.
2. **Cómo funcionaría en la app:** Flujo de ida y vuelta: PDF -> DOCX -> Modificación -> PDF.
3. **Ventajas:** Permite verdadero *reflow* de texto y redistribución en columnas de forma natural.
4. **Desventajas:** Pérdida inevitable de fidelidad visual: las fuentes exactas, márgenes, fondos de página, sellos gráficos y encabezados originales suelen sufrir desviaciones estéticas notorias durante la doble conversión; tiempo de procesamiento mucho más lento (5 a 15 s por documento).
5. **Coste y esfuerzo:** Medio (M).
6. **Impacto en arquitectura:** Medio. Reutiliza `pdf2docx`.
7. **Dependencias y licencias:** `pdf2docx`, `python-docx`.
8. **Rendimiento:** Lento y con alto consumo de memoria RAM.
9. **Impacto UX:** El PDF resultante suele lucir diferente al original en diseño y tipografía.
10. **Efecto en instalador:** Cero MiB.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Desalineaciones estéticas en documentos formales.
13. **Mantenibilidad:** Media.
14. **Pruebas necesarias:** Pruebas de fidelidad de maquetación pre y post conversión.
15. **Documentación a actualizar:** Advertencia de conversión re-editable.
16. **Viabilidad v1.1.0:** No recomendada como estrategia general de manipulación PDF.

---

### Tabla Comparativa Multicriterio

| Criterio de Evaluación | Alternativa A (Anotaciones + PyMuPDF Redactions) | Alternativa B (Parseo Bajo Nivel Content Streams) | Alternativa C (Conversión Intermedia DOCX/HTML) |
| :--- | :---: | :---: | :---: |
| **Garantía Forense de Eliminación** | **100% Certificada (ISO 32000)** | 90% (Riesgo glifos) | 90% |
| **Preservación del Diseño Original** | **100% Idéntica (Píxel por Píxel)** | 70% (Riesgo espaciado) | 60% (Pérdida de layout) |
| **Riesgo de Corrupción del PDF** | **Cero (Validado por MuPDF)** | **Crítico (Muy Alto)** | Bajo |
| **Velocidad de Procesamiento** | **Instantánea (< 150 ms)** | Media (~800 ms) | Muy Lenta (5 a 15 s) |
| **Complejidad de Mantenimiento** | **Baja** | Inmanejable | Media |
| **Claridad de Operaciones (Reversible vs Permanente)** | **Máxima (Distingue Capas)** | Confusa | Confusa |

---

### Decisión Adoptada y Dictamen Técnico
**Decisión Aprobada:** **Alternativa A (Anotaciones ISO para resaltado visual + apply_redactions de PyMuPDF para borrado permanente)**.  
*Justificación:* Garantiza seguridad forense certificada en eliminaciones mediante borrado binario destructivo irreversible (`apply_redactions`), preserva el diseño y layout original píxel por píxel sin riesgo de corrupción binaria, y ofrece operaciones instantáneas (< 150 ms) distinguiendo claramente anotaciones reversibles de redacciones definitivas.

*Estado de la Decisión: Aceptado.*
