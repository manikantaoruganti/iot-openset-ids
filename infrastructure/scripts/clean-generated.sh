#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INFRA_DIR="$(dirname "$SCRIPT_DIR")"

cd "$INFRA_DIR"

echo "=================================================="
echo "   IoT Sentinel AI - Clean Environment & Volumes"
echo "=================================================="
read -p "Warning: This will remove docker containers and named volumes! Proceed? (y/N) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
  echo "[+] Tearing down containers and volumes..."
  docker compose down -v --remove-orphans
  echo "[✓] Environment completely cleaned."
else
  echo "[!] Cleanup canceled."
fi
