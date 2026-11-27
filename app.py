"""
PDF a DOCX Converter
Convierte todos los PDFs de una carpeta a formato Word (.docx)
Interfaz gráfica con panel de resumen y seguimiento en tiempo real
"""

import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import queue
import time


# ── Verificar dependencias ────────────────────────────────────────────────────
def check_dependencies():
    missing = []
    try:
        import pdf2docx
    except ImportError:
        missing.append("pdf2docx")
    try:
        import pymupdf
    except ImportError:
        missing.append("pymupdf")
    return missing


# ── Análisis previo de la carpeta ────────────────────────────────────────────
def analyze_folder(input_dir, output_dir):
    """Devuelve info sobre los PDFs antes de convertir."""
    inp = Path(input_dir)
    out = Path(output_dir) if output_dir else None
    pdfs = sorted(inp.glob("*.pdf"))
    total      = len(pdfs)
    total_size = sum(p.stat().st_size for p in pdfs)
    already    = 0
    if out and out.exists():
        already = sum(1 for p in pdfs if (out / (p.stem + ".docx")).exists())
    pending = total - already
    return {
        "total":      total,
        "size_mb":    total_size / (1024 * 1024),
        "already":    already,
        "pending":    pending,
        "files":      pdfs,
    }


# ── Lógica de conversión ──────────────────────────────────────────────────────
def convert_pdf(pdf_path, docx_path):
    try:
        from pdf2docx import Converter
        cv = Converter(str(pdf_path))
        cv.convert(str(docx_path))
        cv.close()
        return True, None
    except Exception as e:
        return False, str(e)


def run_conversion(input_dir, output_dir, skip_existing,
                   log_queue, progress_queue, cancel_event):
    input_path  = Path(input_dir)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    pdfs  = sorted(input_path.glob("*.pdf"))
    total = len(pdfs)

    if total == 0:
        log_queue.put(("warn", "No se encontraron PDFs en la carpeta."))
        progress_queue.put(("done", 0, 0, 0))
        return

    log_queue.put(("info", f"Iniciando conversión de {total} archivo(s)…"))
    log_queue.put(("sep", ""))

    ok = fail = skipped = 0

    for i, pdf in enumerate(pdfs, 1):
        if cancel_event.is_set():
            log_queue.put(("warn", "⚠  Cancelado por el usuario."))
            break

        docx = output_path / (pdf.stem + ".docx")

        if skip_existing and docx.exists():
            log_queue.put(("skip", f"[{i}/{total}] ↷ Ya existe: {pdf.name}"))
            skipped += 1
            progress_queue.put(("progress", i, total, pdf.name))
            continue

        log_queue.put(("info", f"[{i}/{total}] ⟳ {pdf.name}"))
        t0 = time.time()
        success, error = convert_pdf(pdf, docx)
        elapsed = time.time() - t0

        if success:
            log_queue.put(("ok", f"       ✔  Listo en {elapsed:.1f}s"))
            ok += 1
        else:
            short = str(error)[:120]
            log_queue.put(("error", f"       ✖  {short}"))
            fail += 1

        progress_queue.put(("progress", i, total, pdf.name))

    log_queue.put(("sep", ""))
    log_queue.put(("info",
        f"✔ Convertidos: {ok}   ✖ Fallos: {fail}   ↷ Omitidos: {skipped}"))
    progress_queue.put(("done", ok, fail, skipped))


