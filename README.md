# PDF → DOCX Converter

Convierte todos los archivos PDF de una carpeta a formato Word (.docx) con interfaz gráfica, panel de resumen visual y seguimiento en tiempo real.

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey)
![License](https://img.shields.io/badge/License-MIT-green)

---

## Características

- Panel visual previo a la conversión: total de PDFs, tamaño, ya convertidos y pendientes
- Seguimiento en tiempo real con log coloreado
- Opción para omitir archivos ya convertidos
- Cancelación en cualquier momento
- Versión CLI para uso en scripts o automatización
- Generador de ejecutable portable (sin dependencias)

## Requisitos

- **Python 3.8 o superior** — [python.org](https://www.python.org/downloads/)  
  ⚠️ Al instalar, marca **"Add Python to PATH"**

## Instalación

Doble clic en **`INSTALAR.bat`** — instala las librerías necesarias (`pdf2docx` y `pymupdf`). Solo hay que hacerlo una vez.

## Uso

### Interfaz gráfica

Doble clic en **`EJECUTAR.bat`**

1. Selecciona la carpeta con los PDFs
2. Selecciona la carpeta de salida (se crea si no existe)
3. Revisa el panel de resumen: cuántos se van a convertir, cuáles ya están listos
4. Pulsa **▶ Iniciar conversión**

### Línea de comandos

```bash
python convertir_cli.py <carpeta_pdfs> <carpeta_salida>
```

Ejemplo:

```bash
python convertir_cli.py C:\TMP\pdfs C:\TMP\word
```

## Generar ejecutable portable (.exe)

Si quieres un `.exe` que funcione en cualquier PC sin instalar Python ni librerías:

Doble clic en **`CREAR_EXE.bat`**

- Instala PyInstaller automáticamente
- Compila todo en un solo archivo `dist\PDF2DOCX.exe`
- Ese `.exe` es completamente portable (~60-80 MB)

> ⚠️ Debe ejecutarse en la PC donde tienes Python. El `.exe` resultante funciona en cualquier Windows.

## Estructura del proyecto

```
pdf2docx_app/
├── app.py              # Aplicación con GUI
├── convertir_cli.py    # Versión línea de comandos
├── requirements.txt    # Dependencias Python
├── INSTALAR.bat        # Instala dependencias (ejecutar una vez)
├── EJECUTAR.bat        # Lanza la aplicación GUI
├── CREAR_EXE.bat       # Genera PDF2DOCX.exe portable
├── .gitignore
└── README.md
```

## Notas

- Los archivos ya convertidos se omiten automáticamente (se puede desactivar).
- PDFs corruptos se marcan como FALLO en el log sin detener el proceso.
- Compatible con Windows 10/11.

## Licencia

MIT
