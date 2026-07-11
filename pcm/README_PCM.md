# Pubblicare il plugin sul KiCad Plugin & Content Manager (PCM)

Questa cartella contiene tutto il necessario per pubblicare il plugin
**Resistor Combination Calculator** sul gestore integrato di KiCad, così
che gli utenti possano installarlo con un clic da *Plugin e Contenuti*.

Il PCM supporta i plugin **IPC** tramite il campo `runtime: "ipc"`.

## File

- `build_pcm.py` — genera l'archivio e il `metadata.json` (calcola da solo
  `sha256`, `download_size`, `install_size`). In cima c'è la sezione
  **CONFIG** con i dati da compilare.
- `icon.png` — icona 64×64 mostrata nel PCM.
- `dist/` — output generato (archivio + metadata di submission).

## Prerequisiti

- Un account **GitHub o GitLab** dove pubblicare l'archivio come *release*
  (serve un `download_url` pubblico e stabile).
- Un account **GitLab** per aprire la merge request al repository dei
  metadata di KiCad.

## Procedura

### 1. Compila la CONFIG

Apri `build_pcm.py` e imposta almeno:

- `IDENTIFIER` — reverse-DNS, es. `com.github.<utente>.resistor-calc`
- `HOMEPAGE` — URL del tuo repo
- `DOWNLOAD_URL` — dove sarà l'archivio nella release
- `AUTHOR_CONTACT` — verifica l'email (è pubblica)

### 2. Genera il pacchetto

```bash
python3 build_pcm.py
```

Crea `dist/<identifier>-<version>.zip` e
`dist/submit/<identifier>/metadata.json`.

### 3. Pubblica l'archivio come release

Carica `dist/<identifier>-<version>.zip` come asset di una *release*
(tag `v1.0.0`) sul tuo repo GitHub/GitLab. Verifica che il
`DOWNLOAD_URL` in CONFIG corrisponda esattamente all'URL dell'asset.

### 4. Riesegui lo script

```bash
python3 build_pcm.py
```

Così `download_sha256` e `download_size` nel metadata di submission
corrispondono **esattamente** al file effettivamente pubblicato (il PCM
verifica lo sha256 al download).

### 5. Apri la merge request al repository metadata

1. Fai il fork di `https://gitlab.com/kicad/addons/metadata`.
2. Crea la cartella `packages/<identifier>/` e copiaci dentro il
   `dist/submit/<identifier>/metadata.json` generato.
3. Commit con **DCO sign-off** (`git commit -s`) e apri la merge request.
   Nella descrizione **dichiara che il codice è stato sviluppato con
   l'assistenza di un LLM** (buona pratica, come richiesto altrove da KiCad).

I revisori validano il metadata contro lo schema e provano il download.
Una volta accettato, il plugin compare nel PCM per tutti gli utenti.

## Note

- `status` può essere `testing` per un primo rilascio prudente, poi
  `stable`.
- Per aggiornare in futuro: alza `VERSION`, rigenera, pubblica una nuova
  release e invia una MR che aggiunge la nuova voce all'array `versions`.
- Validatore locale opzionale: `pip install jsonschema` e confronta il
  metadata con lo schema `https://go.kicad.org/pcm/schemas/v2`.
