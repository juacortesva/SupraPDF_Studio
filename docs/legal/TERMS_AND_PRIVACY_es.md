# Términos de Uso y Política de Privacidad — SupraPDF Studio

**SupraPDF Studio v1.1.2 Onyx (2026) - Copyright (c) 2026 Juan David Cortés Vaca**  
**Licencia:** GNU Affero General Public License v3.0 (`GNU AGPL-3.0-only`)

---

## 1. Aplicación 100% Offline (Cero Telemetría de Uso)
- **Cero Llamadas a la Nube:** La aplicación `SupraPDF Studio` (`SupraPDF_Studio.exe`) funciona **100% offline**. Todas las operaciones sobre tus documentos se ejecutan estrictamente en RAM y almacenamiento local; ningún archivo o metadato sale jamás de tu equipo.
- **Cero Telemetría en Tiempo de Ejecución:** La aplicación nunca envía documentos, estadísticas de uso, eventos de clics ni identificadores del equipo.
- **Motores Nativos Locales:** `PyMuPDF`, `pikepdf` (`qpdf`) y el motor OCR nativo de Windows (`Windows.Media.Ocr`) procesan tus archivos localmente con máxima velocidad y privacidad.

## 2. Transparencia del Instalador de Windows
- A diferencia de la aplicación (100% offline), **el instalador de Windows envía un único evento anónimo de instalación (`installer_completed`) a través de Google Analytics 4 Measurement Protocol únicamente para contabilizar instalaciones**.
- El payload incluye únicamente un UUID aleatorio efímero, la versión (`1.1.2`), el nombre clave (`Onyx`) y la plataforma (`Windows`), sin datos personales ni identificadores persistentes. Es no bloqueante y falla de forma silenciosa en entornos sin conexión.

## 3. Soberanía Documental y Licencia Libre
- El usuario conserva el 100% de la propiedad, privacidad y derechos sobre todos los archivos procesados.
- SupraPDF Studio se distribuye bajo **GNU AGPL-3.0-only** (ver archivo `LICENSE` y `THIRD_PARTY_NOTICES.md`).

## 4. Releases y Contacto Oficial
- Repositorio Oficial de Releases: https://github.com/juacortesva/suprapdf-studio-releases
- Sitio Web Oficial: https://suprapdf.studio
- Contacto: juacortesva@unal.edu.co
