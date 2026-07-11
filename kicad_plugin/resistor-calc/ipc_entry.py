#!/usr/bin/env python3
"""
Entrypoint del plugin IPC per KiCad.

KiCad avvia questo script in un interprete Python esterno (con un
ambiente virtuale gestito automaticamente). La calcolatrice è puramente
locale: non legge né modifica il circuito stampato, quindi non è
necessario collegarsi al socket IPC di KiCad — l'entrypoint si limita ad
aprire la finestra della calcolatrice.

La GUI usa wxPython, la toolkit disponibile nell'ambiente Python di KiCad
(Tkinter non è incluso). Il core di calcolo è condiviso con la versione
standalone.
"""

from __future__ import annotations

import os
import sys


def main() -> int:
    # Assicura che i moduli del plugin (core + GUI) siano importabili
    # indipendentemente dalla directory di lavoro con cui KiCad ci avvia.
    plugin_dir = os.path.dirname(os.path.abspath(__file__))
    if plugin_dir not in sys.path:
        sys.path.insert(0, plugin_dir)

    try:
        import resistor_pairs_wx
    except Exception as exc:  # pragma: no cover - percorso di sola diagnostica
        _report_error(
            "Impossibile importare la GUI della calcolatrice.\n\n"
            f"Dettaglio: {exc}"
        )
        return 1

    try:
        return resistor_pairs_wx.main()
    except Exception as exc:  # pragma: no cover - percorso di sola diagnostica
        _report_error(f"Errore durante l'avvio della calcolatrice.\n\n{exc}")
        return 1


def _report_error(message: str) -> None:
    """Segnala un errore all'utente e sullo standard error (log di KiCad)."""
    print(f"[resistor-calc] {message}", file=sys.stderr)
    try:
        import wx

        app = wx.App(False)
        wx.MessageBox(message, "Resistor Calculator", wx.OK | wx.ICON_ERROR)
        app.Destroy()
    except Exception:
        # Se nemmeno wxPython è disponibile resta il messaggio su stderr.
        pass


if __name__ == "__main__":
    raise SystemExit(main())
