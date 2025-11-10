#!/usr/bin/env bash
set -euo pipefail
echo "Installing MCP dependencies (in user site) and starting mcp_local.py in background..."
python3 -m pip install --user flask requests || true
# ensure nmap installed for richer checks (optional)
if ! command -v nmap >/dev/null 2>&1; then
  echo "nmap not found; you can install it with: sudo apt update && sudo apt install -y nmap"
fi
# start the MCP in background using nohup
nohup python3 "$(pwd)/mcp_local.py" > mcp_local.log 2>&1 &
echo "MCP started (nohup). Logs -> $(pwd)/mcp_local.log"
