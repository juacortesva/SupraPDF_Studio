# ADR-003: Empaquetado y Distribución Nativa en Windows mediante Inno Setup y PyInstaller

**Estado:** Aceptado  
**Fecha:** 2026-10-20  
**Autor:** Juan Cortés  
**Contexto Técnico:** Distribución, Empaquetado y CI/CD en Windows  

---

### Contexto y Problema
La distribución de aplicaciones Python a usuarios finales en entornos Windows presenta desafíos críticos:
1. **Dependencia de Entorno:** Exigir a los usuarios instalar Python, bibliotecas pip y dependencias nativas en C (MuPDF, QPDF) genera fricción inaceptable y soporte técnico recurrente.
2. **Archivos ZIP Sueltos:** Distribuir una carpeta comprimida con ejecutables y DLLs expone archivos internos a manipulación accidental, no asocia extensiones de archivo, no crea accesos directos en el Menú Inicio y genera alertas de seguridad en Windows Defender.
3. **Microsoft Store / MSIX:** Proceso de empaquetado y certificación engorroso, que introduce restricciones de sandbox que limitan el acceso flexible al sistema de archivos del usuario.

---

### Decisión de Arquitectura
Adoptar una cadena de empaquetado de dos fases: **PyInstaller (`onedir`) + Inno Setup Compiler (`iscc`)**:
1. **Fase 1 (PyInstaller `onedir`):**
   - Compilación del código fuente y dependencias C/C++ en un directorio autocontenido (`dist/SupraPDF_Studio/`).
   - Inclusión de metadatos de versión, iconos `.ico` (incluyendo la suite de tareas JumpList) y recursos de tipografía/iconos (`qtawesome`).
2. **Fase 2 (Inno Setup Installer):**
   - Creación del script `installer/setup.iss` parametrizado con metadatos oficiales del autor (Juan Cortés), compresión sólida `lzma2/ultra64` y directiva `PrivilegesRequired=lowest`.
   - Generación de un único ejecutable `SupraPDF_Studio_Setup_vX.X.X.exe`.
   - Creación automática de accesos directos en el Menú Inicio, opción de icono en el Escritorio y desinstalador limpio en el Panel de Control de Windows.
3. **Automatización en CI/CD:**
   - Integración directa en el flujo de GitHub Actions (`.github/workflows/build.yml`) en ejecutores `windows-latest` con subida automática de artefactos y publicación de Releases.

---

### Consecuencias

#### Positivas:
- **Instalación Profesional y Confiable:** Asistente de instalación estándar en Windows familiar para usuarios corporativos.
- **Sin Requisitos de Administrador Obligatorios:** Con `PrivilegesRequired=lowest`, usuarios en entornos corporativos con privilegios restringidos pueden instalar la aplicación en su directorio de usuario (`AppData\Local\Programs`) sin intervención de TI.
- **Compresión de Alto Nivel:** El algoritmo `lzma2/ultra64` reduce el tamaño del instalador final a menos de la mitad del árbol de archivos en crudo.

#### Negativas / Mitigaciones:
- **Tiempo de Compilación en CI:** El empaquetado en dos etapas añade de 2 a 3 minutos al flujo de integración continua.
- *Mitigación:* Se optimizaron las exclusiones en el archivo `.spec` de PyInstaller para no empaquetar módulos innecesarios de testing o desarrollo.
