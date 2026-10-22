# RF-040: Cifrado Criptográfico Militar AES-256 con Separación de Roles

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-040-AES256-ENCRYPTION |
| **Módulo / Subsistema** | Panel 4 (Security Panel) / Core Security |
| **Tipo de Requisito** | Funcional / Criptografía |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/security_panel.py`, `core/security.py`, `core/worker.py` |

## 1. Declaración del Requerimiento
El sistema DEBE implementar cifrado simétrico conforme a la norma ISO 32000 (PDF 2.0 / Adobe ExtensionLevel 3) utilizando el algoritmo AES-256 (Advanced Encryption Standard con longitud de clave de 256 bits), soportando de forma diferenciada la contraseña de apertura (Usuario) y la contraseña de permisos administrativos (Propietario), con control granular sobre impresión, copia de contenido y modificación.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Archivo PDF no cifrado o con permisos válidos cargado en el panel.
  * Al menos una contraseña especificada (usuario o propietario).
* **Entradas (Payload / Parámetros):**
  * `input_path: str`: Ruta al PDF de origen.
  * `output_path: str`: Ruta del PDF protegido resultante.
  * `user_password: str`: Clave requerida para abrir y leer el archivo.
  * `owner_password: str`: Clave requerida para modificar permisos o descifrar.
  * `permissions: dict`: Diccionario con banderas booleanas (`allow_printing`, `allow_copying`, `allow_annotating`, `allow_modifying`).
* **Procesamiento Paso a Paso:**
  1. `SecurityPanel` valida que la confirmación de contraseña coincida exactamente con la original.
  2. Construye la máscara de permisos PDF estándar (`P` flags) calculada a partir de los booleanos.
  3. En `core.security.encrypt_pdf()`:
     - Utiliza `pikepdf.Pdf.open(input_path)`.
     - Configura el objeto de cifrado:
       ```python
       encryption = pikepdf.Encryption(
           user=user_password,
           owner=owner_password,
           R=6, # AES-256 (Revision 6)
           allow=pikepdf.Permissions(printing=perm_print, extraction=perm_copy, modify_annotation=perm_annot)
       )
       ```
     - Guarda el documento cifrado: `pdf.save(output_path, encryption=encryption)`.
     - Cierra el contexto liberando punteros C++.
  4. Sanitiza inmediatamente las contraseñas en memoria de la UI limpiando los campos `QLineEdit`.
* **Salidas y Postcondiciones:**
  * Documento PDF cifrado con AES-256 que solicita autenticación al abrirse en cualquier visor estándar.

## 3. Manejo de Excepciones y Casos Borde
* **Ambas contraseñas vacías:** La interfaz bloquea el botón "Cifrar" y resalta los campos requeridos.
* **Contraseñas idénticas (Usuario == Propietario):** El estándar PDF desaconseja claves iguales; el sistema advierte al usuario sugiriendo contraseñas distintas para evitar que el lector adquiera permisos de edición automáticamente.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Cifrado con contraseña de usuario nominal):**
  * **GIVEN:** Un documento "Contrato_Confidencial.pdf".
  * **WHEN:** Se asigna la clave "Segura2026*" como contraseña de usuario y se procesa.
  * **THEN:** Al abrir el archivo generado en Adobe Acrobat o Chrome, se bloquea la vista y se solicita la contraseña.
* **Escenario 2 (Restricción de copiado e impresión):**
  * **GIVEN:** Un documento con contraseña de propietario y permisos de copia desactivados.
  * **WHEN:** Un usuario abre el documento con clave de lectura e intenta seleccionar texto para copiar.
  * **THEN:** La opción de copiado del visor se encuentra deshabilitada.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.security.encrypt_pdf()`, `core.security.calculate_permissions()`
* Archivos UI / Widgets: `ui.panels.security_panel.SecurityPanel.txt_user_pass`, `ui.panels.security_panel.SecurityPanel.chk_allow_print`
