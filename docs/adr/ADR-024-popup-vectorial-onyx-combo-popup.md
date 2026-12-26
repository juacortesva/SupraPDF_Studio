# ADR-024: Popup Flotante Vectorial `OnyxComboPopup` para `QComboBox`

**Estado:** Aceptado  
**Fecha:** 2026-12-26  
**Versión:** `v1.1.2 "Onyx"` (Lote B4.4–B4.5)  
**Autor:** Juan David Cortés Vaca (`juacortesva`)  

---

## Contexto y Problema

En `PySide6` / Qt 6.12 sobre Windows 11 con el estilo `Fusion`, el contenedor desplegable nativo `QComboBoxPrivateContainer` presenta defectos visuales difíciles de mitigar mediante QSS puro:

1. **Esquinas cuadradas opacas:** al aplicar `border-radius` sobre la vista desplegable, la ventana nativa subyacente del contenedor permanece rectangular y opaca detrás de las esquinas redondeadas.
2. **Inestabilidad con `WA_TranslucentBackground`:** forzar transparencia sobre `QComboBoxPrivateContainer` provoca pérdida de fondo, artefactos de repintado o desalineaciones de geometría al abrirse.
3. **Dientes de sierra con `setMask`:** recortar el contenedor con `QRegion` / `setMask` (máscara binaria de 1 bit sin antialiasing) produce bordes dentados y dobles trazos.
4. **Solapamiento y discontinuidad del botón desplegable:** el popup nativo se adhiere a `0 px` del combo tapando su borde verde de foco, y el subcontrol `QComboBox::drop-down` mostraba saltos visuales de fondo/borde entre estados.

---

## Decisión

Reemplazar el desplegable nativo de los `QComboBox` no editables por un popup flotante vectorial dedicado:

- **`OnyxComboPopup` (`ui/widgets/onyx_combo_popup.py`):** widget flotante con `WA_TranslucentBackground` pintado directamente mediante `QPainter` con `Antialiasing`, tarjeta de esquinas redondeadas de `8 px` (`CARD_RADIUS_PX = 8.0`), borde vectorial de `1 px` sin `setMask` ni bordes dobles, y separación vertical de `4 px` (`POPUP_GAP_PX = 4`) respecto al `QComboBox`.
- **Integración global (`utils/wheel_guard.py` y `utils/theme.py`):** `ComboBoxWheelGuard` (instalado como event filter global) intercepta la apertura de los `QComboBox` no editables, ejecuta `configure_combobox_popup()` y delega el ciclo de vida del desplegable en `handle_combobox_popup_event()`.
- **Botón desplegable continuo (`utils/theme.py`):** `QComboBox::drop-down` se estiliza con fondo transparente continuo sin costuras ni bordes internos en todos los estados (normal, hover, foco, deshabilitado) y en ambos temas (Onyx oscuro y claro).

---

## Consecuencias y Trade-offs

### Positivas
- **Reutilización nativa del modelo y señales:** `OnyxComboPopup` comparte el `model()` del `QComboBox` y dispara la selección estándar (`setCurrentIndex` / señales nativas), sin requerir cambios en los paneles consumidores ni crear subclases específicas en cada formulario.
- **Desacoplamiento de internos de Qt:** elimina la dependencia frágil respecto a `QComboBoxPrivateContainer` y hacks de `setMask`.
- **Consistencia visual y cobertura:** garantiza bordes antialiaseados y tema reactivo en toda la suite, validado en `tests/ui/test_wave_b4_final_polish.py`.

### Trade-offs y mantenimiento
- **Dependencia del filtro global:** el comportamiento vectorial requiere mantener activo `ComboBoxWheelGuard` en la aplicación (`main.py` / `utils/wheel_guard.py`) para todos los `QComboBox` no editables.
- **Alcance acotado:** los `QComboBox` editables (si se introducen en el futuro) no son interceptados por este popup y requerirían soporte explícito de edición inline si se quisiera extenderles el componente.
