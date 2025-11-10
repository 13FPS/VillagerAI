#!/usr/bin/env bash
set -euo pipefail

VENV_PATH="${VENV_PATH:-/root/venvs/villager}"
PACKAGE_NAME="${PACKAGE_NAME:-villager}"
OUT_BASE="${OUT_BASE:-$HOME/villager-release}"

PIP_BIN="$VENV_PATH/bin/pip"
PY_BIN="$VENV_PATH/bin/python"
if [ ! -x "$PIP_BIN" ] || [ ! -x "$PY_BIN" ]; then
  echo "ERROR: venv not found at $VENV_PATH or pip/python missing. Edit VENV_PATH and re-run."
  exit 2
fi

TIMESTAMP="$(date +%Y%m%d%H%M%S)"
OUT_DIR="${OUT_BASE}-${TIMESTAMP}"
mkdir -p "$OUT_DIR"
echo "Creating release folder: $OUT_DIR"

PKG_PATH="$($PY_BIN -c "import importlib, os, sys
try:
    m = importlib.import_module('$PACKAGE_NAME')
    p = getattr(m, '__file__', None)
    if p is None:
        import pkgutil
        loader = pkgutil.find_loader('$PACKAGE_NAME')
        if loader is None:
            raise SystemExit('NOT_FOUND')
        p = loader.get_filename()
    print(os.path.dirname(os.path.abspath(p)))
except Exception as e:
    import site, os
    for sp in site.getsitepackages():
        candidate = os.path.join(sp, '$PACKAGE_NAME')
        if os.path.exists(candidate):
            print(os.path.abspath(candidate)); break
    else:
        raise SystemExit('NOT_FOUND')
" 2>/dev/null || true)"

if [ -z "$PKG_PATH" ] || [[ "$PKG_PATH" == NOT_FOUND* ]] ; then
  echo "ERROR: Could not locate package '$PACKAGE_NAME' inside venv. Check PACKAGE_NAME or venv."
  exit 3
fi
echo "Package located at: $PKG_PATH"

RELEASE_PKG_DIR="$OUT_DIR/$PACKAGE_NAME"
mkdir -p "$RELEASE_PKG_DIR"
cp -a "$PKG_PATH"/. "$RELEASE_PKG_DIR"/

REQ_FILE="$OUT_DIR/requirements.txt"
"$PIP_BIN" freeze > "$REQ_FILE"

mkdir -p "$OUT_DIR/vendor"
grep -vE '^-e ' "$REQ_FILE" > "$OUT_DIR/req_for_download.txt" || true
"$PIP_BIN" download -r "$OUT_DIR/req_for_download.txt" -d "$OUT_DIR/vendor" || true

cat > "$OUT_DIR/README.md" <<'MD'
See the user-provided README in the bundle.
MD

cat > "$OUT_DIR/install.sh" <<'SH'
#!/usr/bin/env bash
set -euo pipefail
if [ -z "${1:-}" ]; then
  echo "Usage: ./install.sh <target-venv-dir>"
  exit 1
fi
TARGET_VENV="$1"
python3 -m venv "$TARGET_VENV"
source "$TARGET_VENV/bin/activate"
pip install --upgrade pip
if [ -d "vendor" ] && [ "$(ls -A vendor)" ]; then
  pip install --no-index --find-links=vendor -r requirements.txt
else
  pip install -r requirements.txt
fi
echo "Installation complete. Activate with: source $TARGET_VENV/bin/activate"
SH
chmod +x "$OUT_DIR/install.sh"

ZIP_NAME="villager-release-${TIMESTAMP}.zip"
(cd "$(dirname "$OUT_DIR")" && zip -r "$ZIP_NAME" "$(basename "$OUT_DIR")" >/dev/null)
echo "Created $ZIP_NAME"
