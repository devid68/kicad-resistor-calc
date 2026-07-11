# Resistor Combination Calculator

Strumento per trovare **combinazioni di resistenze standard** (2, 3 o 4
componenti) che, collegate tutte in **serie** oppure tutte in
**parallelo**, approssimano un valore desiderato entro una tolleranza.
Segnala inoltre se il valore richiesto è già un valore standard di una
serie E.

Rispetto alla calcolatrice interna di KiCad, copre anche le serie **E48**
ed **E96**.

Disponibile in due forme, che condividono lo stesso motore di calcolo:

- **Applicazione standalone** (CLI + GUI Tkinter) per l'uso sul PC.
- **Plugin per KiCad** (IPC API, GUI wxPython) integrato nella barra
  strumenti dell'editor schematico e dell'editor PCB.

## Struttura del repository

```
resistor_pairs.py          Motore di calcolo (CLI) — libreria standard, zero dipendenze
resistor_pairs_gui.py      GUI standalone (Tkinter)
kicad_plugin/resistor-calc/ Plugin KiCad (IPC API, GUI wxPython) + INSTALL.md
pcm/                        Confezionamento per il Plugin & Content Manager di KiCad
```

## Applicazione standalone

### Riga di comando

```bash
python3 resistor_pairs.py "2490R" "1%"
```

Default: serie E96, collegamento in parallelo, 2 resistenze, 30 risultati.

Altri esempi:

```bash
python3 resistor_pairs.py "2.49k" "1%" --series E24
python3 resistor_pairs.py "10k" "0.5%" --mode series
python3 resistor_pairs.py "1234" "1%" --components 3
python3 resistor_pairs.py "12345" "0.5%" --components 4 --mode series
python3 resistor_pairs.py "2490R" "1%" --all-series
python3 resistor_pairs.py "2490R" "1%" --no-equal
python3 resistor_pairs.py "2490R" "1%" --max-results 100
```

Senza parametri, il programma chiede valore e tolleranza in modo interattivo.

### Interfaccia grafica

```bash
python3 resistor_pairs_gui.py
```

Si impostano valore, tolleranza, serie (anche "Tutte"), collegamento
(serie/parallelo), numero di resistenze (2/3/4), numero massimo di
risultati e l'inclusione delle combinazioni con resistenze uguali.

- La nota sul valore standard si aggiorna in tempo reale mentre si digita.
- `Invio` avvia il calcolo; i casi più pesanti girano in un thread
  separato senza bloccare la finestra.
- Doppio clic su una riga la copia negli appunti.

### Requisiti (standalone)

- Python 3.10 o successivo.
- Nessuna dipendenza esterna: la GUI usa Tkinter (libreria standard; su
  Debian/Ubuntu il pacchetto è `python3-tk`).

## Plugin per KiCad

Il plugin usa la nuova **IPC API** (KiCad 9/10, a prova di futuro: gli
Action Plugin SWIG verranno rimossi in KiCad 11) e una GUI **wxPython**
(la toolkit inclusa nell'ambiente Python di KiCad).

### Installazione dal Plugin & Content Manager (consigliata)

Una volta pubblicato, il plugin è installabile con un clic da KiCad:
*Plugin e Contenuti → cerca "Resistor"*.

### Installazione manuale (sviluppo)

Vedi [`kicad_plugin/resistor-calc/INSTALL.md`](kicad_plugin/resistor-calc/INSTALL.md).
In breve, su Linux:

```bash
cd kicad_plugin/resistor-calc
./install.sh        # rileva Flatpak/nativo e crea un symlink nella cartella plugin
```

Riavvia KiCad, apri l'editor schematico o PCB: l'icona **Resistor
Calculator** compare nella barra strumenti (alla prima esecuzione KiCad
crea l'ambiente virtuale del plugin, quindi l'icona può tardare qualche
secondo).

## Dettagli di calcolo

### Numero di resistenze e topologia

Le combinazioni a 3 o 4 resistenze usano un collegamento **omogeneo**:
tutte in serie oppure tutte in parallelo. Non vengono generate topologie
miste (serie + parallelo).

### Formati di valore riconosciuti

`2490`, `2490R`, `2.49k`, `2k49`, `4R7`, `1M`.

### Valore standard

Il programma indica in quali serie E (E6, E12, E24, E48, E96) il valore è
standard. Il riconoscimento usa una tolleranza molto stretta (0,1%), così
da assorbire solo l'arrotondamento di scrittura (es. `2.49k` = 2490 Ω)
senza falsi positivi.

### Nota sulla tolleranza

La tolleranza riguarda l'errore del valore **nominale** della combinazione
rispetto al valore desiderato. Non viene ancora calcolato il caso peggiore
dovuto alla tolleranza reale dei singoli componenti.

## Licenza

[GPL-3.0-or-later](LICENSE).
