# PrivatePDF Pro

<p align="center">
  <img src="assets/icon.png" alt="PrivatePDF Pro Logo" width="128" height="128">
</p>

<p align="center">
  <strong>Suite Empresarial de Ingeniería Documental y Manipulación PDF de Alta Fidelidad</strong><br>
  100% Offline • Cero Fuga de Datos (Zero-Exfiltration) • Motor C++ Nativo • Asistente NLU Local
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Versi%C3%B3n-0.4.0--dev-10B981?style=for-the-badge&logo=git" alt="Versión">
  <img src="https://img.shields.io/badge/Arquitectura-100%25%20Offline-10B981?style=for-the-badge&logo=shield" alt="100% Offline">
  <img src="https://img.shields.io/badge/GUI-PySide6%20%7C%20Qt6-06B6D4?style=for-the-badge&logo=qt" alt="Qt6 GUI">
  <img src="https://img.shields.io/badge/Motor-PyMuPDF%20%2B%20pikepdf-3B82F6?style=for-the-badge&logo=c%2B%2B" alt="C++ Engine">
  <img src="https://img.shields.io/badge/Plataforma-Windows%2011%20Ready-64748B?style=for-the-badge&logo=windows" alt="Windows Platform">
</p>

---

## 1. Visión General y Propuesta de Valor

**PrivatePDF Pro** es una plataforma de software de escritorio de grado corporativo diseñada para la manipulación, conversión, seguridad y análisis semántico de documentos PDF bajo una política inquebrantable de **Soberanía y Privacidad de Datos**.

A diferencia de las utilidades web tradicionales que transmiten el contenido a servidores y nubes públicas externas, PrivatePDF Pro ejecuta **el 100% de los cómputos de forma local en el endpoint del usuario**:
- **Cero Fuga de Datos (Zero-Exfiltration):** Los documentos sensibles nunca salen de la memoria física del equipo. Apto para entornos aislados (*air-gapped*), firmas legales, banca, auditoría financiera y salud (cumplimiento GDPR, HIPAA, SOC 2).
- **Rendimiento Industrial en C++:** Renderizado vectorial y reestructuración de árboles de objetos en fracciones de segundo utilizando bindings nativos a librerías de alto rendimiento (**MuPDF** y **QPDF**).
- **Inteligencia NLU Desconectada:** Motor de procesamiento de lenguaje natural integrado que interpreta instrucciones complejas y ejecuta marcados semánticos sin depender de GPUs pesadas ni servicios de terceros.

---

## 2. Arquitectura del Sistema

La arquitectura sigue los principios de separación de responsabilidades y diseño desacoplado:

```
┌────────────────────────────────────────────────────────────────────────┐
│                      CAPA DE PRESENTACIÓN (UI/UX)                      │
│      PySide6 (Qt6) • Fluent UI Dark • qtawesome • High-DPI Scaling     │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Señales Qt / Pipeline
┌───────────────────────────────────▼────────────────────────────────────┐
│                    CAPA DE CONTROL Y CONTINUIDAD                       │
│    PipelineManager (Orquestador) • PDFWorker (Hilos Asíncronos)        │
│          HistoryRepository (Auditoría Local SQLite Transaccional)      │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Invocación Core
┌───────────────────────────────────▼────────────────────────────────────┐
│                    NÚCLEO DE PROCESAMIENTO (CORE)                      │
│                                                                        │
│  ┌─────────────────────────┐  ┌─────────────────────────────────────┐  │
│  │   PyMuPDF (MuPDF en C)  │  │        pikepdf (QPDF en C++)        │  │
│  │  Render, Split, Merge,  │  │      Cifrado/Descifrado AES-256     │  │
│  │  N-up, Editor, Trazados │  │      Integridad Estructural PDF     │  │
│  └─────────────────────────┘  └─────────────────────────────────────┘  │
│  ┌─────────────────────────┐  ┌─────────────────────────────────────┐  │
│  │     LocalNLUEngine      │  │        Enterprise Converters        │  │
│  │  Regex Pattern Matcher  │  │    win32com (Office Nativo)         │  │
│  │  Agente Semántico Multi │  │    pdf2docx, Pillow & img2pdf       │  │
│  └─────────────────────────┘  └─────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Matriz de Capacidades y Módulos

| Módulo | Color Semántico | Capacidades Clave |
| :--- | :---: | :--- |
| **Unir PDFs** | `#3B82F6` Azul | Combinación masiva de documentos con reordenamiento interactivo (botones y drag-and-drop). |
| **Dividir PDF** | `#F97316` Naranja | Extracción por rangos específicos (ej. `1-5, 8, 11-14`), partes uniformes o páginas independientes. |
| **Comprimir PDF** | `#EF4444` Rojo | Reducción de peso en 3 perfiles (Máxima, Equilibrada, Calidad de Impresión) con desduplicación de streams. |
| **Seguridad** | `#EAB308` Ámbar | Cifrado simétrico AES-256 estándar con contraseñas de usuario/propietario y desbloqueo local. |
| **Organizar** | `#8B5CF6` Violeta | Rotación de páginas en cualquier cuadrante (90°, 180°, 270°) y supresión de pliegos no deseados. |
| **Conversiones** | `#10B981` Verde | Bidireccional de alta fidelidad: PDF a Word/Imágenes y Word/Excel/PowerPoint a PDF mediante automatización nativa de Office. |
| **Editor Visual** | `#06B6D4` Turquesa | Lienzo de alta resolución para anotaciones a mano alzada, inserción de formas geométricas, textos y marcas de agua. |
| **Historial** | `#64748B` Slate | Base de datos SQLite local para auditoría de trazabilidad operativa y métricas de reducción de peso. |
| **Asistente NLU** | `#34D399` Menta | Procesamiento conversacional de comandos en lenguaje natural con marcado semántico dinámico. |

