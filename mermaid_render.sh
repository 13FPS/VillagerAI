#!/usr/bin/env bash
# Render mermaid file to svg using mmdc. If running as root use xvfb-run to avoid puppeteer sandbox issues.
if [ -z "${1:-}" ]; then
  echo "Usage: $0 /path/to/file.mermaid"
  exit 1
fi
MERMAID="$1"
OUT="${MERMAID%.*}.svg"
if command -v mmdc >/dev/null 2>&1; then
  if [ "$(id -u)" -eq 0 ]; then
    echo "Running as root — using xvfb-run"
    xvfb-run mmdc -i "$MERMAID" -o "$OUT"
  else
    mmdc -i "$MERMAID" -o "$OUT"
  fi
  echo "Saved $OUT"
else
  echo "mmdc not found. Install with: npm i -g @mermaid-js/mermaid-cli"
fi
