#!/usr/bin/env bash
# Quick test to POST a prompt to local MCP and pretty-print NDJSON
curl -s -X POST http://127.0.0.1:5173/ -H "Content-Type: application/json" \
  -d '{"prompt":"Please scan http://127.0.0.1:3000 for juice-shop"}' | sed -n '1,200p'
