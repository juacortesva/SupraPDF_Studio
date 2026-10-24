# RF-102: Gestión Centralizada de Directorios de Salida y Aislamiento de Flujos

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-102-OUTPUT-DIRECTORY-MANAGEMENT |
| **Módulo / Subsistema** | Panel 10 (Settings Panel) / Core Settings |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado (v1.0.3 Verdant) |
| **Componentes Relacionados** | `ui/panels/settings_panel.py`, `core/settings_manager.py`, `ui/output_name_widget.py`, `utils/helpers.py` |

## 1. Declaración del Requerimiento
El sistema DEBE permitir a los usuarios definir y gestionar la ubicación de almacenamiento para los documentos procesados, soportando una carpeta de salida global predeterminada (por defecto la carpeta `Descargas` del usuario) o la organización automática segregada en subcarpetas por categoría funcional (`PDFs`, `Conversiones`, `Imagenes`), permitiendo además personalizar las plantillas dinámicas de nombramiento de archivos, garantizando un **aislamiento bidireccional estricto** entre las carpetas de lectura de insumos (`get_default_open_dir()`) y las carpetas de destino de exportación.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Permisos de escritura en el sistema de archivos del usuario.
* **Entradas (Payload / Parámetros):**
  * `output_mode: str`: "global" o "by_category".
  * `global_output_dir: str`: Ruta absoluta seleccionada mediante `QFileDialog`.
  * `category_dirs: dict`: Mapeo de rutas específicas por categoría (`{"pdf": "...", "conversion": "...", "image": "..."}`).
  * `naming_pattern: str`: Plantilla que soporte `{original}`, `{action}`, `{date}`, `{time}`.
* **Procesamiento Paso a Paso:**
  1. El usuario modifica las rutas en `SettingsPanel` o pulsa "Examinar...".
  2. Al validar la ruta elegida:
     - Comprueba que la carpeta exista o pueda ser creada (`os.makedirs(path, exist_ok=True)`).
     - Comprueba permisos de escritura escribiendo y borrando un archivo temporal `.tmp`.
  3. Guarda las preferencias en `SettingsManager`.
  4. Cuando cualquier módulo genera un archivo:
     - El componente `OutputNameWidget` consulta `SettingsManager.get_effective_output_dir(category)`.
     - Resuelve el nombre dinámico evaluando la plantilla configurada.
  5. **Aislamiento Arquitectónico de Entrada vs. Salida:**
     - La función `utils.helpers.get_default_open_dir()` únicamente provee rutas iniciales para diálogos de **lectura / apertura** (`QFileDialog.getOpenFileName`).
     - Las rutas de **exportación y guardado** (`QFileDialog.getExistingDirectory`, `QFileDialog.getSaveFileName`) inician siempre en el directorio de salida efectivo configurado en `SettingsManager` o sobrescrito temporalmente en la herramienta, impidiendo que la selección de un archivo de entrada altere el destino de exportación.
* **Salidas y Postcondiciones:**
  * Archivos guardados de forma predecible y organizada en la ruta elegida por el usuario, sin interferencia cruzada con las carpetas de lectura.

## 3. Manejo de Excepciones y Casos Borde
* **Directorio en unidad extraíble desconectada (ej. pendrive USB retirado):** `SettingsManager` detecta la inaccesibilidad y aplica fallback automático a `Path.home() / "Downloads"` con notificación informativa.
* **Sobrescritura puntual por herramienta:** Si el usuario pulsa "Cambiar carpeta..." en `OutputNameWidget` dentro de un panel operativo, la ruta de salida se actualiza para esa operación puntual sin sobreescribir la preferencia global configurada en `SettingsManager`.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Cambio de carpeta global de exportación):**
  * **GIVEN:** La ruta predeterminada es `Downloads/`.
  * **WHEN:** El usuario selecciona `D:\Proyectos\PDF_Finales` en Configuración.
  * **THEN:** Las operaciones subsiguientes proponen automáticamente la nueva ruta en el selector de salida de todos los paneles operativos.
* **Escenario 2 (Nombramiento con plantilla dinámica con fecha):**
  * **GIVEN:** Plantilla `{original}_{action}_{date}`.
  * **WHEN:** Se comprime el archivo "Memoria.pdf" el 21 de octubre de 2026.
  * **THEN:** El nombre propuesto por defecto es `Memoria_comprimido_20261021.pdf`.
* **Escenario 3 (Aislamiento estricto de entrada vs. salida):**
  * **GIVEN:** La carpeta global de salida configurada es `D:\MisPDFs_Terminados`.
  * **WHEN:** El usuario abre un archivo desde `C:\Usuarios\Juan\Desktop\Entradas` mediante el selector de apertura.
  * **THEN:** El cuadro de diálogo de apertura memoriza `C:\Usuarios\Juan\Desktop\Entradas` para futuras lecturas, pero el panel operativo y el diálogo de guardado mantienen intacta `D:\MisPDFs_Terminados` como destino de salida.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.settings_manager.SettingsManager.get_effective_output_dir()`, `utils.helpers.get_default_open_dir()`, `utils.helpers.remember_last_open_dir()`
* Archivos UI / Widgets: `ui.panels.settings_panel.SettingsPanel.txt_global_path`, `ui.output_name_widget.OutputNameWidget`
