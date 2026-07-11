#!/usr/bin/env python3
"""
Interfaccia grafica wxPython per la ricerca di combinazioni di resistenze.

Questa variante usa wxPython perché è la toolkit disponibile all'interno
dell'ambiente Python di KiCad (dove Tkinter non è incluso). Riutilizza lo
stesso core di calcolo `resistor_pairs` della versione standalone.

Può essere avviata anche da sola:
    python3 resistor_pairs_wx.py

Licenza: GPL-3.0-or-later
"""

from __future__ import annotations

import threading

import wx

from resistor_pairs import (
    SERIES_ORDER,
    format_resistance,
    parse_resistance,
    parse_tolerance,
    search_combos,
    standard_series,
)

ALL_SERIES = "Tutte"


class ResistorFrame(wx.Frame):
    def __init__(self, parent=None):
        super().__init__(
            parent,
            title="Resistor Calculator — combinazioni di resistenze",
            size=(880, 560),
        )
        self.SetMinSize((820, 520))

        self._busy = False
        self._last_mode = "parallel"
        self._current_n = 2

        panel = wx.Panel(self)
        outer = wx.BoxSizer(wx.VERTICAL)

        outer.Add(self._build_inputs(panel), 0, wx.EXPAND | wx.ALL, 8)
        outer.Add(self._build_results(panel), 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        panel.SetSizer(outer)

        self.CreateStatusBar()
        self.SetStatusText("Pronto.")

        # Nota valore standard aggiornata mentre si digita.
        self.txt_target.Bind(wx.EVT_TEXT, self._on_target_change)
        self._update_standard_label()

        # Invio nel campo valore/tolleranza avvia il calcolo.
        self.txt_target.Bind(wx.EVT_TEXT_ENTER, self._on_calculate)
        self.txt_tol.Bind(wx.EVT_TEXT_ENTER, self._on_calculate)

        self.Centre()

    # ------------------------------------------------------------------ UI
    def _build_inputs(self, panel):
        box = wx.StaticBox(panel, label="Parametri")
        sizer = wx.StaticBoxSizer(box, wx.VERTICAL)
        parent = box

        grid = wx.FlexGridSizer(rows=2, cols=4, vgap=6, hgap=8)
        grid.AddGrowableCol(1, 1)
        grid.AddGrowableCol(3, 1)

        # Valore e tolleranza.
        grid.Add(wx.StaticText(parent, label="Valore desiderato:"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        self.txt_target = wx.TextCtrl(parent, value="2490R",
                                      style=wx.TE_PROCESS_ENTER)
        grid.Add(self.txt_target, 1, wx.EXPAND)

        grid.Add(wx.StaticText(parent, label="Tolleranza:"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        self.txt_tol = wx.TextCtrl(parent, value="1%",
                                   style=wx.TE_PROCESS_ENTER)
        grid.Add(self.txt_tol, 1, wx.EXPAND)

        # Serie e collegamento.
        grid.Add(wx.StaticText(parent, label="Serie:"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        self.choice_series = wx.Choice(parent, choices=[ALL_SERIES] + SERIES_ORDER)
        self.choice_series.SetStringSelection("E96")
        grid.Add(self.choice_series, 1, wx.EXPAND)

        grid.Add(wx.StaticText(parent, label="Collegamento:"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        self.radio_mode = wx.RadioBox(
            parent, choices=["Parallelo", "Serie"], style=wx.RA_HORIZONTAL
        )
        grid.Add(self.radio_mode, 0, wx.EXPAND)

        sizer.Add(grid, 0, wx.EXPAND | wx.ALL, 6)

        # Nota valore standard.
        self.lbl_standard = wx.StaticText(parent, label="")
        sizer.Add(self.lbl_standard, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        # Riga inferiore: N resistenze, opzioni, pulsante.
        row = wx.BoxSizer(wx.HORIZONTAL)
        self.radio_n = wx.RadioBox(
            parent, label="N. resistenze", choices=["2", "3", "4"],
            style=wx.RA_HORIZONTAL,
        )
        row.Add(self.radio_n, 0, wx.RIGHT, 12)

        self.chk_equal = wx.CheckBox(parent, label="Includi resistenze uguali")
        self.chk_equal.SetValue(True)
        row.Add(self.chk_equal, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 12)

        row.Add(wx.StaticText(parent, label="Max risultati:"), 0,
                wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
        self.spin_max = wx.SpinCtrl(parent, min=1, max=500, initial=30)
        row.Add(self.spin_max, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 12)

        row.AddStretchSpacer(1)
        self.btn_calc = wx.Button(parent, label="Calcola")
        self.btn_calc.Bind(wx.EVT_BUTTON, self._on_calculate)
        row.Add(self.btn_calc, 0, wx.ALIGN_CENTER_VERTICAL)

        sizer.Add(row, 0, wx.EXPAND | wx.ALL, 6)
        return sizer

    def _build_results(self, panel):
        box = wx.StaticBox(panel, label="Risultati")
        sizer = wx.StaticBoxSizer(box, wx.VERTICAL)

        self.list = wx.ListCtrl(box, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.list.Bind(wx.EVT_LIST_ITEM_ACTIVATED, self._copy_selected_row)
        self._configure_columns(2)

        sizer.Add(self.list, 1, wx.EXPAND | wx.ALL, 6)
        return sizer

    def _configure_columns(self, n):
        self.list.ClearAll()
        self.list.InsertColumn(0, "#", width=48, format=wx.LIST_FORMAT_RIGHT)
        for i in range(n):
            self.list.InsertColumn(1 + i, f"R{i + 1}", width=120,
                                   format=wx.LIST_FORMAT_RIGHT)
        self.list.InsertColumn(1 + n, "Equivalente", width=150,
                               format=wx.LIST_FORMAT_RIGHT)
        self.list.InsertColumn(2 + n, "Errore", width=110,
                               format=wx.LIST_FORMAT_RIGHT)
        self._current_n = n

    # -------------------------------------------------------------- azioni
    def _on_target_change(self, _evt):
        self._update_standard_label()

    def _update_standard_label(self):
        text = self.txt_target.GetValue().strip()
        if not text:
            self.lbl_standard.SetLabel("")
            return
        try:
            value = parse_resistance(text)
        except ValueError:
            self.lbl_standard.SetLabel("")
            return
        if value <= 0:
            self.lbl_standard.SetLabel("")
            return

        hits = standard_series(value)
        if hits:
            self.lbl_standard.SetForegroundColour(wx.Colour(26, 107, 26))
            self.lbl_standard.SetLabel(
                f"✓ {format_resistance(value)} è un valore standard: "
                f"{', '.join(hits)}"
            )
        else:
            self.lbl_standard.SetForegroundColour(wx.Colour(138, 109, 0))
            self.lbl_standard.SetLabel(
                f"• {format_resistance(value)} non è un valore standard "
                f"delle serie E"
            )
        self.lbl_standard.GetParent().Layout()

    def _on_calculate(self, _evt):
        if self._busy:
            return
        try:
            target = parse_resistance(self.txt_target.GetValue())
            tolerance = parse_tolerance(self.txt_tol.GetValue())
        except ValueError as exc:
            wx.MessageBox(str(exc), "Dati non validi", wx.OK | wx.ICON_ERROR)
            return
        if target <= 0:
            wx.MessageBox("Il valore resistivo deve essere maggiore di zero.",
                          "Dati non validi", wx.OK | wx.ICON_ERROR)
            return

        selected = self.choice_series.GetStringSelection()
        series_list = SERIES_ORDER if selected == ALL_SERIES else [selected]
        params = dict(
            target=target,
            tolerance=tolerance,
            mode="parallel" if self.radio_mode.GetSelection() == 0 else "series",
            n_components=int(self.radio_n.GetStringSelection()),
            max_results=int(self.spin_max.GetValue()),
            include_equal=self.chk_equal.GetValue(),
            series_list=series_list,
            selected=selected,
        )

        self._configure_columns(params["n_components"])

        self._busy = True
        self.btn_calc.Disable()
        self.btn_calc.SetLabel("Calcolo…")
        self.SetStatusText("Calcolo in corso…")

        threading.Thread(target=self._worker, args=(params,), daemon=True).start()

    def _worker(self, params):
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
            wx.CallAfter(self._on_done, params, groups, total, None)
        except Exception as exc:  # pragma: no cover
            wx.CallAfter(self._on_done, params, None, 0, str(exc))

    def _on_done(self, params, groups, total, error):
        self._busy = False
        self.btn_calc.Enable()
        self.btn_calc.SetLabel("Calcola")

        if error is not None:
            self.SetStatusText("Errore durante il calcolo.")
            wx.MessageBox(error, "Errore", wx.OK | wx.ICON_ERROR)
            return

        self._populate(params, groups)

        mode_text = "parallelo" if params["mode"] == "parallel" else "serie"
        scope = "tutte le serie" if params["selected"] == ALL_SERIES else params["selected"]
        if total:
            self.SetStatusText(
                f"{total} combinazioni — {format_resistance(params['target'])} "
                f"±{params['tolerance']:g}%, {params['n_components']} resistenze in "
                f"{mode_text} ({scope})."
            )
        else:
            self.SetStatusText(
                "Nessuna combinazione trovata entro la tolleranza richiesta."
            )

    def _populate(self, params, groups):
        self._last_mode = params["mode"]
        n = params["n_components"]
        show_group = params["selected"] == ALL_SERIES
        self.list.DeleteAllItems()

        grey = wx.Colour(221, 230, 240)
        alt = wx.Colour(244, 244, 244)
        row = 0
        for series_name, results in groups:
            if show_group and results:
                idx = self.list.InsertItem(row, f"— {series_name} —")
                self.list.SetItemBackgroundColour(idx, grey)
                row += 1
            for index, result in enumerate(results, 1):
                idx = self.list.InsertItem(row, str(index))
                col = 1
                for r in result.resistors:
                    self.list.SetItem(idx, col, format_resistance(r))
                    col += 1
                self.list.SetItem(idx, col, format_resistance(result.equivalent))
                self.list.SetItem(idx, col + 1, f"{result.error_percent:+.4f}%")
                if row % 2:
                    self.list.SetItemBackgroundColour(idx, alt)
                row += 1

    def _copy_selected_row(self, evt):
        idx = evt.GetIndex()
        first = self.list.GetItemText(idx, 1)
        if not first.strip():
            return
        n = self._current_n
        resistors = [self.list.GetItemText(idx, 1 + i) for i in range(n)]
        equivalent = self.list.GetItemText(idx, 1 + n)
        error = self.list.GetItemText(idx, 2 + n)
        joiner = "  ∥  " if self._last_mode == "parallel" else "  +  "
        text = joiner.join(resistors) + f"  =  {equivalent}  ({error})"
        if wx.TheClipboard.Open():
            wx.TheClipboard.SetData(wx.TextDataObject(text))
            wx.TheClipboard.Close()
            self.SetStatusText(f"Copiato negli appunti: {text}")


def main() -> int:
    app = wx.App(False)
    frame = ResistorFrame(None)
    frame.Show()
    app.MainLoop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
