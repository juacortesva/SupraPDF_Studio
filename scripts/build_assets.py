"""
Script de generación de activos gráficos para SupraPDF Studio (v1.0.0 "Verdant").
Procesa:
  - assets/app_logo_raw.png -> assets/icon.png y assets/icon.ico (Icono multicapa de la aplicación)
  - assets/installer_icon.png -> assets/installer_setup.ico (Icono multicapa para el instalador Inno Setup)
"""

import os
from pathlib import Path
from PIL import Image


def build_app_icons():
    root_dir = Path(__file__).resolve().parent.parent
    assets_dir = root_dir / "assets"
    raw_logo_path = assets_dir / "app_logo_raw.png"
    icon_png_path = assets_dir / "icon.png"
    icon_ico_path = assets_dir / "icon.ico"

    if not raw_logo_path.exists():
        print(f"Aviso: No se encontró el logo base en: {raw_logo_path}")
        return

    print(f"Cargando logo original desde: {raw_logo_path}")
    img = Image.open(raw_logo_path).convert("RGBA")

    # 1. Autocrop de bordes transparentes
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)
        print(f"Autocrop aplicado. Dimensiones recortadas: {img.size}")
    else:
        print("Aviso: No se detectó canal alfa transparente para recortar.")

    # 2. Redimensionar preservando proporción dentro de 512x512 con 5% de margen (padding)
    target_canvas_size = 512
    padding_ratio = 0.05
    max_content_size = int(target_canvas_size * (1.0 - 2 * padding_ratio))  # ~460 px

    orig_w, orig_h = img.size
    scale = min(max_content_size / orig_w, max_content_size / orig_h)
    new_w = max(1, int(orig_w * scale))
    new_h = max(1, int(orig_h * scale))

    scaled_img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

    # Crear lienzo transparente 512x512
    canvas = Image.new("RGBA", (target_canvas_size, target_canvas_size), (0, 0, 0, 0))
    paste_x = (target_canvas_size - new_w) // 2
    paste_y = (target_canvas_size - new_h) // 2
    canvas.paste(scaled_img, (paste_x, paste_y), mask=scaled_img)

    # 3. Guardar assets/icon.png
    canvas.save(icon_png_path, format="PNG", optimize=True)
    print(f"[OK] Guardado icono PNG optimizado: {icon_png_path} ({target_canvas_size}x{target_canvas_size})")

    # 4. Generar assets/icon.ico con resoluciones multicapa de Windows
    ico_sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
    canvas.save(icon_ico_path, format="ICO", sizes=ico_sizes)
    print(f"[OK] Guardado icono Windows ICO multicapa: {icon_ico_path} con capas: {ico_sizes}")


def build_installer_icon():
    root_dir = Path(__file__).resolve().parent.parent
    assets_dir = root_dir / "assets"
    installer_png_path = assets_dir / "installer_icon.png"
    installer_ico_path = assets_dir / "installer_setup.ico"

    if not installer_png_path.exists():
        raise FileNotFoundError(f"No se encontró la imagen del instalador en: {installer_png_path}")

    print(f"Cargando icono de instalador desde: {installer_png_path}")
    img = Image.open(installer_png_path).convert("RGBA")

    # Guardar assets/installer_setup.ico multi-resolución (16x16, 32x32, 48x48, 64x64, 128x128, 256x256)
    ico_sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    img.save(installer_ico_path, format="ICO", sizes=ico_sizes)
    print(f"[OK] Guardado icono de instalador ICO multi-resolución: {installer_ico_path} con capas: {ico_sizes}")


if __name__ == "__main__":
    build_installer_icon()
