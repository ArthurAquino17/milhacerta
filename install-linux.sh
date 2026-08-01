#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SOURCE="${1:-$PROJECT_ROOT/dist/MilhaCerta}"
INSTALL_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/milhacerta/app"
BIN_DIR="$HOME/.local/bin"
APPLICATIONS_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"

if [[ ! -x "$SOURCE/MilhaCerta" ]]; then
    echo "Executavel nao encontrado em $SOURCE. Rode ./build.sh primeiro." >&2
    exit 1
fi

mkdir -p "$INSTALL_DIR" "$BIN_DIR" "$APPLICATIONS_DIR"
cp -a "$SOURCE/." "$INSTALL_DIR/"
ln -sfn "$INSTALL_DIR/MilhaCerta" "$BIN_DIR/milhacerta"

DESKTOP_FILE="$APPLICATIONS_DIR/milhacerta.desktop"
{
    echo '[Desktop Entry]'
    echo 'Type=Application'
    echo 'Name=MilhaCerta'
    echo 'Comment=Comparador e gerenciador de milhas'
    echo "Exec=$BIN_DIR/milhacerta"
    echo 'Terminal=false'
    echo 'Categories=Office;Finance;'
} > "$DESKTOP_FILE"
chmod 755 "$DESKTOP_FILE"

echo "MilhaCerta instalado. Execute: milhacerta"
