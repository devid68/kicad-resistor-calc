# Installazione del plugin — Resistor Combination Calculator (IPC API)

Plugin per **KiCad 9/10** basato sulla nuova **IPC API** (a prova di
futuro: gli Action Plugin SWIG verranno rimossi in KiCad 11).

L'azione compare nell'**editor PCB (pcbnew)** — proprio dove lavori
quando sbrogli — e apre la calcolatrice di combinazioni di resistenze.

La GUI usa **wxPython**, la toolkit già presente nell'ambiente Python di
KiCad (Tkinter non è incluso, in particolare nel pacchetto Flatpak). Il
core di calcolo è condiviso con la versione standalone.

## Requisiti

- KiCad 9.0 o successivo con l'**API abilitata**
  (Preferenze → Plugin e Contenuti / API → "Enable KiCad API / IPC").
- Nessuna dipendenza Python esterna: la calcolatrice usa solo la libreria
  standard più wxPython (fornito dall'ambiente di KiCad) e non si collega
  al circuito stampato.

## Dove va installato

KiCad cerca i plugin IPC in una cartella che dipende dal tipo di
installazione, sotto la versione in uso.

- **Flatpak** (org.kicad.KiCad):
  `~/.var/app/org.kicad.KiCad/data/kicad/<versione>/plugins/`
  → es. `.../data/kicad/10.0/plugins/resistor-calc/`

  NB: è la cartella `plugins`, *non* `scripting/plugins` (quest'ultima è
  per i vecchi plugin SWIG).

- **Nativo** (Linux):
  `~/.local/share/KiCad/<versione>/plugins/`

- Windows: `Documents\KiCad\<versione>\plugins\`
- macOS: `~/Documents/KiCad/<versione>/plugins/`

## Installazione rapida (Linux)

```bash
./install.sh            # rileva Flatpak/nativo e la versione, crea un symlink
```

Il Flatpak di KiCad ha accesso alla home (`filesystems=home`), quindi il
symlink verso questa cartella di sviluppo funziona: ogni modifica ai
sorgenti è subito attiva (basta riavviare KiCad).

Opzioni:

```bash
./install.sh --copy     # copia invece di collegare
./install.sh 10.0       # forza una versione
./install.sh --native   # forza il percorso nativo invece del Flatpak
```

## Attivazione e dove trovare l'icona

1. **Chiudi completamente** KiCad (tutte le finestre, incluso il gestore
   progetti) e riaprilo: i plugin vengono letti all'avvio.
2. Apri un progetto e poi l'**editor del circuito stampato (pcbnew)**.
3. Alla prima esecuzione KiCad crea un ambiente virtuale per il plugin:
   l'icona può comparire con qualche secondo di ritardo. L'ambiente
   finisce in
   `~/.var/app/org.kicad.KiCad/cache/kicad/python-environments/` (Flatpak).
4. Cerca il pulsante **Resistor Calculator** (icona a zig-zag) nella
   **barra strumenti** dell'editor PCB.

   Nota: le azioni IPC **non** compaiono nel vecchio menu
   `Strumenti → Plugin esterni` (che mostra solo "Aggiorna plugin" /
   "Apri cartella plugin" per i plugin SWIG).

Se il pulsante non compare, apri **Preferenze → Editor PCB** (sezione
plugin/azioni) per abilitare il pulsante in toolbar, e controlla il log
dei messaggi dell'editor PCB (spesso segnala un problema nella creazione
dell'ambiente virtuale o nel caricamento del plugin).

## Disinstallazione

```bash
rm ~/.var/app/org.kicad.KiCad/data/kicad/10.0/plugins/resistor-calc
```
