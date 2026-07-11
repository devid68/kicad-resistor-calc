#!/usr/bin/env python3
"""
Interfaccia grafica per la ricerca di combinazioni di resistenze standard.

Riutilizza la logica di calcolo del modulo `resistor_pairs` (serie E,
parsing dei valori, ricerca di combinazioni di 2/3/4 resistenze in
serie/parallelo, riconoscimento dei valori standard) e la presenta in una
finestra Tkinter, senza dipendenze esterne.

Avvio:
    python3 resistor_pairs_gui.py

Licenza: GPL-3.0-or-later
"""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox

from resistor_pairs import (
    E_SERIES,
    SERIES_ORDER,
    format_resistance,
    parse_resistance,
    parse_tolerance,
    search_combos,
    standard_series,
)

ALL_SERIES = "Tutte"
MAX_COMPONENTS = 4


class ResistorPairsApp(ttk.Frame):
    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master, padding=12)
        self.master = master
        self.grid(row=0, column=0, sticky="nsew")

        master.title("Resistor Pairs — combinazioni di resistenze")
        master.minsize(820, 520)
        master.columnconfigure(0, weight=1)
        master.rowconfigure(0, weight=1)

        # Variabili di stato collegate ai widget.
        self.var_target = tk.StringVar(value="2490R")
        self.var_tolerance = tk.StringVar(value="1%")
        self.var_series = tk.StringVar(value="E96")
        self.var_mode = tk.StringVar(value="parallel")
        self.var_components = tk.IntVar(value=2)
        self.var_include_equal = tk.BooleanVar(value=True)
        self.var_max_results = tk.IntVar(value=30)
        self.var_status = tk.StringVar(value="Pronto.")
        self.var_standard = tk.StringVar(value="")

        # Comunicazione col thread di calcolo.
        self._result_queue: queue.Queue = queue.Queue()
        self._busy = False

        self._build_input_panel()
        self._build_results_table()
        self._build_status_bar()

        # Aggiornamento in tempo reale della nota sul valore standard.
        self.var_target.trace_add("write", lambda *_: self._update_standard_label())
        self._update_standard_label()

        # Scorciatoie: Invio calcola, Esc chiude.
        master.bind("<Return>", lambda _e: self.on_calculate())
        master.bind("<KP_Enter>", lambda _e: self.on_calculate())
        master.bind("<Escape>", lambda _e: master.destroy())

        self.entry_target.focus_set()

    # ------------------------------------------------------------------ UI
    def _build_input_panel(self) -> None:
        panel = ttk.LabelFrame(self, text="Parametri", padding=10)
        panel.grid(row=0, column=0, sticky="ew")
        panel.columnconfigure(1, weight=1)
        panel.columnconfigure(3, weight=1)

        # Riga 0: valore desiderato e tolleranza.
        ttk.Label(panel, text="Valore desiderato:").grid(
            row=0, column=0, sticky="w", padx=(0, 6), pady=4
        )
        self.entry_target = ttk.Entry(panel, textvariable=self.var_target, width=16)
        self.entry_target.grid(row=0, column=1, sticky="ew", padx=(0, 16), pady=4)

        ttk.Label(panel, text="Tolleranza:").grid(
            row=0, column=2, sticky="w", padx=(0, 6), pady=4
        )
        self.entry_tolerance = ttk.Entry(
            panel, textvariable=self.var_tolerance, width=10
        )
        self.entry_tolerance.grid(row=0, column=3, sticky="w", pady=4)

        # Riga 1: nota sul valore standard (aggiornata in tempo reale).
        self.label_standard = ttk.Label(
            panel, textvariable=self.var_standard, foreground="#1a6b1a"
        )
        self.label_standard.grid(
            row=1, column=0, columnspan=4, sticky="w", pady=(0, 6)
        )

        # Riga 2: serie e collegamento.
        ttk.Label(panel, text="Serie:").grid(
            row=2, column=0, sticky="w", padx=(0, 6), pady=4
        )
        series_values = [ALL_SERIES] + SERIES_ORDER
        self.combo_series = ttk.Combobox(
            panel,
            textvariable=self.var_series,
            values=series_values,
            state="readonly",
            width=13,
        )
        self.combo_series.grid(row=2, column=1, sticky="w", padx=(0, 16), pady=4)

        ttk.Label(panel, text="Collegamento:").grid(
            row=2, column=2, sticky="w", padx=(0, 6), pady=4
        )
        mode_frame = ttk.Frame(panel)
        mode_frame.grid(row=2, column=3, sticky="w", pady=4)
        ttk.Radiobutton(
            mode_frame, text="Parallelo", value="parallel", variable=self.var_mode
        ).pack(side="left")
        ttk.Radiobutton(
            mode_frame, text="Serie", value="series", variable=self.var_mode
        ).pack(side="left", padx=(10, 0))

        # Riga 3: numero di resistenze.
        ttk.Label(panel, text="N. resistenze:").grid(
            row=3, column=0, sticky="w", padx=(0, 6), pady=4
        )
        comp_frame = ttk.Frame(panel)
        comp_frame.grid(row=3, column=1, sticky="w", pady=4)
        for n in (2, 3, 4):
            ttk.Radiobutton(
                comp_frame, text=str(n), value=n, variable=self.var_components
            ).pack(side="left", padx=(0, 8))

        # Riga 4: opzioni aggiuntive e pulsante.
        options_frame = ttk.Frame(panel)
        options_frame.grid(row=4, column=0, columnspan=3, sticky="w", pady=(8, 0))
        ttk.Checkbutton(
            options_frame,
            text="Includi resistenze di valore uguale",
            variable=self.var_include_equal,
        ).pack(side="left")
        ttk.Label(options_frame, text="Max risultati:").pack(
            side="left", padx=(16, 6)
        )
        ttk.Spinbox(
            options_frame,
            from_=1,
            to=500,
            textvariable=self.var_max_results,
            width=6,
        ).pack(side="left")

        self.btn_calculate = ttk.Button(
            panel, text="Calcola", command=self.on_calculate
        )
        self.btn_calculate.grid(row=4, column=3, sticky="e", pady=(8, 0))

    def _build_results_table(self) -> None:
        container = ttk.LabelFrame(self, text="Risultati", padding=(6, 6))
        container.grid(row=1, column=0, sticky="nsew", pady=(10, 6))
        container.columnconfigure(0, weight=1)
        container.rowconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)

        # La tabella parte a 2 resistenze; le colonne vengono ricostruite
        # a ogni calcolo in base al numero di resistenze scelto.
        self.tree = ttk.Treeview(container, show="headings", selectmode="browse")
        vsb = ttk.Scrollbar(container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        self.tree.tag_configure("odd", background="#f4f4f4")
        self.tree.tag_configure("group", background="#dde6f0")
        self.tree.bind("<Double-1>", self._copy_selected_row)

        self._configure_columns(2)

    def _configure_columns(self, n_components: int) -> None:
        columns = ["idx"]
        columns += [f"r{i + 1}" for i in range(n_components)]
        columns += ["equivalent", "error"]
        self.tree["columns"] = columns

        self.tree.heading("idx", text="#")
        self.tree.column("idx", width=48, anchor="center", stretch=False)
        for i in range(n_components):
            key = f"r{i + 1}"
            self.tree.heading(key, text=f"R{i + 1}")
            self.tree.column(key, width=130, anchor="e", stretch=True)
        self.tree.heading("equivalent", text="Equivalente")
        self.tree.column("equivalent", width=150, anchor="e", stretch=True)
        self.tree.heading("error", text="Errore")
        self.tree.column("error", width=110, anchor="e", stretch=True)

        self._current_columns = n_components

    def _build_status_bar(self) -> None:
        status = ttk.Frame(self)
        status.grid(row=2, column=0, sticky="ew")
        status.columnconfigure(0, weight=1)
        ttk.Separator(status, orient="horizontal").grid(
            row=0, column=0, sticky="ew", pady=(0, 4)
        )
        ttk.Label(status, textvariable=self.var_status, anchor="w").grid(
            row=1, column=0, sticky="ew"
        )

    # -------------------------------------------------------------- azioni
    def _update_standard_label(self) -> None:
        text = self.var_target.get().strip()
        if not text:
            self.var_standard.set("")
            return
        try:
            value = parse_resistance(text)
        except ValueError:
            self.var_standard.set("")
            return
        if value <= 0:
            self.var_standard.set("")
            return

        hits = standard_series(value)
        if hits:
            self.label_standard.configure(foreground="#1a6b1a")
            self.var_standard.set(
                f"✓ {format_resistance(value)} è un valore standard: "
                f"{', '.join(hits)}"
            )
        else:
            self.label_standard.configure(foreground="#8a6d00")
            self.var_standard.set(
                f"• {format_resistance(value)} non è un valore standard delle serie E"
            )

    def on_calculate(self) -> None:
        if self._busy:
            return
        try:
            target = parse_resistance(self.var_target.get())
            tolerance = parse_tolerance(self.var_tolerance.get())
        except ValueError as exc:
            messagebox.showerror("Dati non validi", str(exc))
            return

        if target <= 0:
            messagebox.showerror(
                "Dati non validi", "Il valore resistivo deve essere maggiore di zero."
            )
            return

        selected = self.var_series.get()
        series_to_search = SERIES_ORDER if selected == ALL_SERIES else [selected]
        params = dict(
            target=target,
            tolerance=tolerance,
            mode=self.var_mode.get(),
            n_components=int(self.var_components.get()),
            max_results=max(1, int(self.var_max_results.get())),
            include_equal=self.var_include_equal.get(),
            series_list=series_to_search,
            selected=selected,
        )

        # Ricostruisce le colonne in base al numero di resistenze e svuota
        # la tabella prima di avviare il calcolo in background.
        self._configure_columns(params["n_components"])
        self.tree.delete(*self.tree.get_children())

        self._busy = True
        self.btn_calculate.configure(state="disabled", text="Calcolo…")
        self.master.configure(cursor="watch")
        self.var_status.set("Calcolo in corso…")

        worker = threading.Thread(target=self._worker, args=(params,), daemon=True)
        worker.start()
        self.master.after(50, self._poll_result)

    def _worker(self, params: dict) -> None:
        try:
            groups = []
            total = 0
            for series_name in params["series_list"]:
                results = search_combos(
                    target=params["target"],
                    tolerance_percent=params["tolerance"],
                    series_name=series_name,
                    mode=params["mode"],
                    max_results=params["max_results"],
                    include_equal=params["include_equal"],
                    n_components=params["n_components"],
                )
                groups.append((series_name, results))
                total += len(results)
            self._result_queue.put(("ok", params, groups, total))
        except Exception as exc:  # difensivo: non far morire il thread in silenzio
            self._result_queue.put(("error", params, str(exc), 0))

    def _poll_result(self) -> None:
        try:
            payload = self._result_queue.get_nowait()
        except queue.Empty:
            self.master.after(50, self._poll_result)
            return

        self._busy = False
        self.btn_calculate.configure(state="normal", text="Calcola")
        self.master.configure(cursor="")

        status, params, data, total = payload
        if status == "error":
            self.var_status.set("Errore durante il calcolo.")
            messagebox.showerror("Errore", str(data))
            return

        self._populate_table(params, data)

        mode_text = "parallelo" if params["mode"] == "parallel" else "serie"
        scope = "tutte le serie" if params["selected"] == ALL_SERIES else params["selected"]
        if total:
            self.var_status.set(
                f"{total} combinazioni trovate — {format_resistance(params['target'])} "
                f"±{params['tolerance']:g}%, {params['n_components']} resistenze in "
                f"{mode_text} ({scope})."
            )
        else:
            self.var_status.set(
                "Nessuna combinazione trovata entro la tolleranza richiesta."
            )

    def _populate_table(self, params: dict, groups: list) -> None:
        self._last_mode = params["mode"]
        n = params["n_components"]
        blank_cols = 1 + n + 2  # idx + resistenze + equivalente + errore
        show_group = params["selected"] == ALL_SERIES
        row_counter = 0

        for series_name, results in groups:
            if show_group and results:
                values = [f"— {series_name} —"] + [""] * (blank_cols - 1)
                self.tree.insert("", "end", values=values, tags=("group",))
            for index, result in enumerate(results, 1):
                cells = [index]
                cells += [format_resistance(r) for r in result.resistors]
                cells += [
                    format_resistance(result.equivalent),
                    f"{result.error_percent:+.4f}%",
                ]
                tag = "odd" if row_counter % 2 else "even"
                self.tree.insert("", "end", values=cells, tags=(tag,))
                row_counter += 1

    def _copy_selected_row(self, _event: tk.Event) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        values = self.tree.item(selection[0], "values")
        if not values or not str(values[1]).strip():
            return
        n = self._current_columns
        resistors = values[1 : 1 + n]
        equivalent = values[1 + n]
        error = values[2 + n]
        joiner = "  ∥  " if getattr(self, "_last_mode", "parallel") == "parallel" else "  +  "
        text = joiner.join(resistors) + f"  =  {equivalent}  ({error})"
        self.master.clipboard_clear()
        self.master.clipboard_append(text)
        self.var_status.set(f"Copiato negli appunti: {text}")


def main() -> int:
    root = tk.Tk()
    ResistorPairsApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
