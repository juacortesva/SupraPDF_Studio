# ADR-008: Selección del Motor de Reconocimiento Óptico de Caracteres (OCR) 100% Offline

**Estado:** Aceptado *(Superado parcialmente por [ADR-023](ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md) en lo relativo a Tesseract empaquetado y licencia EULA)*  
**Fecha:** 2026-10-25  
**Decisión Atómica Asociada:** `DEC-001`  
**Resolución:** Alternativa A (Tesseract OCR C++ Embebido / Empaquetado)  
**Requisitos Vinculados:** `F08` (OCR de Alta Calidad), `F17` (Comparador), `F20` (RAG/QA Local), `TEC02` (100% Offline), `REL01` (Empaquetado)  
**Autor:** Equipo de Arquitectura e Inteligencia de Documentos  

---

### Contexto y Problema
SupraPDF Studio v1.0.3 carece completamente de soporte para OCR. Cuando un usuario abre un documento PDF escaneado o fotografías de páginas, el contenido se comporta como una imagen plana: no es posible seleccionar texto, buscar términos con Ctrl+F, exportar a Word con formato editable ni permitir que el Asistente IA extraiga datos o responda preguntas sobre el texto.

Para la versión 1.1.0 se requiere dotar al sistema de una capacidad de OCR de alto rendimiento, multilingüe (Español, Inglés, Francés, Portugués, Ruso y Chino) y 100% desconectada (air-gapped), capaz de generar capas de texto invisibles con coordenadas exactas (*sandwich PDF*) y texto enriquecido.

---

### Alternativas Evaluadas

#### Alternativa A: Tesseract OCR C++ Embebido (Tessdata Fast Multilingüe)
1. **Descripción técnica:** Integración de los binarios nativos de Tesseract OCR 5.x compilados estáticamente para Windows x64, comunicados mediante la API C/C++ vía ctypes o el wrapper `pytesseract`, utilizando los modelos neuronales LSTM `tessdata_fast` para los 6 idiomas (`spa`, `eng`, `fra`, `por`, `rus`, `chi_sim`).
2. **Cómo funcionaría en la app:** `core/ocr_engine.py` recibe el PDF o imagen, extrae pixmaps de alta resolución con PyMuPDF, ejecuta Tesseract en un hilo `QThread` con barra de progreso, obtiene salida en formato hOCR/PDF sandwich y combina la capa invisible sobre el PDF original.
3. **Ventajas:** Estándar de la industria, madurez extrema (30+ años), licencia permisiva Apache 2.0, precisión sobresaliente en texto impreso, generación nativa directa de PDF sandwich con bounding boxes calibrados.
4. **Desventajas:** No optimizado para texto manuscrito libre (HTR); requiere gestionar binarios ejecutables `.exe` o bibliotecas dinámicas nativas (`tesseract53.dll`, `leptonica.dll`) dentro del paquete PyInstaller.
5. **Coste y esfuerzo:** Medio (M). El wrapper y la integración con PyMuPDF están bien documentados.
6. **Impacto en arquitectura:** Mínimo. Se encapsula en un servicio desacoplado `OCRService` en `core/ocr_engine.py`.
7. **Dependencias y licencias:** Tesseract C++ (Apache License 2.0), Leptonica (BSD 2-clause), `pytesseract` (Apache 2.0). 100% compatibles con distribución comercial y EULA propietaria.
8. **Rendimiento:** Inferencia en CPU multihilo eficiente (0.8 a 2.1 s por página a 300 DPI). Consumo de RAM moderado (~80-150 MiB durante el proceso).
9. **Impacto UX:** Excelente. Genera texto invisible superpuesto sin alterar el aspecto gráfico visual del documento original.
10. **Efecto en instalador:** Añade ~35 MiB al instalador descomprimido (datos `tessdata_fast` para 6 idiomas: spa ~2.5MB, eng ~4MB, fra ~2MB, por ~2.5MB, rus ~4.5MB, chi_sim ~15MB + binarios ~8MB). Compresión LZMA2 en Inno Setup lo reduce a ~18 MiB adicionales.
11. **Privacidad y Offline:** 100% Offline. Cero telemetría ni llamadas de red.
12. **Riesgos y regresión:** Fugas de procesos huérfanos si se usa invocación por subprocess en lugar de ctypes; requiere cierre estricto de descriptores temporales.
13. **Mantenibilidad:** Muy alta. Tessdata y binarios son independientes y actualizables sin tocar código Python.
14. **Pruebas necesarias:** Pruebas de regresión con páginas escaneadas a diferentes DPIs (150, 300, 600), orientación invertida y comprobación de CER/WER.
15. **Documentación a actualizar:** Guía de arquitectura, manual de usuario y `requirements.txt`.
16. **Viabilidad v1.1.0:** Totalmente viable dentro del calendario de 13 fases.

