#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INFRA_DIR="$(dirname "$SCRIPT_DIR")"

cd "$INFRA_DIR"

echo "=================================================="
echo "   IoT Sentinel AI - Stopping Infrastructure"
echo "=================================================="

docker compose down --remove-orphans

echo "[✓] Infrastructure stopped successfully."
