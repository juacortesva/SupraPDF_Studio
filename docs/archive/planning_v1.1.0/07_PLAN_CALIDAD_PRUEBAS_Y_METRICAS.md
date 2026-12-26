# Plan Maestro de Calidad, Estrategia de Pruebas y Métricas — SupraPDF Studio 1.1.0
**Documento:** Entregable 7 — Aseguramiento de Calidad (QA), Verificación Formal y Métricas  
**Versión de Destino:** 1.1.0  
**Estándar Aplicado:** ISO/IEC/IEEE 29119 (Software and systems engineering — Software testing)  
**Alcance:** Suite Completa de Escritorio Windows x64 (100% Offline / Air-Gapped)  

---

## 1. Estrategia Integral de Pruebas

Para garantizar que SupraPDF Studio 1.1.0 mantenga la máxima robustez empresarial sin regresiones respecto a la v1.0.3, la estrategia de pruebas se estructura en 8 niveles complementarios:

```
[Nivel 1: Pruebas Unitarias (pytest)] ──> [Nivel 2: Integración ToolRegistry] ──> [Nivel 3: Pruebas UI/QTest]
                    │                                      │                                 │
                    ▼                                      ▼                                 ▼
[Nivel 4: Regresión v1.0.3]             [Nivel 5: Benchmarks Rendimiento]        [Nivel 6: Corpus Documental]
                    │                                      │                                 │
                    └───────────────────┬──────────────────┘                                 │
                                        ▼                                                    ▼
                       [Nivel 7: Auditoría Red Air-Gapped] ───────────> [Nivel 8: Smoke Tests Instalador]
```

### 1.1 Pruebas Unitarias (Unit Testing con pytest)
- **Framework:** `pytest` 8.x con plugins `pytest-cov`, `pytest-mock` y `pytest-timeout`.
- **Ubicación:** Directorio formalizado `tests/unit/` en la raíz del proyecto.
- **Alcance:** Verificación aislada de cada función y clase en `core/` sin interactuar con la interfaz gráfica ni con el sistema de archivos real (usando mocks para descriptores y datos sintéticos).
- **Cobertura Objetivo:** Cobertura de líneas (*Line Coverage*) $\ge 85\%$ en módulos de `core/` y $\ge 95\%$ en `core/tool_registry.py` y `core/orchestrator.py`.
- **Tiempo de Ejecución:** Toda la suite unitaria debe ejecutarse en menos de 15 segundos en CPU estándar.

### 1.2 Pruebas de Integración y Contratos de Herramientas
- **Ubicación:** `tests/integration/`.
- **Alcance:** Validación de la interoperabilidad entre subsistemas:
  - Invocación de herramientas a través de `ToolRegistry` con validación estricta de parámetros obligatorios y opcionales.
  - Ejecución de planes multitarea (`ExecutionPlan` DAG): paso de archivos temporales entre etapas, verificación de que la salida del paso 1 coincida con la entrada del paso 2.
  - Simulación de fallos en etapas intermedias y certificación del mecanismo de reversión (*rollback*) y limpieza absoluta de temporales en disco.

### 1.3 Pruebas de Interfaz de Usuario (UI Testing con PySide6 QtTest)
- **Ubicación:** `tests/ui/`.
- **Alcance:**
  - Simulación programática de clics, arrastre de archivos (*drag & drop*), atajos de teclado y eventos de ratón utilizando `PySide6.QtTest.QTest`.
  - Verificación de geometría responsiva: prueba de renderizado de la ventana principal y de todos los paneles en resoluciones límite (1024x600, 1366x768, 1920x1080, 4K) y escalas High-DPI (100%, 125%, 150%, 200%), certificando cero truncamiento de texto o botones desbordados.
  - Comprobación de mensajes nativos de Windows (`WM_NCHITTEST` para Aero Snap, bordes de redimensionamiento de 8px).

### 1.4 Pruebas de Regresión Funcional de la v1.0.3
- **Ubicación:** `tests/regression/`.
- **Alcance:** Garantizar que ninguna de las capacidades existentes de la v1.0.3 resulte dañada o alterada por los nuevos módulos:
  - Fusión secuencial de PDFs (`merger.py`).
  - Particionado por rangos y ráfagas (`splitter.py`).
  - Presets de compresión y ahorro de disco (`compressor.py`).
  - Cifrado AES-256 y desbloqueo (`security.py`).
  - Rotación y eliminación de páginas (`organizer.py`).
  - Conversión a Office (Word, Excel, PowerPoint) y Markdown bidireccional (`converter.py`).
  - Preservación de la base de datos de auditoría local (`history.db`).

