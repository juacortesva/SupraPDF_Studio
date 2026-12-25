# ADR-023: Migración Integral a Licencia GNU AGPL-3.0-only y Transparencia del Evento Anónimo de Instalación

**Estado:** Aceptado  
**Fecha:** 2026-12-25  
**Decisión Atómica Asociada:** `LEGAL-001`  
**Resolución:** Alternativa A (Migrar a `GNU AGPL-3.0-only`, conservar `PyMuPDF`/`pdf2docx`, retirar `bin/tesseract/` y documentar el evento único del instalador)  
**Requisitos Vinculados:** `RNF-01` (Privacidad y Cero Telemetría en la Aplicación), `REL01` (Empaquetado y Distribución), `DOC04` (Documentación Legal y Bitácora)  
**Autor:** Juan David Cortés Vaca (`juacortesva`)  

---

### Contexto y Problema
La auditoría de licencias de `SupraPDF Studio` (`v1.1.0 Onyx`) identificó tres inconsistencias legales y técnicas críticas:

1. **Contradicción de licencias propias (`MIT` vs. `EULA` comercial cerrada):** Mientras `LICENSE` y `LICENSE_*.txt` declaraban licencia permisiva `MIT`, archivos como `README.md`, `ui/about_dialog.py`, `version_info.txt`, `docs/planning_v1.1.0/07_PLAN_CALIDAD_PRUEBAS_Y_METRICAS.md` y los archivos huérfanos `installer/terms_*.txt` hacían referencia a una `EULA` comercial cerrada o a `"All rights reserved"`.
2. **Conflicto copyleft con `PyMuPDF 1.28.2`:** La aplicación depende directamente de `PyMuPDF` (`mupdfcpp64.dll`), distribuido bajo licencia dual **GNU AGPL-3.0** o licencia comercial de Artifex. Distribuir binarios de `SupraPDF Studio` bajo `MIT` o una `EULA` cerrada sin licencia comercial de Artifex incumplía los términos copyleft de `AGPL-3.0`.
3. **Residuo binario engañoso en `bin/tesseract/` y falta de transparencia en el instalador:** El repositorio aún contenía `bin/tesseract/tesseract.exe` (un stub empaquetado con `PyMuPDF` embebido, ~58 MB en `bin/tesseract/`), `stub_tesseract.py` y `tessdata/`, pese a que el OCR ya migró a `Windows.Media.Ocr` (`winsdk`). Además, era necesario documentar explícitamente la distinción entre la aplicación de escritorio (`SupraPDF_Studio.exe`, 100% offline y sin telemetría) y el único evento HTTP anónimo enviado por `installer/setup.iss` (`GA4 Measurement Protocol`).

---

### Alternativas Evaluadas

#### Alternativa A: Migrar a `GNU AGPL-3.0-only` Conservando `PyMuPDF` y `pdf2docx`
1. **Descripción técnica:** Adoptar oficialmente la licencia **GNU Affero General Public License v3.0 (`GNU AGPL-3.0-only`)** con el texto oficial íntegro en `LICENSE`, unificar `LICENSE_*.txt` (raíz e `installer/`), eliminar los `installer/terms_*.txt` huérfanos, retirar `bin/tesseract/`, publicar `THIRD_PARTY_NOTICES.md` y transparentar el ping anónimo del instalador en `PRIVACY.md` y `TERMS_AND_PRIVACY*.md`.
2. **Ventajas:** Cumplimiento legal inmediato y total con `PyMuPDF` (`AGPL-3.0`), `PySide6`/`shiboken6`/`img2pdf` (`LGPL-3.0`), `pikepdf` (`MPL-2.0`) y `pdf2docx` (`MIT`); cero riesgo de regresiones en las herramientas PDF; mantiene la integridad arquitectónica de `v1.1.0 Onyx`.
3. **Desventajas:** Exige publicar el código fuente correspondiente bajo `GNU AGPL-3.0-only` y actualizar los metadatos en canales de distribución externos (p. ej., `winget-pkgs`).
4. **Coste y esfuerzo:** Bajo (S). Cambios focalizados en documentación, licencias, `AboutDialog`, `SupraPDF_Studio.spec` y limpieza de residuos.
5. **Impacto en arquitectura:** Positivo. Elimina deuda legal y ~58 MB de binarios innecesarios sin alterar los motores PDF ni el OCR nativo (`winsdk`).
6. **Privacidad y Offline:** `SupraPDF_Studio.exe` permanece 100% offline y sin telemetría en tiempo de ejecución; el instalador conserva un único evento anónimo (`installer_completed`) sin datos personales.

