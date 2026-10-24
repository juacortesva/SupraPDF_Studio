# SYS-001: Ventana Frameless Fluent con Soporte Nativo para Windows Aero Snap y Escalado High-DPI

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | SYS-001-WIN32-FRAMELESS-AERO-SNAP |
| **Módulo / Subsistema** | Subsistema de Ventana Principal / Integración Win32 |
| **Tipo de Requisito** | Integración SO / Sistema |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado (v1.0.3 Verdant) |
| **Componentes Relacionados** | `ui/main_window.py`, `utils/win32_frameless.py` |

## 1. Declaración del Requerimiento
El sistema DEBE implementar una ventana principal de aplicación personalizada sin el marco estándar tosco de Windows (Frameless Window), preservando íntegramente todas las capacidades nativas del Administrador de Ventanas del Escritorio (DWM), incluyendo el acoplamiento magnético a bordes y cuadrantes (Windows Aero Snap / Snap Layouts en Windows 11 `Win+Z`), sombras nativas del sistema, animaciones de maximizar/restaurar y redimensionamiento bidireccional suave en los 8 bordes y esquinas, garantizando precisión milimétrica de hit-testing en pantallas de portátiles y entornos multi-monitor bajo factores de escala High-DPI (125%, 150%, 175%, 200%).

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Ejecución en sistema operativo Windows 10 (Build 1903+) o Windows 11 de 64 bits.
* **Entradas (Payload / Parámetros):**
  * Mensajes del bucle de mensajes nativo de Windows: `WM_NCHITTEST`, `WM_NCCALCSIZE`, `WM_GETMINMAXINFO`, `WM_DPICHANGED`.
* **Procesamiento Paso a Paso:**
  1. `MainWindow` implementa el interceptor de eventos de bajo nivel `nativeEvent(eventType, message)`:
     - En plataformas Win32, desempaqueta la estructura `MSG` (`ctypes.wintypes.MSG`).
  2. Al recibir `WM_NCCALCSIZE`:
     - Retorna `0` cuando `wParam == True`, indicando a Windows que el área cliente ocupa el 100% de la ventana sin la barra de título nativa clásica.
  3. Al recibir `WM_NCHITTEST`:
     - Extrae las coordenadas físicas absolutas del cursor en espacio de pantalla: `(x, y) = GET_X_LPARAM(lParam), GET_Y_LPARAM(lParam)`.
     - Obtiene el rectángulo físico de la ventana mediante `ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))`.
     - Obtiene el factor de escala DPI del monitor activo a través de `dpr = self.devicePixelRatioF()`.
     - Transforma las coordenadas físicas a espacio lógico de Qt: `local_pt = QPoint(int((x - win_rect.left) / dpr), int((y - win_rect.top) / dpr))`.
     - **Precedencia Estricta de Controles Interactivos:** Si el cursor se ubica sobre widgets hijos interactivos (botones de minimizar/maximizar/cerrar, menús desplegables `QMenu`, barra de búsqueda, tarjetas de acción o lienzos), retorna inmediatamente `HTCLIENT`, garantizando la captura de clics y hover del mouse.
     - **Detección Perimetral de Redimensionamiento:** Si la ventana no está maximizada, evalúa una franja perimetral de 8 píxeles (`RESIZE_BORDER = 8`). Si el cursor se ubica en los extremos, retorna el identificador Win32 correspondiente:
       `HTTOPLEFT`, `HTTOPRIGHT`, `HTBOTTOMLEFT`, `HTBOTTOMRIGHT`, `HTLEFT`, `HTRIGHT`, `HTTOP`, `HTBOTTOM`.
     - **Zona de Arrastre de Título:** Si el cursor se encuentra en la cabecera superior (`AntigravityDualHeader`) y fuera de controles interactivos, retorna `HTCAPTION`, permitiendo arrastrar la ventana y disparar Aero Snap / Snap Assist hacia el borde superior.
  4. Habilita sombras DWM invocando `DwmExtendFrameIntoClientArea` con márgenes mínimos de 1 píxel.
* **Salidas y Postcondiciones:**
  * Ventana moderna con estética Fluent sin marco clásico, pero con comportamiento físico 100% nativo de Windows y sin interferencia de cursores en el espacio cliente.

## 3. Manejo de Excepciones y Casos Borde
* **Pantallas de Portátil y Entornos Multi-Monitor High-DPI (125%, 150%, 175%, 200%):** La normalización física-a-lógica mediante `GetWindowRect` y `devicePixelRatioF()` previene el desfasaje del bounding box que en versiones previas hacía que el centro de la interfaz se interpretara como borde de redimensionamiento.
* **Maximizado que cubre la barra de tareas:** `WM_GETMINMAXINFO` restringe el área máxima de trabajo (`SPI_GETWORKAREA`) impidiendo que la ventana tape la barra de tareas de Windows.
* **Cambio Dinámico de Monitor (DPI Dinámico):** Al mover la ventana entre un monitor 4K al 200% y una pantalla integrada al 125%, `devicePixelRatioF()` se actualiza reactivamente manteniendo la precisión de los bordes.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Snap magnético con atajo de teclado):**
  * **GIVEN:** La ventana principal está en estado normal flotante.
  * **WHEN:** El usuario presiona `Win + Flecha Derecha`.
  * **THEN:** La ventana se acopla inmediatamente a la mitad derecha de la pantalla y DWM muestra el selector de ventanas restantes.
* **Escenario 2 (Redimensionamiento diagonal perimetral suave):**
  * **GIVEN:** El cursor se sitúa en los 8 píxeles perimetrales de la esquina inferior derecha de la ventana.
  * **WHEN:** Cambia el cursor al icono de redimensionamiento diagonal y se arrastra.
  * **THEN:** La ventana cambia de tamaño fluidamente sin parpadeos ni deformaciones visuales.
* **Escenario 3 (Precisión de hit-testing en pantallas High-DPI de portátiles):**
  * **GIVEN:** La aplicación se ejecuta en una pantalla de portátil con escalado del 125% o 150% de Windows.
  * **WHEN:** El usuario mueve el cursor por el centro de la pantalla, interactúa con tarjetas del Home Dashboard, pulsa botones de la barra de título o manipula menús.
  * **THEN:** El sistema responde como área cliente (`HTCLIENT`), mostrando cursores normales de flecha o puntero y permitiendo hacer clic en todos los controles sin que aparezcan cursores de redimensionamiento de ventana.

## 5. Trazabilidad de Código
* Clases / Funciones core: `ui.main_window.MainWindow.nativeEvent()`, `utils.win32_frameless.FramelessWindowMixin`
* Archivos UI / Widgets: `ui.main_window.MainWindow`, `ui.header.AntigravityDualHeader`