### 1.5 Pruebas de Rendimiento, Tiempo de Arranque y Memoria
- **Ubicación:** `tests/benchmarks/`.
- **Alcance:** Mediciones automatizadas y reproducibles de:
  - Tiempo de arranque en frío (*cold start*) desde la invocación del ejecutable hasta el evento `showEvent` de `MainWindow`.
  - Tiempo de arranque en caliente (*warm start*).
  - Consumo de memoria de trabajo privada (*Private Bytes / Working Set*) en reposo y bajo carga máxima (procesando PDFs de 500 páginas).
  - Tasa de refresco del Visor PDF (FPS durante scroll rápido continuo).

### 1.6 Pruebas de Instalación, Despliegue y Desinstalación (Inno Setup)
- **Entorno de Prueba:** Máquinas virtuales limpias con Windows 10 (Build 1903+) y Windows 11 x64 sin Python ni librerías de desarrollo instaladas.
- **Alcance:**
  - Instalación exitosa con permisos estándar (`PrivilegesRequired=lowest`) sin solicitar UAC innecesario.
  - Elección de tema en el instalador (Modo Oscuro / Modo Claro) y verificación de que la app arranque en el tema elegido.
  - Creación correcta de accesos directos en Menú Inicio, Escritorio y JumpList en barra de tareas de Windows.
  - Registro de la clave amigable de Windows (`FriendlyAppName`).
  - Desinstalación 100% limpia sin dejar archivos ejecutables o DLLs huérfanas en `{autopf}\SupraPDF Studio`.

### 1.7 Pruebas de Seguridad, Privacidad y Aislamiento 100% Offline (Air-Gapped)
- **Metodología:** Auditoría de paquetes mediante herramientas de inspección de sockets de red (Wireshark y Fiddler) ejecutándose simultáneamente durante el ciclo completo de la aplicación.
- **Protocolo de Certificación:**
  1. Iniciar captura de tráfico en todas las interfaces de red (Ethernet, Wi-Fi, Loopback).
  2. Arrancar SupraPDF Studio.
  3. Ejecutar OCR sobre 5 páginas escaneadas.
  4. Traducir un documento de 10 páginas al inglés.
  5. Formular 5 preguntas documentales al asistente RAG.
  6. Detener la captura y auditar el volcado `.pcap`.
- **Criterio de Aprobación:** **CERO paquetes salientes hacia direcciones IP externas públicas**. Cualquier paquete hacia dominios de terceros o IPs no locales constituye un fallo crítico bloqueante (*Showstopper*).

### 1.8 Corpus de Pruebas de Estrés Documental (Corpus de 100+ PDFs)
Para certificar la robustez del sistema frente a documentos reales heterogéneos, se estructura un corpus de prueba clasificado en 6 categorías:
1. **PDFs Escaneados y Degradados (20 archivos):** Páginas con manchas de tinta, inclinación (*skew*) de hasta 15°, sombras de fotocopia, resoluciones de 72 DPI a 600 DPI.
2. **PDFs con Estructura Sintáctica Dañada (15 archivos):** Tablas XREF truncadas, flujos FlateDecode corruptos, objetos huérfanos para validar el rescate con `pdf_repair.py`.
3. **PDFs de Gran Volumen (15 archivos):** Documentos de 100 a 1200 páginas (manuales técnicos, libros de texto) para auditar la virtualización de memoria y evitar excepciones `MemoryError`.
4. **PDFs Corporativos con Metadatos Ricos (20 archivos):** Documentos con flujos complejos XMP (Creative Suite, Acrobat Pro, firmas previas, fuentes incrustadas parciales).
5. **PDFs Protegidos y Cifrados (15 archivos):** Archivos con contraseñas de usuario y propietario bajo cifrado AES-128 y AES-256 con diferentes combinaciones de permisos.
6. **Archivos Multiformato No-PDF (20 archivos):** Imágenes PNG con transparencia, WEBP animados, TIFF multipágina de escáneres Epson/HP, documentos Markdown con tablas avanzadas.

---

## 2. Métricas Cuantificables de Calidad y Precisión

