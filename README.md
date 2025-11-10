# Villager MCP Bundle (local helper + release tooling)

This bundle contains several helper files to run a **local MCP (minimal)** for the Villager project, plus scripts to bundle Villager for offline distribution and to render mermaid graphs.

## Included files
- `mcp_local.py` — Minimal local MCP server (Flask) listening on `127.0.0.1:5173`. Streams NDJSON chunks and a `final` entry that includes a MERMAID block.
- `install.sh` — simple helper to install Python deps (user site) and start `mcp_local.py` with `nohup`.
- `villager_release_script.sh` — script to package an installed Villager venv into a release folder with requirements and wheels.
- `sample_config.py` — example `config.py` to place where Villager can import it (or adjust your installed `config.py`) so Villager knows MCP base URL and model.
- `mcp_test_curl.sh` — quick curl test to send a prompt to the local MCP and view streamed NDJSON.
- `mermaid_render.sh` — helper to render `.mermaid` files to `.svg` using `mmdc` (handles root via xvfb-run).
- `LICENSE` — MIT license (placeholder, replace author/year as needed).

## Quick start (minimal)
1. Copy this folder to your Villager host (or run these steps in the folder).
2. Ensure Python deps are installed: `python3 -m pip install --user flask requests`.
3. (Optional) install `nmap` for extended checks: `sudo apt update && sudo apt install -y nmap`.
4. Start the MCP: `nohup python3 mcp_local.py > mcp_local.log 2>&1 &`.
5. Test the MCP:
   ```bash
   ./mcp_test_curl.sh
   ```
   You should see NDJSON `chunk` entries and a `final` entry with `MERMAID_START` / `MERMAID_END`.
6. Restart Villager (so it points to `http://127.0.0.1:5173` in your `config.py`) and submit tasks as you already did:
   ```bash
   curl -X POST "http://127.0.0.1:37695/task" -H "Content-Type: application/json" -d '{"abstract":"Scan local juice-shop","description":"Crawl http://127.0.0.1:3000","verification":"Manual"}'
   ```

## Where to place `config.py`
Villager imports `config` via plain `import config`. Typical options:
- Place `config.py` in the same directory where you launch Villager (so it is on `sys.path`).
- Or replace/edit `/root/venvs/villager/lib/python3.13/site-packages/config.py` (you already used this path earlier).
- Use `sample_config.py` as a starting point — edit values and copy to one of the above locations:
  ```bash
  cp sample_config.py /root/venvs/villager/lib/python3.13/site-packages/config.py
  ```

## Rendering mermaid graphs
- After a task completes, Villager may return mermaid text embedded in the MCP final content.
- Save it as `/tmp/TASK_ID.mermaid` and run `./mermaid_render.sh /tmp/TASK_ID.mermaid` to produce `/tmp/TASK_ID.svg`.
- If running as root, `mmdc` (Mermaid CLI) requires either non-root execution or `xvfb-run`.

## Notes & safety
- The MCP script is intentionally conservative: it **only** allows targets that resolve to `127.0.0.1` or `localhost`. This is for safety on lab systems — don't widen this whitelist unless you understand network/security implications.
- The MCP performs simple HTTP GET requests and optional `nmap -sV` scans. These are active operations. Only run against infrastructure you own or are authorized to test (e.g., your local Juice Shop VM/container).
- This bundle is provided as-is. Adjust timeouts and command time limits before running heavy scans.

## Troubleshooting
- If Villager reports NDJSON decode warnings, inspect `/root/mcp_local.log` and the Villager logs. Ensure `content-type` is `application/x-ndjson` (the script sets this).
- If mermaid SVG is empty, run `mmdc` as a non-root user or use `xvfb-run` to avoid Puppeteer sandbox errors.

