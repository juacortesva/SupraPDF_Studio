# RF-102: Gestión Centralizada de Directorios de Salida Globales y por Categoría

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-102-OUTPUT-DIRECTORY-MANAGEMENT |
| **Módulo / Subsistema** | Panel 10 (Settings Panel) / Core Settings |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/settings_panel.py`, `core/settings_manager.py`, `ui/output_name_widget.py` |

## 1. Declaración del Requerimiento
El sistema DEBE permitir a los usuarios definir y gestionar la ubicación de almacenamiento para los documentos procesados, soportando una carpeta de salida global predeterminada (por defecto la carpeta `Descargas` del usuario) o la organización automática segregada en subcarpetas por categoría funcional (`PDFs`, `Conversiones`, `Imagenes`), permitiendo además personalizar las plantillas dinámicas de nombramiento de archivos.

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
* **Salidas y Postcondiciones:**
  * Archivos guardados de forma predecible y organizada en la ruta elegida por el usuario.

## 3. Manejo de Excepciones y Casos Borde
* **Directorio en unidad extraíble desconectada (ej. pendrive USB retirado):** `SettingsManager` detecta la inaccesibilidad y aplica fallback automático a `Path.home() / "Downloads"` con notificación informativa.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Cambio de carpeta global de descargas):**
  * **GIVEN:** La ruta predeterminada es `Downloads/`.
  * **WHEN:** El usuario selecciona `D:\Proyectos\PDF_Finales`.
  * **THEN:** Las operaciones subsiguientes proponen automáticamente la nueva ruta en el selector de salida.
* **Escenario 2 (Nombramiento con plantilla dinámica con fecha):**
  * **GIVEN:** Plantilla `{original}_{action}_{date}`.
  * **WHEN:** Se comprime el archivo "Memoria.pdf" el 21 de octubre de 2026.
  * **THEN:** El nombre propuesto por defecto es `Memoria_comprimido_20261021.pdf`.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.settings_manager.SettingsManager.get_effective_output_dir()`
* Archivos UI / Widgets: `ui.panels.settings_panel.SettingsPanel.txt_global_path`, `ui.output_name_widget.OutputNameWidget`
