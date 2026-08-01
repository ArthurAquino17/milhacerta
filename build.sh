#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${MILHACERTA_PYTHON:-python3.14}"
SKIP_BROWSER=0
VERSION="26.0.0"

while (($#)); do
    case "$1" in
        --python) PYTHON="$2"; shift 2 ;;
        --skip-browser) SKIP_BROWSER=1; shift ;;
        -h|--help)
            echo "Uso: ./build.sh [--python /caminho/python3.14] [--skip-browser]"
            exit 0
            ;;
        *) echo "Opcao desconhecida: $1" >&2; exit 2 ;;
    esac
done

if ! command -v "$PYTHON" >/dev/null 2>&1; then
    echo "Python 3.14 nao encontrado. Use --python ou defina MILHACERTA_PYTHON." >&2
    exit 1
fi

"$PYTHON" -c 'import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 14) else "O build requer Python 3.14.")'

if ! "$PYTHON" -c 'import flask, PyInstaller, playwright' 2>/dev/null; then
    if "$PYTHON" -m pip --version >/dev/null 2>&1; then
        "$PYTHON" -m pip install --disable-pip-version-check -r "$PROJECT_ROOT/requirements-build.txt"
    elif command -v uv >/dev/null 2>&1; then
        uv pip install --python "$PYTHON" -r "$PROJECT_ROOT/requirements-build.txt"
    else
        "$PYTHON" -m ensurepip
        "$PYTHON" -m pip install --disable-pip-version-check -r "$PROJECT_ROOT/requirements-build.txt"
    fi
fi

if ((SKIP_BROWSER == 0)); then
    PLAYWRIGHT_BROWSERS_PATH=0 "$PYTHON" -m playwright install chromium
fi

BUILD_ROOT="${TMPDIR:-/tmp}/milhacerta-pyinstaller"
rm -rf -- "$BUILD_ROOT"
mkdir -p "$BUILD_ROOT/work" "$BUILD_ROOT/dist"
if [[ -d "$PROJECT_ROOT/dist" ]]; then
    chmod u+w "$PROJECT_ROOT/dist"
fi
mkdir -p "$PROJECT_ROOT/dist" "$PROJECT_ROOT/release"

cd "$PROJECT_ROOT"
PLAYWRIGHT_BROWSERS_PATH=0 "$PYTHON" -m PyInstaller \
    --noconfirm \
    --clean \
    --onedir \
    --name MilhaCerta \
    --workpath "$BUILD_ROOT/work" \
    --distpath "$BUILD_ROOT/dist" \
    --add-data "templates:templates" \
    --add-data "static:static" \
    --add-data "data:data" \
    --collect-all flask \
    --collect-all playwright \
    desktop.py

rm -rf -- "$PROJECT_ROOT/dist/MilhaCerta"
cp -a "$BUILD_ROOT/dist/MilhaCerta" "$PROJECT_ROOT/dist/MilhaCerta"
cp README.md CONHECIMENTO.md FONTES_ESTUDO.md "$PROJECT_ROOT/dist/MilhaCerta/"
if [[ -f "$PROJECT_ROOT/apiserp" ]]; then
    cp "$PROJECT_ROOT/apiserp" "$PROJECT_ROOT/dist/MilhaCerta/apiserp"
fi
TAR_PATH="$PROJECT_ROOT/release/MilhaCerta-$VERSION-linux-$(uname -m).tar.gz"
tar -C "$PROJECT_ROOT/dist" -czf "$TAR_PATH" MilhaCerta

if command -v dpkg-deb >/dev/null 2>&1; then
    DEB_ARCH="$(dpkg --print-architecture)"
    DEB_ROOT="$BUILD_ROOT/deb"
    DEB_PATH="$PROJECT_ROOT/release/milhacerta_${VERSION}_${DEB_ARCH}.deb"
    mkdir -p \
        "$DEB_ROOT/DEBIAN" \
        "$DEB_ROOT/opt/milhacerta" \
        "$DEB_ROOT/usr/bin" \
        "$DEB_ROOT/usr/share/applications"
    cp -a "$PROJECT_ROOT/dist/MilhaCerta/." "$DEB_ROOT/opt/milhacerta/"
    ln -s ../../opt/milhacerta/MilhaCerta "$DEB_ROOT/usr/bin/milhacerta"
    cat > "$DEB_ROOT/DEBIAN/control" <<EOF
Package: milhacerta
Version: $VERSION
Section: utils
Priority: optional
Architecture: $DEB_ARCH
Maintainer: MilhaCerta
Depends: libc6, libglib2.0-0t64, libnss3, libnspr4, libatk1.0-0t64, libcups2t64, libdbus-1-3, libdrm2, libxcb1, libxkbcommon0, libatspi2.0-0t64, libx11-6, libxcomposite1, libxdamage1, libxext6, libxfixes3, libxrandr2, libgbm1, libpango-1.0-0, libcairo2, libasound2t64, xdg-utils
Description: Comparador e gerenciador de milhas
 Aplicativo local para analisar resgates, programas de fidelidade,
 hospedagens, cartoes e pesquisas de disponibilidade.
EOF
    cat > "$DEB_ROOT/usr/share/applications/milhacerta.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=MilhaCerta
Comment=Comparador e gerenciador de milhas
Exec=milhacerta
Terminal=false
Categories=Office;Finance;
EOF
    chmod 755 "$DEB_ROOT/opt/milhacerta/MilhaCerta" "$DEB_ROOT/usr/share/applications/milhacerta.desktop"
    dpkg-deb --build --root-owner-group -Zgzip -z6 "$DEB_ROOT" "$DEB_PATH"
fi
rm -rf -- "$BUILD_ROOT"

echo "Pacote portatil criado em: $TAR_PATH"
if [[ -n "${DEB_PATH:-}" ]]; then
    echo "Instalador Debian criado em: $DEB_PATH"
fi
