# RNF-003: Empaquetado Binario Onedir y Distribución con Compresión LZMA2 Ultra

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RNF-003-BINARY-PACKAGING-LZMA2 |
| **Módulo / Subsistema** | Infraestructura de Release / Instalador Inno Setup |
| **Tipo de Requisito** | No Funcional / Despliegue & Distribución |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `SupraPDF_Studio.spec`, `installer/setup.iss` |

## 1. Declaración del Requerimiento
El sistema DEBE empaquetarse en una distribución binaria autocontenida de arquitectura x64 para Windows utilizando PyInstaller en modo Onedir (congelando dependencias de Python 3.11, librerías Qt6 y binarios C++ de MuPDF y QPDF), y distribuirse a través de un instalador profesional compilado con Inno Setup 6 utilizando compresión sólida ultra `lzma2/ultra64`, permitiendo instalación en espacio de usuario sin requerir elevación obligatoria de privilegios de administrador.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Entorno de desarrollo con PyInstaller e Inno Setup 6 (`ISCC.exe`) instalados.
* **Restricciones Técnicas de Empaquetado:**
  1. **Especificación PyInstaller (`SupraPDF_Studio.spec`):**
     - Recolecta activos de interfaz (`assets/`), catálogos de traducción (`locales/`) y documentación (`docs/`).
     - Declara módulos ocultos (*hidden imports*): `qtawesome`, `fitz`, `pikepdf`, `docx`, `openpyxl`, `pptx`, `markdown`.
     - Genera distribución en carpeta `dist/SupraPDF_Studio/`.
  2. **Script de Instalador (`installer/setup.iss`):**
     - `AppName = "SupraPDF Studio"` y `AppVerName = "SupraPDF Studio"` (sin versiones en el registro de aplicaciones de Windows).
     - `PrivilegesRequired = lowest`: Instalación estándar bajo `%LOCALAPPDATA%\Programs\SupraPDF Studio` sin necesidad de permisos de Administrador, con opción de elevación (`PrivilegesRequiredOverridesAllowed=dialog`).
     - Algoritmo de compresión: `Compression=lzma2/ultra64` y `SolidCompression=yes`.
     - Accesos directos limpios en el Menú Inicio (`{autoprograms}\SupraPDF Studio.lnk`) y Escritorio opcional.
     - Soporte multilingüe en el asistente de instalación para los 6 idiomas.
* **Salidas y Postcondiciones:**
  * Instalador ejecutable único `SupraPDF_Studio_Setup_v1.0.2.exe` con peso contenido (~103 MB).

## 3. Manejo de Excepciones y Casos Borde
* **Instalación sobre una versión previa (Upgrade):** Se declara un identificador único `AppId={{C6B5E86E-A2E8-49A4-BD8C-8D4C868C697F}` que detecta instalaciones previas y actualiza los binarios limpiamente sin corromper la configuración del usuario.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Instalación limpia en cuenta de usuario estándar):**
  * **GIVEN:** Un usuario sin privilegios de administrador en Windows 11.
  * **WHEN:** Ejecuta `SupraPDF_Studio_Setup_v1.0.2.exe`.
  * **THEN:** La instalación culmina sin solicitar contraseña de UAC y crea los accesos directos funcionales.
* **Escenario 2 (Ejecución standalone de arranque rápido):**
  * **GIVEN:** La aplicación instalada en disco.
  * **WHEN:** Se pulsa el acceso directo.
  * **THEN:** El proceso `SupraPDF_Studio.exe` inicia la interfaz gráfica en menos de 2.0 segundos en almacenamiento SSD.

## 5. Trazabilidad de Código
* Archivos de especificación: `SupraPDF_Studio.spec`
* Archivos de compilación de instalador: `installer/setup.iss`
