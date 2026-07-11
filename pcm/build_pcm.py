#!/usr/bin/env python3
"""
Costruisce il pacchetto per il KiCad Plugin and Content Manager (PCM).

Produce due cose in `dist/`:

1. `<identifier>-<version>.zip`  → l'archivio del pacchetto, da caricare in
   una release pubblica (GitHub/GitLab) per ottenere il `download_url`.
2. `submit/<identifier>/metadata.json` → il file da inviare, tramite merge
   request, al repository ufficiale https://gitlab.com/kicad/addons/metadata
   (con `download_url`, `download_sha256`, `download_size`, `install_size`
   già calcolati).

Struttura interna dell'archivio (richiesta dal PCM per un plugin IPC:
il `plugin.json` deve stare in una sottocartella di `plugins/`):

    metadata.json
    plugins/resistor-calc/{plugin.json, ipc_entry.py, *.py, requirements.txt,
                           resources/icon-light.png, icon-dark.png}
    resources/icon.png            (64x64, icona mostrata nel PCM)

Uso:
    1) Compila la sezione CONFIG qui sotto con i tuoi dati.
    2) Esegui:  python3 build_pcm.py
    3) Carica dist/<...>.zip come release e incolla l'URL in DOWNLOAD_URL.
    4) Riesegui lo script (ora sha256/size sono coerenti col file pubblicato).
    5) Copia dist/submit/<identifier>/ dentro packages/ del metadata repo e
       apri la merge request.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import zipfile

# ============================== CONFIG ==============================
# Sostituisci devid68 con il tuo utente GitHub/GitLab e adegua gli URL.
IDENTIFIER = "com.github.devid68.resistor-calc"
VERSION = "1.0.0"
STATUS = "stable"          # stable | testing | development | deprecated
KICAD_VERSION = "9.0"      # versione minima di KiCad (IPC disponibile da 9.0)

NAME = "Resistor Combination Calculator"
DESCRIPTION = "Trova combinazioni di 2/3/4 resistenze standard (E6..E96)."
DESCRIPTION_FULL = (
    "Calcolatrice che trova combinazioni di 2, 3 o 4 resistenze standard "
    "delle serie E (E6, E12, E24, E48, E96) collegate tutte in serie oppure "
    "tutte in parallelo, per approssimare un valore desiderato entro una "
    "tolleranza. Segnala inoltre se il valore richiesto e' gia' un valore "
    "standard di una serie E. A differenza della calcolatrice interna di "
    "KiCad, copre anche le serie E48 ed E96. L'azione compare nella barra "
    "strumenti dell'editor schematico e dell'editor PCB."
)
AUTHOR_NAME = "Devid Spagni"
AUTHOR_CONTACT = "devid.spagni@gmail.com"   # mostrato pubblicamente: adegua se vuoi
LICENSE = "GPL-3.0-or-later"
HOMEPAGE = "https://github.com/devid68/kicad-resistor-calc"
TAGS = ["calculator", "resistor", "eseries", "utility"]

# URL da cui il PCM scarichera' l'archivio (dopo aver creato la release).
# Lascialo com'e' finche' non hai l'URL definitivo: lo script funziona lo
# stesso, ma per la submission finale deve puntare al file realmente caricato.
DOWNLOAD_URL = (
    f"https://github.com/devid68/kicad-resistor-calc/releases/download/"
    f"v{VERSION}/{IDENTIFIER}-{VERSION}.zip"
)
# ===================================================================

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_PLUGIN = os.path.normpath(os.path.join(HERE, "..", "kicad_plugin", "resistor-calc"))
ICON_PCM = os.path.join(HERE, "icon.png")

BUILD = os.path.join(HERE, "build")
PKG = os.path.join(BUILD, "pkg")
DIST = os.path.join(HERE, "dist")

# File del plugin da includere (esclude materiale di sola installazione manuale).
PLUGIN_FILES = [
    "plugin.json",
    "ipc_entry.py",
    "resistor_pairs.py",
    "resistor_pairs_wx.py",
    "requirements.txt",
    os.path.join("resources", "icon-light.png"),
    os.path.join("resources", "icon-dark.png"),
]


def base_metadata() -> dict:
    return {
        "$schema": "https://go.kicad.org/pcm/schemas/v2",
        "name": NAME,
        "description": DESCRIPTION,
        "description_full": DESCRIPTION_FULL,
        "identifier": IDENTIFIER,
        "type": "plugin",
        "author": {"name": AUTHOR_NAME, "contact": {"email": AUTHOR_CONTACT}},
        "license": LICENSE,
        "resources": {"homepage": HOMEPAGE},
        "tags": TAGS,
    }


def version_entry(with_download: bool, sha256="", dl_size=0, inst_size=0) -> dict:
    entry = {
        "version": VERSION,
        "status": STATUS,
        "kicad_version": KICAD_VERSION,
        "runtime": "ipc",
    }
    if with_download:
        entry.update({
            "download_url": DOWNLOAD_URL,
            "download_sha256": sha256,
            "download_size": dl_size,
            "install_size": inst_size,
        })
    return entry


def copy_plugin_into(dest_root: str) -> None:
    dest = os.path.join(dest_root, "plugins", "resistor-calc")
    for rel in PLUGIN_FILES:
        src = os.path.join(SRC_PLUGIN, rel)
        dst = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)


def build() -> None:
    if os.path.isdir(BUILD):
        shutil.rmtree(BUILD)
    os.makedirs(PKG)
    os.makedirs(DIST, exist_ok=True)

    # 1) contenuto del pacchetto
    copy_plugin_into(PKG)
    os.makedirs(os.path.join(PKG, "resources"), exist_ok=True)
    shutil.copy2(ICON_PCM, os.path.join(PKG, "resources", "icon.png"))

    # metadata.json interno (SENZA le chiavi download_*)
    meta_pkg = base_metadata()
    meta_pkg["versions"] = [version_entry(with_download=False)]
    with open(os.path.join(PKG, "metadata.json"), "w", encoding="utf-8") as f:
        json.dump(meta_pkg, f, indent=2, ensure_ascii=False)
        f.write("\n")

    # 2) dimensione a installazione = somma dei file estratti
    install_size = 0
    for root, _dirs, files in os.walk(PKG):
        for name in files:
            install_size += os.path.getsize(os.path.join(root, name))

    # 3) crea lo ZIP (deterministico: percorsi ordinati)
    zip_path = os.path.join(DIST, f"{IDENTIFIER}-{VERSION}.zip")
    paths = []
    for root, _dirs, files in os.walk(PKG):
        for name in files:
            full = os.path.join(root, name)
            paths.append((full, os.path.relpath(full, PKG)))
    paths.sort(key=lambda p: p[1])
    # Archivio deterministico: timestamp fisso e ordine stabile, così lo
    # stesso contenuto produce sempre lo stesso sha256 (il PCM lo verifica).
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for full, arc in paths:
            info = zipfile.ZipInfo(arc, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(full, "rb") as fp:
                zf.writestr(info, fp.read())

    # 4) sha256 e dimensione dell'archivio
    sha = hashlib.sha256()
    with open(zip_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            sha.update(chunk)
    download_size = os.path.getsize(zip_path)
    download_sha256 = sha.hexdigest()

    # 5) metadata.json per la submission (CON download_*)
    submit_dir = os.path.join(DIST, "submit", IDENTIFIER)
    os.makedirs(submit_dir, exist_ok=True)
    meta_submit = base_metadata()
    meta_submit["versions"] = [version_entry(
        with_download=True,
        sha256=download_sha256,
        dl_size=download_size,
        inst_size=install_size,
    )]
    with open(os.path.join(submit_dir, "metadata.json"), "w", encoding="utf-8") as f:
        json.dump(meta_submit, f, indent=2, ensure_ascii=False)
        f.write("\n")

    placeholder = "USERNAME" in IDENTIFIER or "USERNAME" in DOWNLOAD_URL
    print("── Pacchetto PCM costruito ──────────────────────────────")
    print(f"Archivio       : {zip_path}")
    print(f"  download_size : {download_size} byte")
    print(f"  sha256        : {download_sha256}")
    print(f"  install_size  : {install_size} byte")
    print(f"Metadata submit: {os.path.join(submit_dir, 'metadata.json')}")
    print("─────────────────────────────────────────────────────────")
    if placeholder:
        print("⚠  Attenzione: IDENTIFIER/DOWNLOAD_URL contengono ancora "
              "'USERNAME'.\n   Compila la sezione CONFIG con i tuoi dati e "
              "riesegui lo script.")


if __name__ == "__main__":
    build()
