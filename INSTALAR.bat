@echo off
title Instalador - PDF a DOCX Converter
echo.
echo ============================================
echo  Instalando dependencias...
echo ============================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python no esta instalado o no esta en el PATH.
    echo Descargalo en: https://www.python.org/downloads/
    echo Asegurate de marcar "Add Python to PATH" al instalar.
    echo.
    pause
    exit /b 1
)

echo Python encontrado:
python --version
echo.

echo Instalando librerias necesarias...
python -m pip install --upgrade pip >nul 2>&1
python -m pip install -r "%~dp0requirements.txt"

if errorlevel 1 (
    echo.
    echo [ERROR] Fallo la instalacion de dependencias.
    echo Intenta ejecutar este archivo como Administrador.
    pause
    exit /b 1
)

echo.
echo ============================================
echo  Instalacion completada correctamente.
echo  Ya puedes ejecutar EJECUTAR.bat
echo ============================================
echo.
pause
