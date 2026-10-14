@echo off
title Compilando PrivatePDF Pro...
cd /d "%~dp0"
echo ========================================================
echo     Compilando PrivatePDF Pro con PyInstaller
echo ========================================================
call venv\Scripts\activate.bat
python -m PyInstaller PrivatePDF_Pro.spec --noconfirm --clean
echo.
if exist "dist\PrivatePDF_Pro\PrivatePDF_Pro.exe" (
    echo ========================================================
    echo  [EXITO] Ejecutable generado correctamente en:
    echo  dist\PrivatePDF_Pro\PrivatePDF_Pro.exe
    echo ========================================================
) else (
    echo [ERROR] Ocurrio un problema durante la compilacion.
)
pause
