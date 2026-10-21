# ADR-001: Selección de PySide6 con Ventana Frameless Fluent Personalizada

**Estado:** Aceptado  
**Fecha:** 2026-10-20  
**Autor:** Juan Cortés  
**Contexto Técnico:** Interfaz de usuario (UI/UX) y Framework Gráfico  

---

### Contexto y Problema
SupraPDF Studio requiere una experiencia de usuario de nivel corporativo para la suite de ingeniería documental. Las alternativas tradicionales para aplicaciones de escritorio en Windows son:
1. **Electron / Webview (Chromium + Node.js):** Permite diseño web flexible pero acarrea un consumo masivo de memoria RAM (300MB - 800MB en reposo), arranque lento, paquetes de distribución gigantescos (>150MB) y dificultades para la manipulación nativa de archivos binarios a bajo nivel sin puentes IPC costosos.
2. **Tkinter / wxPython:** Ligero pero visualmente obsoleto, con soporte deficiente para High-DPI y sin capacidades avanzadas para estilos fluidos modernos.
3. **PySide6 (Qt 6 para Python):** Framework gráfico nativo en C++, altamente optimizado, con soporte completo para QSS, aceleración por hardware, `QThread` desacoplado y enlaces nativos al subsistema de ventanas de Windows.

Adicionalmente, las ventanas nativas estándar de Windows presentan barras de título rígidas y desarticuladas visualmente respecto al resto de la interfaz corporativa.

---

### Decisión de Arquitectura
Adoptar **PySide6 (Qt 6.7+)** como el framework de presentación principal, implementando una **ventana sin marco personalizada (Frameless Window)** con estética Fluent Antigravity:
1. **Atributos de Ventana:** `Qt.WindowType.FramelessWindowHint` combinado con `Qt.WidgetAttribute.WA_TranslucentBackground` para permitir esquinas redondeadas continuas de 14px.
2. **Integración Nativa Windows (`nativeEvent` y `WM_NCHITTEST`):**
   - Implementación directa del mensaje `WM_NCHITTEST` para devolver zonas de redimensionamiento nativas (`HTLEFT`, `HTRIGHT`, `HTTOP`, `HTBOTTOM`, etc.) con un margen perimetral de 10px.
   - Enrutamiento del encabezado como `HTCAPTION` para soportar de manera fluida Windows Aero Snap, arrastre fluido entre monitores y doble clic para maximizar/restaurar.
3. **Márgenes Dinámicos:** Cuando la ventana se maximiza (`isMaximized()`), los márgenes exteriores se colapsan dinámicamente a `0px` y el radio de bordes se ajusta a `0px`, garantizando cobertura de pantalla al 100% sin recortes.

---

### Consecuencias

#### Positivas:
- **Rendimiento Excepcional:** Consumo en reposo de ~60MB de RAM (un 85% inferior a aplicaciones similares en Electron).
- **Control Estético Absoluto:** Encabezado dual con paleta gris slate (`#121215`, `#18181B`, `#27272A`), tipografía Sans-Serif moderna y acentos Verde Verdant (`#22C55E`).
- **Integración DWM y Aero Snap:** Sombras nativas proyectadas por Desktop Window Manager (`DwmExtendFrameIntoClientArea`) y soporte nativo de acoplamiento Windows Aero Snap mediante hit-testing perimetral de 8px en `WM_NCHITTEST`.

#### Negativas / Mitigaciones:
- **Mayor Complejidad de Código:** Requiere gestionar manualmente eventos de cambio de estado de ventana y mapeo de coordenadas Windows en `nativeEvent`.
- *Mitigación:* Se encapsuló la lógica nativa en métodos robustos dentro de `ui/main_window.py` con bloques de salvaguarda y validación multiplataforma.
