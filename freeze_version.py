"""
Script de congelación y release de SupraPDF Studio v1.0.0 "Verdant".
Acciones:
  1. Generar .gitignore
  2. Empaquetar código fuente en SupraPDF_Studio_v1.0.0_Source.zip
  3. Inicializar/hacer commit con Git (con manejo seguro si no esta instalado)
  4. Actualizar versión
"""

import os
import sys
import zipfile
import subprocess
from pathlib import Path

# Configurar salida segura para consola Windows
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT_DIR = Path(__file__).resolve().parent

def step1_create_gitignore():
    print("[1/4] Creando / actualizando .gitignore...")
    gitignore_path = ROOT_DIR / ".gitignore"
    content = """# Dependencias y entornos
venv/
env/
ENV/

# Compilacion y empaquetado
dist/
build/
*.spec

# Cache de Python
__pycache__/
*.pyc
*.pyo
*.pyd
.pytest_cache/

# Archivos del sistema y logs
*.log
.DS_Store
Thumbs.db
"""
    with open(gitignore_path, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"  [OK] Archivo {gitignore_path.name} creado correctamente.")


def step2_create_source_zip():
    zip_name = "SupraPDF_Studio_v1.0.0_Source.zip"
    zip_path = ROOT_DIR / zip_name
    print(f"[2/4] Comprimiendo codigo fuente en {zip_name}...")

    # Carpetas y extensiones a excluir
    exclude_dirs = {"venv", "dist", "build", "__pycache__", ".git", ".pytest_cache", ".idea", ".vscode"}
    exclude_extensions = {".pyc", ".pyo", ".pyd", ".zip"}

    file_count = 0
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(ROOT_DIR):
            # Modificar dirs in-place para que os.walk no entre en carpetas excluidas
            dirs[:] = [d for d in dirs if d not in exclude_dirs]

            for file in files:
                ext = Path(file).suffix.lower()
                if ext in exclude_extensions:
                    continue
                if file.startswith("freeze_version"):
                    continue

                full_path = Path(root) / file
                rel_path = full_path.relative_to(ROOT_DIR)

                zf.write(full_path, arcname=str(rel_path))
                file_count += 1

    size_mb = zip_path.stat().st_size / (1024 * 1024)
    print(f"  [OK] {zip_name} creado exitosamente ({file_count} archivos, {size_mb:.2f} MB).")


def step3_git_commit():
    print("[3/4] Intentando inicializar y realizar commit con Git...")
    try:
        # Verificar si git esta instalado
        res_ver = subprocess.run(["git", "--version"], capture_output=True, text=True, check=False)
        if res_ver.returncode != 0:
            print("  [INFO] Git no se encuentra disponible en la linea de comandos. Continuando sin fallar...")
            return

        print(f"  [OK] Git detectado: {res_ver.stdout.strip()}")

        # git init
        subprocess.run(["git", "init"], cwd=ROOT_DIR, check=False, capture_output=True)

        # git add .
        subprocess.run(["git", "add", "."], cwd=ROOT_DIR, check=False, capture_output=True)

        # git commit -m "release: v1.0.0"
        commit_res = subprocess.run(
            ["git", "commit", "-m", "release: v1.0.0"],
            cwd=ROOT_DIR, capture_output=True, text=True, check=False
        )
        if commit_res.returncode == 0:
            print("  [OK] Commit 'release: v1.0.0' realizado con exito.")
        else:
            msg = commit_res.stdout.strip() or commit_res.stderr.strip()
            print(f"  [INFO] Estado Git: {msg}")

    except FileNotFoundError:
        print("  [INFO] El comando 'git' no esta instalado en este sistema. Continuando sin fallar.")
    except Exception as e:
        print(f"  [INFO] Aviso en operacion de Git: {e}. Continuando sin fallar.")


def step4_bump_version():
    print("[4/4] Actualizando version interna a '1.1.0-dev'...")

    # 1. main.py
    main_py = ROOT_DIR / "main.py"
    if main_py.exists():
        content = main_py.read_text(encoding="utf-8")
        content = content.replace('app.setApplicationVersion("1.0.0")', 'app.setApplicationVersion("1.1.0-dev")')
        main_py.write_text(content, encoding="utf-8")
        print("  [OK] Version actualizada en main.py")

    # 2. ui/sidebar.py
    sidebar_py = ROOT_DIR / "ui" / "sidebar.py"
    if sidebar_py.exists():
        content = sidebar_py.read_text(encoding="utf-8")
        content = content.replace('v1.0.0 • 100% Offline', 'v1.1.0-dev • 100% Offline')
        sidebar_py.write_text(content, encoding="utf-8")
        print("  [OK] Version actualizada en ui/sidebar.py")


if __name__ == "__main__":
    print("=" * 60)
    print("   CONGELACION DE RELEASE v1.0.0 - SupraPDF Studio")
    print("=" * 60)
    step1_create_gitignore()
    step2_create_source_zip()
    step3_git_commit()
    step4_bump_version()
    print("=" * 60)
    print("[EXITO] PROCESO COMPLETADO EXITOSAMENTE")
    print("=" * 60)
