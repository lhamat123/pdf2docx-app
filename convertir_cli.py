"""
Modo consola (sin GUI): pasa carpetas como argumentos.
Uso: python convertir_cli.py <carpeta_pdfs> <carpeta_salida>
"""

import sys
import os
import time
from pathlib import Path


def main():
    if len(sys.argv) < 3:
        print("Uso: python convertir_cli.py <carpeta_pdfs> <carpeta_salida>")
        print("Ejemplo: python convertir_cli.py C:\\TMP\\pdfs C:\\TMP\\word")
        sys.exit(1)

    try:
        from pdf2docx import Converter
    except ImportError:
        print("[ERROR] pdf2docx no instalado. Ejecuta: pip install pdf2docx")
        sys.exit(1)

    input_dir  = Path(sys.argv[1])
    output_dir = Path(sys.argv[2])

    if not input_dir.exists():
        print(f"[ERROR] Carpeta de entrada no existe: {input_dir}")
        sys.exit(1)

    output_dir.mkdir(parents=True, exist_ok=True)
    pdfs = sorted(input_dir.glob("*.pdf"))
    total = len(pdfs)

    if total == 0:
        print("No se encontraron PDFs.")
        sys.exit(0)

    print(f"Encontrados {total} PDF(s) en {input_dir}")
    print(f"Destino: {output_dir}")
    print("-" * 50)

    ok = fail = skipped = 0

    for i, pdf in enumerate(pdfs, 1):
        docx = output_dir / (pdf.stem + ".docx")
        if docx.exists():
            print(f"[{i}/{total}] Omitido: {pdf.name}")
            skipped += 1
            continue

        print(f"[{i}/{total}] Convirtiendo: {pdf.name}")
        t0 = time.time()
        try:
            cv = Converter(str(pdf))
            cv.convert(str(docx))
            cv.close()
            print(f"       OK en {time.time()-t0:.1f}s")
            ok += 1
        except Exception as e:
            print(f"       FALLO: {e}")
            fail += 1

    print("-" * 50)
    print(f"Listo: {ok} convertido(s), {fail} fallo(s), {skipped} omitido(s).")


if __name__ == "__main__":
    main()