#### Alternativa B: Cerrar el Código Fuente y Reemplazar `PyMuPDF`
1. **Descripción técnica:** Mantener un modelo propietario/cerrado reescribiendo todo el acceso a PDF para eliminar `PyMuPDF` y sus dependencias transitivas (`pdf2docx`).
2. **Ventajas:** Permitiría retener una `EULA` cerrada sin obligación de abrir el código fuente.
3. **Desventajas:** Impacta directamente **30 archivos de producción**, con riesgo técnico crítico y pérdida o degradación de capacidades clave como `pdf2docx`, `apply_redactions()`, `find_tables()`, `fitz.Story` y el motor de edición vectorial `core/editor.py`.
4. **Coste y esfuerzo:** Muy Alto (XL). Equivalente a una reescritura mayor del núcleo con alto riesgo de regresiones.
5. **Impacto en arquitectura:** Severo y desestabilizador; inviable para el ciclo `v1.1.0 Onyx`.

#### Alternativa C: Adquirir Licencia Comercial de Artifex para `PyMuPDF`
1. **Descripción técnica:** Pagar una licencia comercial OEM/ISV a Artifex Software para distribuir `PyMuPDF` bajo términos propietarios cerrados.
2. **Ventajas:** Evita la reescritura técnica de la Alternativa B.
3. **Desventajas:** Coste recurrente desproporcionado para un proyecto independiente y gratuito; además, no resuelve la contradicción histórica `MIT` vs. `EULA` ni la higiene de `THIRD_PARTY_NOTICES.md`.
4. **Coste y esfuerzo:** Alto coste económico recurrente.

---

### Tabla Comparativa Multicriterio

| Criterio de Evaluación | Alternativa A (`GNU AGPL-3.0-only`) | Alternativa B (Reemplazar `PyMuPDF`) | Alternativa C (Licencia Artifex) |
| :--- | :---: | :---: | :---: |
| **Cumplimiento Legal Inmediato** | **Total (100% compatible)** | Diferido hasta reescritura | Total (bajo contrato) |
| **Riesgo de Regresión Funcional** | **Nulo** | Crítico (30 archivos / `editor.py`) | Nulo |
| **Coste Económico** | **\$0** | Muy alto (tiempo ingeniería) | Alto (tarifa comercial) |
| **Higiene y Transparencia** | **Máxima (`THIRD_PARTY_NOTICES.md`)** | Parcial | Parcial |
| **Viabilidad Inmediata** | **Óptima** | Inviable a corto plazo | No justificada |

---

### Decisión Adoptada y Consecuencias

**Decisión Aprobada:** **Alternativa A (`GNU AGPL-3.0-only`)**.

1. Se adopta **GNU AGPL-3.0-only** como única licencia oficial de `SupraPDF Studio` (`LICENSE` con el texto oficial íntegro en inglés; avisos localizados en `LICENSE_*.txt` e `installer/LICENSE_*.txt` con `Copyright (c) 2026 Juan David Cortés Vaca`).
2. Se mantienen **`PyMuPDF` (`1.28.2`)** y **`pdf2docx` (`0.5.13`, `MIT`)** sin alterar la lógica funcional de las herramientas PDF ni el OCR nativo de Windows (`winsdk`).
3. Se retira del repositorio **`bin/tesseract/`** (`tesseract.exe`, `stub_tesseract.py`, `tessdata/`) y los archivos huérfanos **`installer/terms_*.txt`**, dejando un fallback seguro sin subprocesos en `core/ocr/windows_ocr.py`.
4. Se publica **`THIRD_PARTY_NOTICES.md`** (integrado en `SupraPDF_Studio.spec` junto con `copy_metadata` para paquetes clave y accesible desde `AboutDialog` en los 6 idiomas) y se limpian `win32com` / `win32com.client` de `SupraPDF_Studio.spec`.
5. Se mantiene `SupraPDF_Studio.exe` **100% offline y sin telemetría en tiempo de ejecución**, conservando en `installer/setup.iss` el único evento HTTP anónimo (`installer_completed` vía GA4 Measurement Protocol sin datos personales ni bloqueo offline), documentado de forma explícita y transparente en `PRIVACY.md` y `TERMS_AND_PRIVACY*.md`.

**Consecuencias y Acciones de Seguimiento:**
- El código fuente de `SupraPDF_Studio` se publica y mantiene de forma pública bajo **GNU AGPL-3.0-only**.
- Se conserva el repositorio `suprapdf-studio-releases` dedicado a la distribución de instaladores, issues y soporte para WinGet.
- Queda pendiente actualizar el campo `License` (`AGPL-3.0-only`) en los manifiestos de `winget-pkgs` al publicar el próximo parche **`v1.1.1`**.

*Estado de la Decisión: Aceptado.*
