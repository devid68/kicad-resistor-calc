#!/usr/bin/env bash
#
# Installa il plugin "Resistor Combination Calculator" creando un symlink
# nella cartella dei plugin IPC di KiCad (Linux).
#
# Rileva automaticamente sia le installazioni native sia quelle Flatpak.
#
# Uso:
#   ./install.sh              installa per la versione KiCad rilevata
#   ./install.sh 10.0         forza una versione specifica
#   ./install.sh --copy       copia la cartella invece di creare un symlink
#   ./install.sh --native     forza il percorso nativo (non Flatpak)
#
set -euo pipefail

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

FLATPAK_BASE="$HOME/.var/app/org.kicad.KiCad/data/kicad"
NATIVE_BASE="$HOME/.local/share/KiCad"

COPY=0
FORCE_NATIVE=0
VERSION=""
for arg in "$@"; do
    case "$arg" in
        --copy) COPY=1 ;;
        --native) FORCE_NATIVE=1 ;;
        *) VERSION="$arg" ;;
    esac
done

# Sceglie la base: Flatpak se presente (e non forzato nativo), altrimenti nativa.
if [[ "$FORCE_NATIVE" -eq 0 && -d "$FLATPAK_BASE" ]]; then
    BASE="$FLATPAK_BASE"
    KIND="Flatpak"
else
    BASE="$NATIVE_BASE"
    KIND="nativo"
fi

# Rileva la versione se non indicata: la più recente già presente, altrimenti 10.0.
if [[ -z "$VERSION" ]]; then
    if [[ -d "$BASE" ]]; then
        VERSION="$(ls -1 "$BASE" 2>/dev/null | grep -E '^[0-9]+\.[0-9]+$' | sort -V | tail -n1 || true)"
    fi
    VERSION="${VERSION:-10.0}"
fi

DEST_DIR="$BASE/$VERSION/plugins"
DEST="$DEST_DIR/resistor-calc"

echo "Sorgente     : $SRC_DIR"
echo "Installazione: $KIND"
echo "Versione     : $VERSION"
echo "Destinazione : $DEST"

mkdir -p "$DEST_DIR"

if [[ -e "$DEST" || -L "$DEST" ]]; then
    echo "Rimuovo l'installazione precedente."
    rm -rf "$DEST"
fi

if [[ "$COPY" -eq 1 ]]; then
    cp -r "$SRC_DIR" "$DEST"
    echo "Copiato."
else
    ln -s "$SRC_DIR" "$DEST"
    echo "Collegamento creato (symlink)."
fi

echo
echo "Fatto. Riavvia KiCad e apri l'editor PCB: alla prima esecuzione"
echo "KiCad creerà l'ambiente del plugin (l'icona può tardare qualche secondo)."