# ── GUI ───────────────────────────────────────────────────────────────────────
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PDF → DOCX Converter")
        self.resizable(True, True)
        self.minsize(740, 620)
        self.configure(bg="#1e1e2e")

        self.C = {
            "bg":     "#1e1e2e",
            "panel":  "#2a2a3e",
            "card":   "#313244",
            "accent": "#7c6af7",
            "ok":     "#a6e3a1",
            "error":  "#f38ba8",
            "warn":   "#f9e2af",
            "skip":   "#89dceb",
            "text":   "#cdd6f4",
            "muted":  "#6c7086",
            "border": "#45475a",
        }

        self._log_queue      = queue.Queue()
        self._progress_queue = queue.Queue()
        self._cancel_event   = threading.Event()
        self._running        = False

        self._build_ui()
        self.after(100, self._poll_queues)

        # Actualizar resumen cuando cambian las rutas
        self._input_var.trace_add("write",  lambda *_: self.after(300, self._refresh_summary))
        self._output_var.trace_add("write", lambda *_: self.after(300, self._refresh_summary))

    # ── UI ────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        C = self.C

        # Cabecera
        hdr = tk.Frame(self, bg=C["panel"], pady=14)
        hdr.pack(fill="x")
        tk.Label(hdr, text="PDF  →  DOCX  Converter",
                 font=("Segoe UI", 18, "bold"),
                 bg=C["panel"], fg=C["accent"]).pack()
        tk.Label(hdr, text="Convierte todos los PDFs de una carpeta a Word (.docx)",
                 font=("Segoe UI", 9), bg=C["panel"], fg=C["muted"]).pack()

        # Formulario carpetas
        form = tk.Frame(self, bg=C["bg"])
        form.pack(fill="x", padx=12, pady=8)
        self._input_var  = tk.StringVar()
        self._output_var = tk.StringVar()
        self._add_folder_row(form, "Carpeta de PDFs:",   self._input_var,  self._browse_input,  0)
        self._add_folder_row(form, "Carpeta de salida:", self._output_var, self._browse_output, 1)

        # ── Panel de resumen visual ──────────────────────────────────────────
        summary_outer = tk.Frame(self, bg=C["bg"])
        summary_outer.pack(fill="x", padx=12, pady=(0, 6))

        self._summary_frame = tk.Frame(summary_outer, bg=C["card"],
                                       pady=10, padx=14,
                                       highlightbackground=C["border"],
                                       highlightthickness=1)
        self._summary_frame.pack(fill="x")

        # Fila de tarjetas de estadística
        cards_row = tk.Frame(self._summary_frame, bg=C["card"])
        cards_row.pack(fill="x")

        self._stat_total   = self._make_stat_card(cards_row, "Total PDFs",     "—", C["accent"])
        self._stat_size    = self._make_stat_card(cards_row, "Tamaño total",   "—", C["skip"])
        self._stat_pending = self._make_stat_card(cards_row, "Por convertir",  "—", C["warn"])
        self._stat_done    = self._make_stat_card(cards_row, "Ya convertidos", "—", C["ok"])

        # Mini lista de archivos pendientes
        list_lbl = tk.Label(self._summary_frame,
                            text="Archivos pendientes:",
                            font=("Segoe UI", 8, "bold"),
                            bg=C["card"], fg=C["muted"])
        list_lbl.pack(anchor="w", pady=(10, 2))

        list_wrap = tk.Frame(self._summary_frame, bg=C["panel"],
                             highlightbackground=C["border"], highlightthickness=1)
        list_wrap.pack(fill="x")

        self._file_list = tk.Text(
            list_wrap,
            bg=C["panel"], fg=C["text"],
            font=("Consolas", 8),
            relief="flat", wrap="none",
            height=4, state="disabled",
            padx=6, pady=4
        )
        sb_list = ttk.Scrollbar(list_wrap, orient="vertical",
                                command=self._file_list.yview)
        self._file_list.configure(yscrollcommand=sb_list.set)
        self._file_list.pack(side="left", fill="x", expand=True)
        sb_list.pack(side="right", fill="y")

        # Opciones + botones
        ctrl = tk.Frame(self, bg=C["bg"])
        ctrl.pack(fill="x", padx=12, pady=4)

        self._skip_var = tk.BooleanVar(value=True)
        tk.Checkbutton(ctrl, text="Omitir archivos ya convertidos",
                       variable=self._skip_var,
                       bg=C["bg"], fg=C["text"],
                       activebackground=C["bg"], activeforeground=C["accent"],
                       selectcolor=C["panel"], font=("Segoe UI", 9)
                       ).pack(side="left")

        btn_row = tk.Frame(self, bg=C["bg"])
        btn_row.pack(fill="x", padx=12, pady=6)

        self._btn_start = tk.Button(
            btn_row, text="▶  Iniciar conversión",
            command=self._start,
            bg=C["accent"], fg="white",
            activebackground="#6a58e0", activeforeground="white",
            font=("Segoe UI", 10, "bold"),
            relief="flat", padx=18, pady=7, cursor="hand2")
        self._btn_start.pack(side="left", padx=(0, 8))

        self._btn_cancel = tk.Button(
            btn_row, text="⏹  Cancelar",
            command=self._cancel,
            bg=C["border"], fg=C["text"],
            activebackground=C["error"], activeforeground="white",
            font=("Segoe UI", 10),
            relief="flat", padx=18, pady=7, cursor="hand2",
            state="disabled")
        self._btn_cancel.pack(side="left", padx=(0, 8))

        self._btn_open = tk.Button(
            btn_row, text="📂  Abrir destino",
            command=self._open_output,
            bg=C["panel"], fg=C["text"],
            activebackground=C["border"], activeforeground=C["text"],
            font=("Segoe UI", 10),
            relief="flat", padx=18, pady=7, cursor="hand2")
        self._btn_open.pack(side="right")

        # Barra de progreso
        prog_frame = tk.Frame(self, bg=C["bg"])
        prog_frame.pack(fill="x", padx=12, pady=(0, 4))

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("P.Horizontal.TProgressbar",
                        troughcolor=C["panel"], background=C["accent"],
                        bordercolor=C["bg"], lightcolor=C["accent"],
                        darkcolor=C["accent"])

        self._progress = ttk.Progressbar(
            prog_frame, style="P.Horizontal.TProgressbar",
            orient="horizontal", mode="determinate")
        self._progress.pack(fill="x", pady=(0, 2))

        self._status_var = tk.StringVar(value="Selecciona una carpeta para comenzar.")
        tk.Label(prog_frame, textvariable=self._status_var,
                 bg=C["bg"], fg=C["muted"],
                 font=("Segoe UI", 9), anchor="w").pack(fill="x")

        # Log
        log_frame = tk.Frame(self, bg=C["panel"], bd=1, relief="flat")
        log_frame.pack(fill="both", expand=True, padx=12, pady=(4, 12))

        self._log = tk.Text(log_frame, bg=C["panel"], fg=C["text"],
                            font=("Consolas", 9), relief="flat",
                            wrap="word", state="disabled", padx=8, pady=8)
        self._log.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(log_frame, orient="vertical", command=self._log.yview)
        sb.pack(side="right", fill="y")
        self._log.configure(yscrollcommand=sb.set)

        for tag, fg in [("ok", C["ok"]), ("error", C["error"]),
                        ("warn", C["warn"]), ("skip", C["skip"]),
                        ("info", C["text"]), ("sep", C["border"])]:
            self._log.tag_configure(tag, foreground=fg)

    def _make_stat_card(self, parent, label, value, color):
        C = self.C
        card = tk.Frame(parent, bg=C["panel"], padx=14, pady=8,
                        highlightbackground=color, highlightthickness=2)
        card.pack(side="left", expand=True, fill="x", padx=(0, 8))

        val_lbl = tk.Label(card, text=value,
                           font=("Segoe UI", 20, "bold"),
                           bg=C["panel"], fg=color)
        val_lbl.pack()
        tk.Label(card, text=label,
                 font=("Segoe UI", 8),
                 bg=C["panel"], fg=C["muted"]).pack()
        return val_lbl

    def _add_folder_row(self, parent, label, var, cmd, row):
        C = self.C
        tk.Label(parent, text=label, bg=C["bg"], fg=C["muted"],
                 font=("Segoe UI", 9), anchor="w", width=18
                 ).grid(row=row, column=0, sticky="w", pady=4)
        tk.Entry(parent, textvariable=var,
                 bg=C["panel"], fg=C["text"],
                 insertbackground=C["text"], relief="flat",
                 font=("Segoe UI", 10),
                 highlightthickness=1,
                 highlightcolor=C["accent"],
                 highlightbackground=C["border"]
                 ).grid(row=row, column=1, sticky="ew", padx=8, pady=4)
        parent.columnconfigure(1, weight=1)
        tk.Button(parent, text="Examinar…", command=cmd,
                  bg=C["panel"], fg=C["text"],
                  activebackground=C["accent"], activeforeground="white",
                  relief="flat", padx=10, pady=4, cursor="hand2",
                  font=("Segoe UI", 9)
                  ).grid(row=row, column=2, pady=4)

    # ── Resumen visual ────────────────────────────────────────────────────────
    def _refresh_summary(self):
        inp = self._input_var.get().strip()
        out = self._output_var.get().strip()

        if not inp or not Path(inp).exists():
            self._stat_total["text"]   = "—"
            self._stat_size["text"]    = "—"
            self._stat_pending["text"] = "—"
            self._stat_done["text"]    = "—"
            self._set_file_list([])
            return

        info = analyze_folder(inp, out)

        self._stat_total["text"]   = str(info["total"])
        self._stat_size["text"]    = f"{info['size_mb']:.1f} MB"
        self._stat_pending["text"] = str(info["pending"])
        self._stat_done["text"]    = str(info["already"])

        pending_names = [
            p.name for p in info["files"]
            if not (Path(out) / (p.stem + ".docx")).exists()
        ] if out and Path(out).exists() else [p.name for p in info["files"]]

        self._set_file_list(pending_names)

        if info["pending"] == 0 and info["total"] > 0:
            self._status_var.set("Todos los PDFs ya están convertidos.")
        else:
            self._status_var.set(
                f"Listos para convertir {info['pending']} de {info['total']} archivos.")

    def _set_file_list(self, names):
        self._file_list.configure(state="normal")
        self._file_list.delete("1.0", "end")
        if names:
            self._file_list.insert("end", "\n".join(
                f"  {i+1:>3}.  {n}" for i, n in enumerate(names)))
        else:
            self._file_list.insert("end", "  (ninguno pendiente)")
        self._file_list.configure(state="disabled")

    # ── Acciones ──────────────────────────────────────────────────────────────
    def _browse_input(self):
        d = filedialog.askdirectory(title="Carpeta con PDFs")
        if d:
            self._input_var.set(d)
            if not self._output_var.get():
                self._output_var.set(str(Path(d).parent / "word"))

    def _browse_output(self):
        d = filedialog.askdirectory(title="Carpeta de salida")
        if d:
            self._output_var.set(d)

    def _open_output(self):
        d = self._output_var.get()
        if d and Path(d).exists():
            os.startfile(d)
        else:
            messagebox.showinfo("Info", "La carpeta de salida no existe aún.")

    def _start(self):
        inp = self._input_var.get().strip()
        out = self._output_var.get().strip()
        if not inp:
            messagebox.showwarning("Falta carpeta", "Selecciona la carpeta con PDFs.")
            return
        if not Path(inp).exists():
            messagebox.showerror("Error", f"Carpeta no encontrada:\n{inp}")
            return
        if not out:
            messagebox.showwarning("Falta carpeta", "Selecciona la carpeta de salida.")
            return

        self._log.configure(state="normal")
        self._log.delete("1.0", "end")
        self._log.configure(state="disabled")
        self._progress["value"] = 0
        self._status_var.set("Iniciando…")
        self._btn_start.configure(state="disabled")
        self._btn_cancel.configure(state="normal")
        self._cancel_event.clear()
        self._running = True

        threading.Thread(
            target=run_conversion,
            args=(inp, out, self._skip_var.get(),
                  self._log_queue, self._progress_queue, self._cancel_event),
            daemon=True
        ).start()

    def _cancel(self):
        self._cancel_event.set()
        self._status_var.set("Cancelando…")
        self._btn_cancel.configure(state="disabled")

    # ── Polling ───────────────────────────────────────────────────────────────
    def _poll_queues(self):
        try:
            while True:
                kind, msg = self._log_queue.get_nowait()
                self._append_log(kind, msg)
        except queue.Empty:
            pass

        try:
            while True:
                data = self._progress_queue.get_nowait()
                if data[0] == "progress":
                    _, cur, total, name = data
                    pct = int(cur / total * 100)
                    self._progress["value"] = pct
                    self._status_var.set(
                        f"[{cur}/{total}]  {pct}%  —  {name}")
                elif data[0] == "done":
                    _, ok, fail, skipped = data
                    self._running = False
                    self._btn_start.configure(state="normal")
                    self._btn_cancel.configure(state="disabled")
                    self._progress["value"] = 100
                    self._status_var.set(
                        f"✔ {ok} convertidos   ✖ {fail} fallos   ↷ {skipped} omitidos")
                    self._refresh_summary()
        except queue.Empty:
            pass

        self.after(100, self._poll_queues)

    def _append_log(self, kind, msg):
        self._log.configure(state="normal")
        if kind == "sep":
            self._log.insert("end", "─" * 64 + "\n", "sep")
        else:
            self._log.insert("end", msg + "\n", kind)
        self._log.see("end")
        self._log.configure(state="disabled")


# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    missing = check_dependencies()
    if missing:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Dependencias faltantes",
            "Faltan las siguientes librerías:\n\n  " +
            "\n  ".join(missing) +
            "\n\nEjecuta INSTALAR.bat para instalarlas."
        )
        sys.exit(1)

    App().mainloop()
