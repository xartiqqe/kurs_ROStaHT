import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import numpy as np
import multiprocessing as mp
import threading
import time


# ── обчислення (окремі процеси) ───────────────────────────────────────────────

def _worker(queue, name, matrix, scalar):
    queue.put((name, scalar * matrix))


def parallel_calc(a, b, g, MB, MC, MD):
    q = mp.Queue()
    procs = [
        mp.Process(target=_worker, args=(q, 'aMB', MB, a)),
        mp.Process(target=_worker, args=(q, 'bMC', MC, b)),
        mp.Process(target=_worker, args=(q, 'gMD', MD, g)),
    ]
    t0 = time.time()
    for p in procs: p.start()

    parts = {}
    for _ in range(3):
        name, val = q.get()
        parts[name] = val
    for p in procs: p.join()

    MA = parts['aMB'] + parts['bMC'] + parts['gMD']
    return MA, time.time() - t0


# ── утиліти парсингу ──────────────────────────────────────────────────────────

def parse_matrix(text, n):
    rows = [r.strip() for r in text.strip().splitlines() if r.strip()]
    if len(rows) != n:
        raise ValueError(f"Потрібно {n} рядків, отримано {len(rows)}")
    mat = []
    for r in rows:
        vals = list(map(float, r.split()))
        if len(vals) != n:
            raise ValueError(f"Потрібно {n} значень у рядку")
        mat.append(vals)
    return np.array(mat)


def fmt_matrix(m):
    return "\n".join("  ".join(f"{v:9.4f}" for v in row) for row in m)


