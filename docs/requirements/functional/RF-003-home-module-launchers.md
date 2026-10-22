# RF-003: Cuadrícula de Lanzadores Rápidos a Módulos Documentales

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-003-HOME-MODULE-LAUNCHERS |
| **Módulo / Subsistema** | Panel 0 (Home Dashboard) / Navegación |
| **Tipo de Requisito** | Funcional / UI |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/home_panel.py`, `ui/sidebar.py`, `ui/main_window.py` |

## 1. Declaración del Requerimiento
El sistema DEBE desplegar en el panel de inicio una cuadrícula reactiva de acceso directo a los 8 módulos principales de la suite (Unir, Dividir, Comprimir, Seguridad, Organizar, Convertir, Editor y Asistente IA), con iconos vectoriales de alta definición, títulos localizados, descripción de capacidad y microinteracciones de hover que transfieran el foco al panel correspondiente al hacer clic.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * El enrutador central `MainWindow` debe tener indexados los paneles en el `QStackedWidget` principal.
* **Entradas (Payload / Parámetros):**
  * Evento de clic sobre la tarjeta de módulo (`QuickCardWidget.clicked`).
  * Índice entero del panel destino (`1` a `9`).
* **Procesamiento Paso a Paso:**
  1. `HomePanel._build_quick_cards()` define la estructura de las 8 herramientas:
     - Unir (`fa5s.object-group`, acento `#3B82F6`) -> Panel 1.
     - Dividir (`fa5s.cut`, acento `#EF4444`) -> Panel 2.
     - Comprimir (`fa5s.compress-arrows-alt`, acento `#10B981`) -> Panel 3.
     - Seguridad (`fa5s.shield-alt`, acento `#8B5CF6`) -> Panel 4.
     - Organizar (`fa5s.th-large`, acento `#EC4899`) -> Panel 5.
     - Convertir (`fa5s.exchange-alt`, acento `#F59E0B`) -> Panel 6.
     - Editor (`fa5s.pen-nib`, acento `#06B6D4`) -> Panel 7.
     - Asistente IA (`fa5s.robot`, acento `#22C55E`) -> Panel 9.
  2. Al pulsar una tarjeta, se emite la señal `navigate_to_panel.emit(target_index)`.
  3. `MainWindow` captura la señal, sincroniza el botón activo en `Sidebar` y ejecuta `stacked_widget.setCurrentIndex(target_index)`.
* **Salidas y Postcondiciones:**
  * Transición de vista fluida al panel destino seleccionado con animación de estado activo en la barra lateral.

## 3. Manejo de Excepciones y Casos Borde
* **Índice de panel fuera de rango:** `MainWindow` valida contra `stacked_widget.count()`; si el índice es inválido, permanece en el Dashboard.
* **DPI alto o escalado de pantalla del 150%/200%:** Las tarjetas utilizan layouts flexibles `QGridLayout` con ancho mínimo de 220px y redimensionamiento automático.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Navegación a módulo de Seguridad):**
  * **GIVEN:** El usuario se encuentra en la pantalla de inicio.
  * **WHEN:** Hace clic en la tarjeta "Seguridad y Cifrado".
  * **THEN:** La interfaz transiciona al panel 4 (SecurityPanel) y la barra lateral marca como seleccionado el icono de Seguridad.
* **Escenario 2 (Feedback visual al pasar el cursor):**
  * **GIVEN:** El cursor del ratón ingresa en el área de una tarjeta.
  * **WHEN:** Ocurre el evento `enterEvent`.
  * **THEN:** El fondo de la tarjeta cambia a un tono más claro (`#27272A` en modo oscuro) y el borde se ilumina con el color de acento de la herramienta.

## 5. Trazabilidad de Código
* Clases / Funciones core: `ui.main_window.MainWindow._on_navigate_requested()`
* Archivos UI / Widgets: `ui.panels.home_panel.HomeCardWidget`, `ui.panels.home_panel.HomePanel.navigate_to_panel`
