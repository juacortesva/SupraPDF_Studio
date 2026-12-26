# ADR-030: Confinamiento del Motor Nativo Windows OCR bajo Feature Flag Experimental (`enable_beta_features`)

> **Nota de trazabilidad:** Renumerado desde `ADR-006` a `ADR-030` durante la normalización documental de `v1.1.2 Onyx` para resolver colisión de numeración (ver [`README.md`](README.md)).

**Estado:** Aceptado  
**Fecha:** 2026-10-27  
**Decisión Atómica Asociada:** `DEC-017` (Revisión de `DEC-001` / ADR-008)  
**Requisitos Vinculados:** `CAL01` (Plan de Calidad y Fiabilidad), `TEC03` (Integración Nativa Windows), `UX01` (Experiencia de Usuario sin Sorpresas), `REL01` (Estabilidad de Producción)  
**Autor:** Juan David Cortés (`juacortesva`) / Comité de Arquitectura  

---

### Contexto y Problema

Durante el ciclo de desarrollo de SupraPDF Studio 1.1.0 "Onyx", se exploró dotar a la suite de capacidades de Reconocimiento Óptico de Caracteres (OCR) 100% offline aprovechando la API nativa del sistema operativo `Windows.Media.Ocr` (WinRT / UWP API via Python `winrt`) o motores portátiles como Tesseract OCR.

Si bien la integración técnica directa con `Windows.Media.Ocr` demostró ser completamente offline y no requirió binarios externos voluminosos, las pruebas de estrés revelaron importantes desafíos cualitativos y de compatibilidad:
1. **Limitaciones Severas de Segmentación en Documentos Complejos:**
   La API nativa de Windows fue diseñada primordialmente para lectura de texto en capturas de pantalla, fotos individuales y carteles simples. En documentos PDF reales con tablas anidadas, texto en múltiples columnas, firmas manuscritas y encabezados/pies de página, la segmentación espacial de cajas de texto (`Word.BoundingRect`) mezcla líneas contiguas de columnas distintas y no detecta el orden lógico de lectura de forma uniforme.
2. **Dependencia de Paquetes de Idioma del Sistema Operativo:**
   `Windows.Media.Ocr` depende exclusivamente de los Language Packs instalados por el usuario en su configuración regional de Windows (`OcrEngine.AvailableRecognizerLanguages`). En entornos corporativos restringidos (políticas de grupo / GPO) o ediciones de Windows mínimas, los paquetes de OCR para idiomas no primarios (ej. chino, ruso, francés) están frecuentemente ausentes, generando fallos en tiempo de ejecución o degradación de resultados.
3. **Expectativas del Usuario en Producción:**
   Ofrecer el panel de OCR como una herramienta de primer nivel visible por defecto transmitiría una falsa equivalencia con suites dedicadas de captura masiva (ej. ABBYY FineReader o Adobe Acrobat Pro), arriesgando la reputación de estabilidad y solidez de SupraPDF Studio.

---

### Decisión de Arquitectura

1. **Aislamiento Detrás de Feature Flag (`enable_beta_features`):**
   - El panel de OCR (`OCRPanel`), su botón en la barra de navegación lateral (`SidebarButton`) y las acciones asociadas en el menú superior se confinan estrictamente detrás de la bandera de configuración booleana:
     `enable_beta_features: false` (almacenada en `config/user_settings.json`).
   - Por defecto, la bandera está **desactivada**. Los usuarios generales no ven la herramienta ni se ven expuestos a sus limitaciones preliminares.
2. **Activación Explícita y Señalización Visual:**
   - La funcionalidad solo se vuelve visible si el usuario ingresa a **Configuración** (`SettingsPanel`) y habilita deliberadamente el interruptor de "Funciones Experimentales / Beta".
   - Al activarse, el botón de la barra lateral muestra un distintivo ámbar visual `[BETA]`, alertando con honestidad técnica que el módulo se encuentra en fase de pruebas activas.
3. **Purga de Dependencias Huérfanas de Tesseract:**
   - Se erradican dependencias rígidas o empaquetados frágiles de Tesseract OCR portátil en el instalador Inno Setup (`setup.iss`), eliminando binarios innecesarios y garantizando la coherencia de la arquitectura.

---

### Consecuencias

#### Positivas:
- **Blindaje de la Experiencia de Producción:** Las 14 herramientas consolidadas de la suite funcionan con una tasa de éxito del 100% y cero inconsistencias de segmentación.
- **Transparencia Técnica:** El usuario avanzado o tester que desee probar la tecnología nativa de Windows OCR puede activarla conscientemente, comprendiendo su estado experimental.
- **Instalador y Código Más Limpios:** Sin instaladores binarios secundarios pesados ni scripts de detección de rutas complejas en carpetas temporales.

#### Negativas / Mitigaciones:
- El reconocimiento de texto en PDFs escaneados permanece como función en desarrollo activo para hitos futuros (v1.2.0+).
