# SYS-001: Ventana Frameless Fluent con Soporte Nativo para Windows Aero Snap

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | SYS-001-WIN32-FRAMELESS-AERO-SNAP |
| **Módulo / Subsistema** | Subsistema de Ventana Principal / Integración Win32 |
| **Tipo de Requisito** | Integración SO / Sistema |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/main_window.py`, `utils/win32_frameless.py` |

## 1. Declaración del Requerimiento
El sistema DEBE implementar una ventana principal de aplicación personalizada sin el marco estándar tosco de Windows (Frameless Window), preservando íntegramente todas las capacidades nativas del Administrador de Ventanas del Escritorio (DWM), incluyendo el acoplamiento magnético a bordes y cuadrantes (Windows Aero Snap / Snap Layouts en Windows 11 `Win+Z`), sombras nativas del sistema, animaciones de maximizar/restaurar y redimensionamiento bidireccional suave en los 8 bordes y esquinas.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Ejecución en sistema operativo Windows 10 (Build 1903+) o Windows 11 de 64 bits.
* **Entradas (Payload / Parámetros):**
  * Mensajes del bucle de mensajes nativo de Windows: `WM_NCHITTEST`, `WM_NCCALCSIZE`, `WM_GETMINMAXINFO`.
* **Procesamiento Paso a Paso:**
  1. `MainWindow` hereda o implementa el interceptor `nativeEvent(eventType, message)`:
     - En plataformas Win32, desempaqueta la estructura `MSG` (`ctypes.wintypes.MSG`).
  2. Al recibir `WM_NCCALCSIZE`:
     - Retorna `0` cuando `wParam == True`, indicando a Windows que el área cliente ocupa el 100% de la ventana sin barra de título nativa.
  3. Al recibir `WM_NCHITTEST`:
     - Extrae las coordenadas del cursor del ratón en espacio de pantalla: `(x, y) = GET_X_LPARAM(lParam), GET_Y_LPARAM(lParam)`.
     - Calcula una zona magnética perimetral de 8 píxeles (`RESIZE_BORDER = 8`).
     - Si el cursor se ubica en las esquinas o bordes, retorna los códigos nativos correspondientes:
       `HTTOPLEFT`, `HTTOPRIGHT`, `HTBOTTOMLEFT`, `HTBOTTOMRIGHT`, `HTLEFT`, `HTRIGHT`, `HTTOP`, `HTBOTTOM`.
     - Si el cursor está en el encabezado superior y no sobre un botón interactivo, retorna `HTCAPTION`, permitiendo arrastrar la ventana y activar Aero Snap hacia el borde superior.
  4. Habilita sombras DWM invocando `DwmExtendFrameIntoClientArea` con márgenes mínimos de 1 píxel.
* **Salidas y Postcondiciones:**
  * Ventana moderna con estética Fluent sin marco clásico, pero con comportamiento físico 100% nativo de Windows.

## 3. Manejo de Excepciones y Casos Borde
* **Ejecución en sistemas multi-monitor con diferente factor de escala DPI (ej. 100% y 150%):** Se maneja `WM_DPICHANGED` para reajustar los offsets y fuentes sin distorsión.
* **Maximizado que cubre la barra de tareas:** `WM_GETMINMAXINFO` restringe el área máxima de trabajo (`SPI_GETWORKAREA`) impidiendo que la ventana tape la barra de tareas de Windows.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Snap magnético con atajo de teclado):**
  * **GIVEN:** La ventana principal está en estado normal flotante.
  * **WHEN:** El usuario presiona `Win + Flecha Derecha`.
  * **THEN:** La ventana se acopla inmediatamente a la mitad derecha de la pantalla y DWM muestra el selector de ventanas restantes.
* **Escenario 2 (Redimensionamiento diagonal suave):**
  * **GIVEN:** El cursor se sitúa en la esquina inferior derecha de la ventana.
  * **WHEN:** Cambia el cursor al icono de redimensionamiento diagonal y se arrastra.
  * **THEN:** La ventana cambia de tamaño fluidamente sin parpadeos negros.

## 5. Trazabilidad de Código
* Clases / Funciones core: `utils.win32_frameless.FramelessWindowMixin.nativeEvent()`
* Archivos UI / Widgets: `ui.main_window.MainWindow`