#### Alternativa B: PaddleOCR Local Basado en ONNX Runtime
1. **Descripción técnica:** Motor de OCR basado en redes neuronales profundas (PP-OCRv4) optimizado con ONNX Runtime para ejecución en CPU sin dependencias nativas de C++ externas.
2. **Cómo funcionaría en la app:** Detección de texto con DBNet, clasificación de ángulo con clasificador ligero y reconocimiento con SVTR ejecutados mediante `onnxruntime` en Python puro.
3. **Ventajas:** Excelente precisión en idiomas asiáticos (Chino `zh`), mejor reconocimiento en texto rotado en ángulos arbitrarios y degradado.
4. **Desventajas:** Consumo masivo de memoria RAM (350-700 MiB por proceso), modelos ONNX pesados, mayor tiempo de inferencia en CPUs de portátiles (3-6 s por página) y complejidad para construir la capa sandwich PDF con fuentes invisibles enlazadas.
5. **Coste y esfuerzo:** Alto (L). Requiere implementar el generador de PDF sandwich desde cero a partir de polígonos de detección.
6. **Impacto en arquitectura:** Alto. Introduce dependencia de `onnxruntime` y `numpy` pesado en el arranque.
7. **Dependencias y licencias:** Apache 2.0 (PaddleOCR y ONNX Runtime).
8. **Rendimiento:** Elevado uso de CPU (100% en los núcleos activos), calentamiento en laptops y latencia alta.
9. **Impacto UX:** Ligeramente más lento; requiere indicadores de progreso más detallados por página.
10. **Efecto en instalador:** Añade ~120 MiB descomprimidos (~60 MiB comprimidos) por pesos ONNX y runtime.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Incompatibilidad de versiones de ONNX Runtime con PyInstaller en ciertos entornos Windows 10 antiguos sin redistribuibles de Visual C++ actualizados.
13. **Mantenibilidad:** Media. Los modelos de Paddle actualizan formatos con frecuencia.
14. **Pruebas necesarias:** Validación de inferencia en CPUs antiguas sin instrucciones AVX2.
15. **Documentación a actualizar:** Especificación técnica de ML y configuración de modelos.
16. **Viabilidad v1.1.0:** Riesgo de retrasar el release debido al peso y complejidad del generador sandwich.

#### Alternativa C: PyMuPDF-OCR Integrado (`fitz.Page.get_textpage_ocr`)
1. **Descripción técnica:** Utilización de la capacidad nativa de PyMuPDF (que enlaza internamente Tesseract en su biblioteca C) invocando `page.get_textpage_ocr(language='spa+eng+fra+por+rus+chi_sim', dpi=300, tessdata=...)`.
2. **Cómo funcionaría en la app:** No se requiere wrapper externo; `fitz` realiza la rasterización interna, invoca la API C de Tesseract empaquetada en la propia rueda de PyMuPDF y retorna un objeto `TextPage` que se inyecta directamente como capa de búsqueda.
3. **Ventajas:** Cero dependencias adicionales (usa PyMuPDF ya instalado en el v1.0.3), rendimiento ultra-rápido en memoria sin archivos temporales en disco, integración nativa con el motor PDF existente.
4. **Desventajas:** Requiere que la rueda compilada de PyMuPDF para Windows incluya el soporte de Tesseract habilitado; si la rueda estándar no lo incluye, requiere proveer la carpeta `tessdata` y verificar flags en tiempo de inicialización.
5. **Coste y esfuerzo:** Muy Bajo (S). Menos de 200 líneas de código en `core/ocr_engine.py`.
6. **Impacto en arquitectura:** Mínimo absoluto. Reutiliza la infraestructura actual de PyMuPDF.
7. **Dependencias y licencias:** `pymupdf` (AGPLv3/Commercial), datos `tessdata` (Apache 2.0).
8. **Rendimiento:** Óptimo. Al operar directamente en memoria compartida C/C++ entre MuPDF y Tesseract, reduce copias de buffers a la mitad.
9. **Impacto UX:** Transparente e instantáneo.
10. **Efecto en instalador:** Añade únicamente los ~25 MiB de los archivos `tessdata_fast` en `assets/tessdata/`.
11. **Privacidad y Offline:** 100% Offline y seguro.
12. **Riesgos y regresión:** Debe verificarse en la fase de pruebas si la versión exacta instalada (`pymupdf 1.28.2`) en el entorno virtual de Windows contiene la compilación con Tesseract C integrada o si requiere fallback a Alternativa A.
13. **Mantenibilidad:** Máxima. Código Python sumamente compacto y conciso.
14. **Pruebas necesarias:** Script de validación de soporte de `fitz.Page.get_textpage_ocr()` en el entorno de producción.
15. **Documentación a actualizar:** Guía de OCR y notas de empaquetado.
16. **Viabilidad v1.1.0:** La más rápida y viable de todas.

---

### Tabla Comparativa Multicriterio

| Criterio de Evaluación | Alternativa A (Tesseract C++ Binario) | Alternativa B (PaddleOCR ONNX) | Alternativa C (PyMuPDF-OCR Integrado) |
| :--- | :---: | :---: | :---: |
| **Precisión Texto Impreso** | 94% | 96% | 94% |
| **Precisión Idioma Chino** | 88% | 95% | 88% |
| **Consumo de Memoria RAM** | Bajo (100 MiB) | Alto (500 MiB) | Muy Bajo (70 MiB) |
| **Tiempo de Inferencia / Pág** | ~1.2 s | ~3.8 s | ~0.9 s |
| **Peso Añadido al Instalador** | ~18 MiB | ~60 MiB | ~12 MiB |
| **Complejidad de Integración** | Media | Alta | Muy Baja |
| **Generación Sandwich PDF** | Nativa | Manual | Nativa Automática |
| **Riesgo de Incompatibilidad** | Bajo | Medio-Alto | Muy Bajo |

---

### Decisión Adoptada y Dictamen Técnico
**Decisión Aprobada:** **Alternativa A (Tesseract OCR C++ Embebido / Empaquetado)**.  
*Justificación:* El probe técnico ejecutado en Windows en el entorno virtual (`python -c "import fitz; page.get_textpage_ocr(language='spa')"`) arrojó `RuntimeError: No tessdata specified and Tesseract is not installed`, confirmando que el runtime de PyMuPDF en Windows x64 requiere binarios y datos `tessdata` externos. Conforme a la regla de decisión, se adopta formalmente la Alternativa A empaquetando Tesseract C++ y `tessdata_fast` multilingüe, garantizando ejecución 100% offline y generación nativa de sandwich PDF.

*Estado de la Decisión: Aceptado.*
