#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INFRA_DIR="$(dirname "$SCRIPT_DIR")"

cd "$INFRA_DIR"

echo "=================================================="
echo "   IoT Sentinel AI - Launching Infrastructure"
echo "=================================================="

if [ ! -f .env ]; then
  echo "[+] Creating .env from .env.example..."
  cp .env.example .env
fi

echo "[+] Validating Docker environment..."
docker compose version > /dev/null 2>&1 || { echo "[-] Docker Compose v2 is required but not installed."; exit 1; }

echo "[+] Building and starting containers..."
docker compose up -d --build

echo ""
echo "[✓] Infrastructure services started successfully!"
echo "    - Frontend Dashboard: http://localhost:3000"
echo "    - Backend AI API:     http://localhost:8000"
echo "    - API Documentation:  http://localhost:8000/docs"
echo "    - Nginx Reverse Proxy:http://localhost:80"
echo "=================================================="
