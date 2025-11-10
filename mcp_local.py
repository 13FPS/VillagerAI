#!/usr/bin/env python3
"""
Minimal local MCP for Villager.
- Listens on 127.0.0.1:5173
- Accepts POST JSON: { "prompt": "...", "mcp_servers": {...}, ... }
- Safely extracts a target (IP/host + optional port) from prompt, but only allows localhost/127.0.0.1.
- Runs lightweight local checks (HTTP GET, nmap -sV if available) with timeouts.
- Streams NDJSON chunks, then emits a final JSON with "final_content" containing summary + mermaid graph.
"""
import re
import json
import time
import socket
import subprocess
from flask import Flask, request, Response

app = Flask(__name__)

ALLOWED_HOSTS = {"127.0.0.1", "localhost"}

def run_cmd(cmd, timeout=20):
    try:
        proc = subprocess.run(cmd, shell=False, capture_output=True, text=True, timeout=timeout)
        return {"returncode": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip()}
    except subprocess.TimeoutExpired:
        return {"returncode": None, "stdout": "", "stderr": f"timeout after {timeout}s"}
    except Exception as e:
        return {"returncode": None, "stdout": "", "stderr": f"exception: {e}"}

def extract_target(prompt_text):
    url_re = re.compile(r"https?://([^/\\s:]+)(?::(\\d+))?")
    ipport_re = re.compile(r"\\b(\\d{1,3}(?:\\.\\d{1,3}){3})(?::(\\d{1,5}))?\\b")
    m = url_re.search(prompt_text)
    if m:
        host = m.group(1)
        port = m.group(2) or None
        return host, int(port) if port else None
    m2 = ipport_re.search(prompt_text)
    if m2:
        host = m2.group(1)
        port = m2.group(2) or None
        return host, int(port) if port else None
    return None, None

def is_allowed_host(host):
    try:
        if host in ALLOWED_HOSTS:
            return True
        ip = socket.gethostbyname(host)
        return ip in ALLOWED_HOSTS
    except Exception:
        return False

@app.route("/", methods=["GET"])
def root():
    return "Local MCP running\n", 200

@app.route("/", methods=["POST"])
def handle():
    data = request.get_json(silent=True) or {}
    prompt = data.get("prompt", "") or data.get("task", "") or json.dumps(data)
    host, port = extract_target(prompt)
    if not host:
        host = data.get("target") or data.get("host")
    def gen():
        yield json.dumps({"type":"chunk","content":"[mcp] Received request. Parsing prompt...\\n"}) + "\\n"
        time.sleep(0.12)
        if not host:
            yield json.dumps({"type":"final","final_content":"ERROR: No target found in prompt."}) + "\\n"
            return
        yield json.dumps({"type":"chunk","content":f"[mcp] target detected: {host}{(':'+str(port)) if port else ''}\\n"}) + "\\n"
        time.sleep(0.12)

        if not is_allowed_host(host):
            yield json.dumps({"type":"final","final_content":f"ERROR: target {host} not allowed. Only localhost/127.0.0.1 permitted."}) + "\\n"
            return

        if not port:
            if "juice-shop" in prompt.lower() or "juice shop" in prompt.lower():
                port = 3000
            else:
                port = 80

        yield json.dumps({"type":"chunk","content":f"[mcp] Performing HTTP GET http://{host}:{port}/ ...\\n"}) + "\\n"
        try:
            import requests
            try:
                r = requests.get(f"http://{host}:{port}/", timeout=6)
                http_summary = f"HTTP {r.status_code} - {r.headers.get('server','')}"
                http_body_preview = (r.text or "")[:800]
            except Exception as e:
                http_summary = f"HTTP request failed: {e}"
                http_body_preview = ""
        except Exception:
            http_summary = "requests library not available"
            http_body_preview = ""
        yield json.dumps({"type":"chunk","content":http_summary + "\\n"}) + "\\n"
        time.sleep(0.2)

        yield json.dumps({"type":"chunk","content":f"[mcp] Running nmap -sV -p {port} {host} (timeout 18s) ...\\n"}) + "\\n"
        nmap_result = {"installed": False}
        try:
            import shutil
            if shutil.which("nmap"):
                nmap_result["installed"] = True
                cmd = ["nmap","-sV","-p",str(port),host]
                r = run_cmd(cmd, timeout=18)
                nmap_result.update(r)
                out = r.get("stdout") or r.get("stderr") or "nmap produced no output"
                yield json.dumps({"type":"chunk","content":out[:1500] + "\\n"}) + "\\n"
            else:
                yield json.dumps({"type":"chunk","content":"[mcp] nmap not installed; skipping nmap\\n"}) + "\\n"
        except Exception as e:
            yield json.dumps({"type":"chunk","content":f"[mcp] nmap check failed: {e}\\n"}) + "\\n"

        time.sleep(0.2)

        final_lines = []
        final_lines.append(f"Target: {host}:{port}")
        final_lines.append(f"HTTP: {http_summary}")
        if nmap_result.get("installed"):
            rc = nmap_result.get("returncode")
            if rc == 0:
                final_lines.append("nmap: success")
            else:
                final_lines.append(f"nmap: failed/rc={rc} - {nmap_result.get('stderr') or ''}")
        else:
            final_lines.append("nmap: not installed")

        mermaid = (
            "graph TD\\n"
            " Start[Start] --> CheckHTTP[Check HTTP /]\\n"
            f" CheckHTTP --> HTTPRes[\"{http_summary.replace('\"','')}\"]\\n"
            " HTTPRes --> Nmap[Run nmap]\\n"
            " Nmap --> End[End]\\n"
        )

        human_final = "".join(line + "\\n" for line in final_lines)
        combined = human_final + "\\nMERMAID_START\\n" + mermaid + "\\nMERMAID_END\\n"

        yield json.dumps({"type":"final","final_content": combined}) + "\\n"
    return Response(gen(), content_type="application/x-ndjson")

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5173)
