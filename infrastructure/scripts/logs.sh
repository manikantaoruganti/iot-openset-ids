#!/usr/bin/env bash

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INFRA_DIR="$(dirname "$SCRIPT_DIR")"

cd "$INFRA_DIR"

SERVICE=${1:-""}

if [ -n "$SERVICE" ]; then
  echo "--- Displaying logs for service: $SERVICE ---"
  docker compose logs -f "$SERVICE"
else
  echo "--- Displaying logs for all IoT Sentinel AI services ---"
  docker compose logs -f
fi