# ── GUI ───────────────────────────────────────────────────────────────────────

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("MA = a·MB + b·MC + g·MD")
        self.resizable(False, False)
        self.configure(bg="#0f1117")
        self._build()

    # ── layout ──────────────────────────────────────────────────────────────

    def _build(self):
        S = {"bg": "#0f1117", "fg": "#e2e8f0", "font": ("Consolas", 10)}
        ENTRY_S = {**S, "insertbackground": "#e2e8f0",
                   "relief": "flat", "bd": 0,
                   "highlightthickness": 1, "highlightbackground": "#2d3748",
                   "highlightcolor": "#63b3ed"}
        LABEL_S = {**S, "font": ("Consolas", 9), "fg": "#718096"}
        BTN_S  = {"bg": "#2b6cb0", "fg": "white", "font": ("Consolas", 10, "bold"),
                  "relief": "flat", "cursor": "hand2",
                  "activebackground": "#3182ce", "activeforeground": "white",
                  "bd": 0, "padx": 16, "pady": 6}

        outer = tk.Frame(self, bg="#0f1117", padx=20, pady=20)
        outer.pack()

        # ── заголовок ──────────────────────────────────────────────────────
        tk.Label(outer, text="ПАРАЛЕЛЬНІ МАТРИЧНІ ОБЧИСЛЕННЯ",
                 bg="#0f1117", fg="#63b3ed",
                 font=("Consolas", 13, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, 16))
        tk.Label(outer, text="MA = a · MB + b · MC + g · MD",
                 bg="#0f1117", fg="#a0aec0",
                 font=("Consolas", 11)).grid(
            row=1, column=0, columnspan=2, pady=(0, 18))

        # ── розмір + константи ─────────────────────────────────────────────
        top = tk.Frame(outer, bg="#0f1117")
        top.grid(row=2, column=0, columnspan=2, sticky="w", pady=(0, 12))

        def lbl(parent, t, **kw):
            tk.Label(parent, text=t, **LABEL_S, **kw).pack(side="left", padx=(6, 2))

        def ent(parent, w=6):
            e = tk.Entry(parent, width=w, **ENTRY_S)
            e.pack(side="left", padx=(0, 8))
            return e

        lbl(top, "Розмір N:")
        self.n_var = tk.StringVar(value="3")
        sb = tk.Spinbox(top, from_=2, to=8, textvariable=self.n_var,
                        width=4, **ENTRY_S)
        sb.pack(side="left", padx=(0, 16))

        lbl(top, "a ="); self.ea = ent(top)
        lbl(top, "b ="); self.eb = ent(top)
        lbl(top, "g ="); self.eg = ent(top)
        for e, v in zip((self.ea, self.eb, self.eg), ("2", "3", "1")):
            e.insert(0, v)

        # ── 4 матриці ─────────────────────────────────────────────────────
        mid = tk.Frame(outer, bg="#0f1117")
        mid.grid(row=3, column=0, columnspan=2)

        self.mat_entries = {}
        titles = [("MA (результат)", "MA"),
                  ("MB", "MB"),
                  ("MC", "MC"),
                  ("MD", "MD")]

        for col, (title, key) in enumerate(titles):
            frame = tk.Frame(mid, bg="#161b27",
                             highlightthickness=1, highlightbackground="#2d3748")
            frame.grid(row=0, column=col, padx=6, pady=4)

            tk.Label(frame, text=title, bg="#161b27", fg="#63b3ed",
                     font=("Consolas", 10, "bold"), pady=6).pack()

            ta = scrolledtext.ScrolledText(
                frame, width=22, height=8,
                bg="#0d1117", fg="#e2e8f0",
                insertbackground="#e2e8f0",
                font=("Consolas", 9),
                relief="flat", bd=0,
                state="disabled" if key == "MA" else "normal")
            ta.pack(padx=6, pady=(0, 6))
            self.mat_entries[key] = ta

        # ── кнопки ────────────────────────────────────────────────────────
        btn_row = tk.Frame(outer, bg="#0f1117")
        btn_row.grid(row=4, column=0, columnspan=2, pady=14)

        tk.Button(btn_row, text="▶  Обчислити", command=self._run,
                  **BTN_S).pack(side="left", padx=6)
        tk.Button(btn_row, text="⟳  Заповнити випадково",
                  command=self._randomize,
                  bg="#276749", fg="white",
                  font=("Consolas", 10, "bold"),
                  relief="flat", cursor="hand2",
                  activebackground="#2f855a", activeforeground="white",
                  bd=0, padx=14, pady=6).pack(side="left", padx=6)
        tk.Button(btn_row, text="✕  Очистити",
                  command=self._clear,
                  bg="#742a2a", fg="white",
                  font=("Consolas", 10, "bold"),
                  relief="flat", cursor="hand2",
                  activebackground="#9b2c2c", activeforeground="white",
                  bd=0, padx=14, pady=6).pack(side="left", padx=6)

        # ── статус ────────────────────────────────────────────────────────
        self.status = tk.Label(outer, text="Готово.",
                               bg="#0f1117", fg="#68d391",
                               font=("Consolas", 9))
        self.status.grid(row=5, column=0, columnspan=2)

    # ── helpers ─────────────────────────────────────────────────────────────

    def _get_n(self):
        return int(self.n_var.get())

    def _set_ta(self, key, text, readonly=False):
        ta = self.mat_entries[key]
        ta.config(state="normal")
        ta.delete("1.0", "end")
        ta.insert("1.0", text)
        if readonly:
            ta.config(state="disabled")

    def _get_ta(self, key):
        return self.mat_entries[key].get("1.0", "end").strip()

    def _randomize(self):
        n = self._get_n()
        for key in ("MB", "MC", "MD"):
            mat = np.random.randint(-9, 10, (n, n)).astype(float)
            self._set_ta(key, fmt_matrix(mat))
        self.status.config(text="Матриці заповнено випадково.", fg="#fbd38d")

    def _clear(self):
        for key in ("MB", "MC", "MD", "MA"):
            self._set_ta(key, "", readonly=(key == "MA"))
        self.status.config(text="Очищено.", fg="#a0aec0")

    def _run(self):
        self.status.config(text="⏳ Обчислення...", fg="#fbd38d")
        self.update()
        threading.Thread(target=self._compute, daemon=True).start()

    def _compute(self):
        try:
            n = self._get_n()
            a = float(self.ea.get())
            b = float(self.eb.get())
            g = float(self.eg.get())
            MB = parse_matrix(self._get_ta("MB"), n)
            MC = parse_matrix(self._get_ta("MC"), n)
            MD = parse_matrix(self._get_ta("MD"), n)
        except Exception as ex:
            self.after(0, lambda: messagebox.showerror("Помилка вводу", str(ex)))
            self.after(0, lambda: self.status.config(text="Помилка.", fg="#fc8181"))
            return

        MA, elapsed = parallel_calc(a, b, g, MB, MC, MD)

        self.after(0, lambda: self._set_ta("MA", fmt_matrix(MA), readonly=True))
        self.after(0, lambda: self.status.config(
            text=f"✔ Готово за {elapsed*1000:.1f} мс  |  "
                 f"3 процеси паралельно  |  розмір {n}×{n}",
            fg="#68d391"))


# ── точка входу ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    mp.freeze_support()
    App().mainloop()