| Área de Ingeniería | Métrica Cuantitativa | Umbral Mínimo Requerido (Target v1.1.0) | Método de Medición / Certificación |
| :--- | :--- | :---: | :--- |
| **OCR de Texto Impreso** | Character Error Rate (CER) | **< 2.0%** en escaneos a 300 DPI | Distancia Levenshtein a nivel de carácter |
| **OCR de Texto Impreso** | Word Error Rate (WER) | **< 5.5%** en escaneos a 300 DPI | Distancia de tokens de palabras completas |
| **Tolerancia Inclinación OCR** | Corrección de Deskew | Ángulos de **-15° a +15°** | Detección de transformada de Hough |
| **NLP Análisis Gramatical** | F1-Score Promedio POS | **> 88.0%** en las 11 categorías | Universal Dependencies Treebank en 6 idiomas |
| **NLP Cobertura Lingüística** | Cobertura en 6 Idiomas | **100%** de los 6 idiomas soportados | Corpus de prueba sintáctico por idioma |
| **Traducción Documental** | Cobertura Léxica | **> 95.0%** de tokens traducidos | Conteo de palabras no traducidas residuales |
| **Traducción Calidad ES-EN** | Métrica BLEU / chrF | **BLEU > 35.0 / chrF > 62.0** | Comparativa con traducciones humanas oficiales |
| **Traducción Alertas** | Reporte de Bloques Omitidos | **100% de detección** | Alerta visual en interfaz de usuario |
| **RAG / QA Local** | Precisión de Citas de Página | **100.0%** de citas verificables | Validación contra bounding boxes de PyMuPDF |
| **RAG / QA Local** | Tasa de Alucinaciones | **0.0%** (Regla de abstención activa) | Prueba con preguntas de información ausente |
| **Tiempo de Arranque (Frío)** | Duración hasta UI visible | **< 1.2 segundos** (Reducción $\ge 50\%$) | Telemetría con `time.perf_counter()` |
| **Tiempo de Arranque (Caliente)**| Duración hasta UI visible | **< 0.5 segundos** | Telemetría con `time.perf_counter()` |
| **Consumo de Memoria RAM** | Working Set en Reposo | **< 60 MiB** inicial (Reducción $\ge 40\%$) | Consulta de métricas nativas del proceso Win32 |
| **Visor PDF Rendimiento** | Tasa de Refresco de Scroll | **60 FPS estables** | Contador de frames en evento paint de Qt |
| **Seguridad de Red** | Paquetes Salientes en Red | **0 paquetes** (100% Aislamiento) | Inspección de volcado Wireshark / Fiddler |

---

## 3. Protocolo Formal de Medición de Tiempo de Arranque

Para certificar empíricamente la optimización de rendimiento del requisito `F14` y `ADR-020`, se establece un protocolo estricto y reproducible:

1. **Condiciones del Hardware de Referencia:**
   - Procesador: CPU x86_64 multinúcleo estándar (ej. Intel Core i5/i7 o AMD Ryzen 5).
   - Memoria RAM: 8 GiB o 16 GiB.
   - Almacenamiento: SSD NVMe o SATA estándar.
   - Sistema Operativo: Windows 11 Pro 64-bit o Windows 10 (Build 1903+).
2. **Procedimiento de Medición:**
   - Se ejecuta el script de benchmark automatizado `scripts/benchmark_boot.py`.
   - Se reinicia el caché de disco del sistema operativo antes de cada medición en frío.
   - Se ejecutan 10 iteraciones de arranque en frío y 10 en caliente.
   - Se registra el tiempo exacto en milisegundos desde `t0 = time.perf_counter()` en la primera línea de `main.py` hasta `t1` cuando `MainWindow.showEvent` completa el renderizado inicial de `HomePanel`.
3. **Criterio de Certificación:** La media aritmética de las 10 mediciones en frío debe ser estrictamente inferior a 1200 milisegundos (1.2 s), y la de arranque en caliente inferior a 500 milisegundos (0.5 s).

---

## 4. Matriz de Auditoría Legal y Licencias de Dependencias

Todas las bibliotecas utilizadas o evaluadas para SupraPDF Studio 1.1.0 han sido auditadas para verificar su compatibilidad estricta con la licencia libre oficial **GNU AGPL-3.0-only** del software (ver [`LICENSE`](../../LICENSE) y [`THIRD_PARTY_NOTICES.md`](../../THIRD_PARTY_NOTICES.md)):