---

## 4. Agente NLU Local Dinámico (Sprint v0.4.0)

El nuevo motor NLU local (`core/nlu_agent.py`) permite emitir solicitudes de marcado semántico compuestas mediante lenguaje natural en español:

- **Acciones Vectoriales:** Resaltar (`highlight`), Subrayar (`underline`), Encerrar en óvalo (`circle`), Enmarcar en recuadro (`box`), Tachar (`strikeout`) y Censurar destructivamente (`redact`).
- **Criterios Dinámicos:** Cifras monetarias y montos (`$1,250.00 USD`, `€50`), Fechas (`15/04/2024`, `12 de enero de 2026`), Correos electrónicos (`usuario@empresa.com`), Sustantivos propios y Términos entre comillas.
- **Normalización de Colores:** Soporte para nombres nativos en español (`verde`, `azul`, `rojo`, `amarillo`, `morado`, `naranja`, `negro`, `turquesa`) o códigos hexadecimales (`#RRGGBB`).

> **Ejemplo de comando compuesto:**  
> *"Resalta los montos en verde y enmarca las fechas en azul"*  
> **Respuesta del Asistente:**  
> *"He resaltado 14 montos en verde y enmarcado 3 fechas en azul en tu documento."*

---

## 5. Puesta en Marcha y Ejecución

### Opción A: Distribución Standalone (Ejecutable Binario Portátil)
Ejecute directamente el script de lanzamiento:
```cmd
Lanzar_Ejecutable.bat
```
O abra directamente el ejecutable compilado:
```
dist\PrivatePDF_Pro\PrivatePDF_Pro.exe
```

### Opción B: Entorno de Desarrollo (Python 3.10+)
1. **Creación del entorno virtual e instalación de dependencias:**
   ```powershell
   python -m venv venv
   .\venv\Scripts\pip install -r requirements.txt
   ```
2. **Generación de iconos y activos estáticos:**
   ```powershell
   .\venv\Scripts\python.exe scripts/build_assets.py
   ```
3. **Lanzamiento de la aplicación:**
   ```powershell
   .\venv\Scripts\python.exe main.py
   ```

---

## 6. Compilación de Nuevos Binarios (.EXE)

Para empaquetar una nueva versión congelada para Windows sin consola:
```cmd
Compilar.bat
```
El archivo de especificación `PrivatePDF_Pro.spec` compila la suite integrando los iconos multicapa generados en `assets/icon.ico`, los temas de diseño, los binarios de PyMuPDF y pikepdf, y oculta la consola de depuración en modo producción (`console=False`).

---

## 7. Registro de Decisiones de Arquitectura (ADR)

Consulte la carpeta `docs/adr/` para la justificación técnica de las decisiones de diseño:
- [ADR 001: Arquitectura 100% Local y Desconectada (Offline-First)](docs/adr/001-offline-first-architecture.md)
- [ADR 002: Motor NLU Local Dinámico y Marcado Semántico Vectorial](docs/adr/002-dynamic-nlu-engine.md)

---

## 8. Licencia y Cumplimiento

Privacidad por diseño (**Privacy by Design**). Todos los derechos reservados. Desarrollado para uso empresarial e infraestructura crítica.
