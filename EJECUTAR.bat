@echo off
title PDF a DOCX Converter
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python no encontrado. Ejecuta INSTALAR.bat primero.
    pause
    exit /b 1
)
python "%~dp0app.py"
if errorlevel 1 (
    echo.
    echo [ERROR] La aplicacion cerro con error.
    echo Ejecuta INSTALAR.bat si faltan dependencias.
    pause
)
