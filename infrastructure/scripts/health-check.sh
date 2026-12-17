#!/usr/bin/env bash

echo "=================================================="
echo "   IoT Sentinel AI - Health & Sanity Audit"
echo "=================================================="

# Check Backend API Health
echo -n "[+] Testing Backend API (/health)... "
HEALTH_RESP=$(curl -s http://localhost:8000/health || echo "FAILED")

if [[ "$HEALTH_RESP" == *"healthy"* ]]; then
  echo -e "\033[32m[OK]\033[0m"
else
  echo -e "\033[31m[FAILED]\033[0m ($HEALTH_RESP)"
fi

# Check Nginx Proxy
echo -n "[+] Testing Nginx Reverse Proxy (http://localhost/health)... "
PROXY_RESP=$(curl -s http://localhost/health || echo "FAILED")

if [[ "$PROXY_RESP" == *"healthy"* ]]; then
  echo -e "\033[32m[OK]\033[0m"
else
  echo -e "\033[31m[FAILED]\033[0m ($PROXY_RESP)"
fi

# Check Docker Containers
echo ""
echo "[+] Container Status Summary:"
docker ps --filter "name=iot-sentinel" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

echo "=================================================="