| Biblioteca / Módulo | Versión Auditada | Finalidad en la Suite | Licencia Exacta | Compatibilidad AGPL-3.0 | Peso Añadido en Instalador | Requisitos Especiales de Compilación |
| :--- | :---: | :--- | :---: | :---: | :---: | :--- |
| **PySide6** | 6.12.0 | Framework de interfaz GUI Qt6 | LGPL-3.0-only | **Totalmente Compatible** | 0 MiB (Ya en v1.0.3) | DLLs dinámicas enlazadas (modo onedir) |
| **PyMuPDF (`fitz`)** | 1.28.2 | Motor gráfico vectorial y PDF | AGPL-3.0-only | **Totalmente Compatible** | 0 MiB (Ya en v1.0.3) | Binarios nativos precompilados en rueda |
| **pikepdf** | 10.17.0 | Motor criptográfico QPDF C++ | MPL-2.0 (+ qpdf/OpenSSL Apache-2.0) | **Totalmente Compatible** | 0 MiB (Ya en v1.0.3) | Enlace dinámico C++ (`qpdf30.dll`) |
| **Pillow** | 12.3.0 | Procesamiento de imágenes | MIT-CMU | **Totalmente Compatible** | 0 MiB (Ya en v1.0.3) | Enlace estándar |
| **img2pdf** | 0.6.3 | Incrustación passthrough JPEG | LGPL-3.0 | **Totalmente Compatible** | 0 MiB (Ya en v1.0.3) | Python puro |
| **pdf2docx** | 0.5.13 | Conversión PDF a DOCX | MIT | **Totalmente Compatible** | 0 MiB (Ya en v1.0.3) | Módulo desacoplado |
| **python-docx** | 1.2.0 | Manipulación de documentos Word| MIT | **Totalmente Compatible** | 0 MiB (Ya en v1.0.3) | Python puro |
| **openpyxl** | 3.1.5 | Exportación de tablas Excel | MIT | **Totalmente Compatible** | 0 MiB (Ya en v1.0.3) | Python puro |
| **python-pptx** | 1.0.2 | Exportación a presentaciones | MIT | **Totalmente Compatible** | 0 MiB (Ya en v1.0.3) | Python puro |
| **markdown** | 3.11.2 | Ingesta y renderizado Markdown | BSD-3-Clause | **Totalmente Compatible** | 0 MiB (Ya en v1.0.3) | Python puro |
| **comtypes** | 1.4.17 | Integración JumpList Windows | MIT | **Totalmente Compatible** | 0 MiB (Ya en v1.0.3) | Llamadas nativas COM |
| **qtawesome** | 1.4.2 | Iconos vectoriales FontAwesome | MIT (Fonts OFL/Apache/CC-BY) | **Totalmente Compatible** | 0 MiB (Ya en v1.0.3) | Fuentes incrustadas (verificadas por MD5) |
| **opencv-headless** | 5.0.0.93 | Comparación visual de píxeles | Apache-2.0 | **Totalmente Compatible** | 0 MiB (Ya en v1.0.3) | Precompilado sin dependencias GUI de Qt |
| **winsdk (WinRT OCR)** | 1.0.0b10 | Motor OCR nativo Windows 10/11 | MIT | **Totalmente Compatible** | **< 2 MiB** | API nativa `Windows.Media.Ocr` (reemplazó a Tesseract) |
| **spaCy** (Candidato) | 3.7+ | Análisis morfosintáctico (DEC-002)| MIT | **Totalmente Compatible** | **+40 a +45 MiB** | Modelos empaquetados en assets/models |
| **CTranslate2** (Cand.)| 4.x | Traducción neuronal (DEC-003) | MIT | **Totalmente Compatible** | **+40 a +130 MiB** | Pesos cuantizados INT8 sin red |
| **onnxruntime** (Cand.)| 1.18+ | Embeddings RAG local (DEC-006)| MIT | **Totalmente Compatible** | **+25 a +30 MiB** | Runtime C++ embebido |
| **sqlite3** | Nativo | Historial y memoria de chat | Dominio Público | **Totalmente Compatible** | **0 MiB** | Integrado en runtime estándar de Python |

---
*Este plan de calidad certifica que SupraPDF Studio 1.1.0 alcanzará los más altos estándares de estabilidad, rendimiento, precisión científica y cumplimiento legal antes de su publicación definitiva.*
