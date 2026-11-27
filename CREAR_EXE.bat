@echo off
title Creando PDF2DOCX.exe portable...
color 0A

echo.
echo  =========================================
echo   PDF2DOCX - Generador de ejecutable
echo  =========================================
echo.

:: Verificar Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python no encontrado.
    echo Descargalo en https://python.org y marca "Add to PATH".
    pause & exit /b 1
)

echo [1/4] Instalando dependencias...
pip install pdf2docx pymupdf pyinstaller --quiet
if errorlevel 1 (
    echo [ERROR] Fallo la instalacion de dependencias.
    pause & exit /b 1
)

echo [2/4] Compilando ejecutable portable...
python -m PyInstaller --onefile --windowed --name "PDF2DOCX" "%~dp0app.py"
if errorlevel 1 (
    echo [ERROR] Fallo la compilacion.
    pause & exit /b 1
)

echo [3/4] Limpiando archivos temporales...
rmdir /s /q "%~dp0build" 2>nul
del /q "%~dp0PDF2DOCX.spec" 2>nul

echo [4/4] Listo!
echo.
echo  El ejecutable esta en:
echo  %~dp0dist\PDF2DOCX.exe
echo.
echo  Puedes copiar PDF2DOCX.exe a cualquier PC con Windows
echo  y ejecutarlo sin instalar nada.
echo.

:: Abrir la carpeta dist
explorer "%~dp0dist"
pause
