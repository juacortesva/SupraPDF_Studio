@echo off
title Compilando SupraPDF Studio...
cd /d "%~dp0.."
echo ========================================================
echo     Compilando SupraPDF Studio con PyInstaller
echo ========================================================
call venv\Scripts\activate.bat
python -m PyInstaller SupraPDF_Studio.spec --noconfirm --clean
echo.
if exist "dist\SupraPDF_Studio\SupraPDF_Studio.exe" (
    echo ========================================================
    echo  [EXITO] Ejecutable generado correctamente en:
    echo  dist\SupraPDF_Studio\SupraPDF_Studio.exe
    echo ========================================================
) else (
    echo [ERROR] Ocurrio un problema durante la compilacion.
)
pause
