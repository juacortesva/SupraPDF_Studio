# PrivatePDF Pro 🛡️

**Alternativa nativa, 100% offline a ILovePDF** — construida con PySide6 (Qt6), PyMuPDF y pikepdf.

---

## ✨ Funcionalidades

| Herramienta | Descripción |
|-------------|-------------|
| 🔗 **Unir PDFs** | Combina múltiples PDFs. Reordena con botones ▲▼ o arrastrar |
| ✂️ **Dividir PDF** | Por páginas específicas, partes iguales o una-por-una |
| 🗜️ **Comprimir PDF** | 3 perfiles: Máxima compresión / Recomendada / Alta calidad |
| 🔐 **Seguridad** | Cifrar AES-256 con contraseña / Descifrar PDFs protegidos |
| 🔧 **Organizar** | Rotar páginas (90°/180°/270°) y eliminar páginas específicas |
| 🔄 **Conversiones** | Word, Excel, PPTX, Imágenes ↔ PDF con Office COM y pdf2docx |
| ✏️ **Editor Visual** | Miniaturas interactivas, marcas de agua, firmas y numeración en vivo |

---

## 🚀 Inicio rápido

### Opción 1: Ejecutable Standalone (Sin necesidad de Python)
```batch
Lanzar_Ejecutable.bat
```
O directamente ejecutando: `dist\PrivatePDF_Pro\PrivatePDF_Pro.exe`

### Opción 2: Desde el entorno virtual
```batch
Ejecutar.bat
```
O manualmente:
```powershell
.\venv\Scripts\python.exe main.py
```

### Compilar de nuevo el ejecutable
```batch
Compilar.bat
```

### Instalar dependencias (primera vez)
```powershell
python -m venv venv
.\venv\Scripts\pip install -r requirements.txt
```

---

## 📁 Estructura del proyecto

```
PrivatePDF_Pro/
├── main.py                  # Punto de entrada
├── requirements.txt         # Dependencias
├── Ejecutar.bat             # Script de lanzamiento
│
├── ui/                      # Interfaz gráfica (PySide6)
│   ├── main_window.py       # Ventana principal
│   ├── sidebar.py           # Navegación lateral
│   ├── drop_zone.py         # Zona Drag & Drop
│   ├── progress_panel.py    # Panel de progreso
│   └── panels/              # Paneles de herramientas
│       ├── merge_panel.py
│       ├── split_panel.py
│       ├── compress_panel.py
│       ├── security_panel.py
│       └── organize_panel.py
│
├── core/                    # Motor PDF (sin UI)
│   ├── merger.py            # Unión de PDFs
│   ├── splitter.py          # División de PDFs
│   ├── compressor.py        # Compresión
│   ├── security.py          # Cifrado/Descifrado
│   ├── organizer.py         # Rotación y eliminación
│   └── worker.py            # Worker thread asíncrono
│
└── utils/                   # Utilidades compartidas
    ├── theme.py             # Tema oscuro Windows 11
    └── helpers.py           # Funciones auxiliares
```

---

## 🛠️ Tecnologías

- **PySide6 6.12** — GUI Qt6 nativa
- **PyMuPDF 1.28** — Motor PDF ultra-rápido (C++)
- **pikepdf 10.17** — Cifrado/Descifrado AES-256
- **Pillow 12.3** — Procesamiento de imágenes

---

## 🎨 Diseño

- Modo oscuro nativo estilo **Windows 11**
- Acentos **azul/morado** (#6E6AE8)
- Bordes redondeados y soporte **High-DPI**
- Operaciones en **thread separado** (UI no se bloquea)
- Zona **Drag & Drop** con animación visual
