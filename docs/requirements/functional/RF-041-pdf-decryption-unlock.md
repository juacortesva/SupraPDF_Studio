# RF-041: Descifrado y Remoción Definitiva de Permisos de Seguridad

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-041-PDF-DECRYPTION-UNLOCK |
| **Módulo / Subsistema** | Panel 4 (Security Panel) / Core Security |
| **Tipo de Requisito** | Funcional / Criptografía |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/security_panel.py`, `core/security.py` |

## 1. Declaración del Requerimiento
El sistema DEBE permitir a los usuarios propietarios de un documento PDF protegido desbloquearlo y remover de forma permanente tanto las contraseñas de apertura como las restricciones de permisos, mediante el ingreso de la clave legítima correspondiente, generando una copia desprotegida estándar.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Documento PDF protegido cargado en la herramienta.
  * El usuario conoce la contraseña de apertura o de propietario.
* **Entradas (Payload / Parámetros):**
  * `input_path: str`: Ruta al PDF protegido.
  * `password: str`: Contraseña ingresada por el usuario.
  * `output_path: str`: Ruta del archivo desbloqueado.
* **Procesamiento Paso a Paso:**
  1. El sistema detecta la protección del archivo mediante `pikepdf.Pdf.open(input_path)` o `fitz.open(input_path)`.
  2. Si requiere autenticación, habilita el campo de ingreso de contraseña en el panel de descifrado.
  3. En `core.security.decrypt_pdf()`:
     - Intenta abrir con la clave provista: `pdf = pikepdf.Pdf.open(input_path, password=password)`.
     - Si la clave es válida, genera una copia sin especificar objeto de cifrado:
       `pdf.save(output_path)` (lo que remueve el diccionario `/Encrypt`).
     - Cierra el objeto `pdf`.
  4. Notifica la finalización exitosa y ofrece abrir el documento desprotegido.
* **Salidas y Postcondiciones:**
  * Documento PDF estándar 100% libre de restricciones criptográficas.

## 3. Manejo de Excepciones y Casos Borde
* **Contraseña incorrecta:** pikepdf lanza `pikepdf.PasswordError`; el sistema captura la excepción, mantiene la interfaz intacta y notifica: *"Contraseña incorrecta. Por favor intente nuevamente."*.
* **Archivo corrupto con encabezado de cifrado dañado:** Se ofrece la opción de derivar el archivo a la herramienta de Reparación XRef (RF-043).

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Desbloqueo exitoso con contraseña correcta):**
  * **GIVEN:** Un archivo protegido con contraseña "Clave123".
  * **WHEN:** El usuario introduce "Clave123" y pulsa "Desbloquear".
  * **THEN:** Se genera un nuevo archivo PDF que abre directamente en cualquier lector sin requerir clave alguna.
* **Escenario 2 (Fallo con contraseña errónea):**
  * **GIVEN:** Un archivo protegido.
  * **WHEN:** Se introduce "ClaveErronea".
  * **THEN:** No se escribe ningún archivo en disco y el campo de contraseña se resalta en rojo.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.security.decrypt_pdf()`
* Archivos UI / Widgets: `ui.panels.security_panel.SecurityPanel._start_decrypt()`
