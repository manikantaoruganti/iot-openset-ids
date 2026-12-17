# IoT Sentinel AI - Infrastructure & Deployment Guide

This directory contains the complete containerized infrastructure setup for **IoT Sentinel AI: Deep Learning-Based IoT Intrusion Detection with Unseen-Attack Rejection**.

---

## 🛠 Directory Structure

```
infrastructure/
├── compose.yaml              # Docker Compose service specifications
├── .env.example              # Environment variables template
├── .dockerignore             # Docker build ignores
├── .gitignore                # Infrastructure git ignores
├── docker/
│   ├── Dockerfile.backend    # PyTorch + FastAPI AI inference container
│   └── Dockerfile.frontend   # Node.js + React Vite dashboard container
├── nginx/
│   └── nginx.conf            # Nginx reverse proxy configuration
└── scripts/
    ├── up.sh                 # Environment setup and build runner
    ├── down.sh               # Teardown script
    ├── logs.sh               # Log stream viewer
    ├── health-check.sh       # Container & API health validator
    ├── verify-structure.py   # Python integrity check script
    └── clean-generated.sh    # Complete system & volume purge
```

---

## 🚀 Quick Start Instructions

Make the scripts executable and launch the stack:

```bash
cd infrastructure/scripts
chmod +x *.sh verify-structure.py
./up.sh
```

### Access Points:
- **Frontend Command Center**: [http://localhost:3000](http://localhost:3000)
- **Backend AI REST API**: [http://localhost:8000](http://localhost:8000)
- **Interactive OpenAPI Specs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Unified Proxy Endpoint**: [http://localhost](http://localhost)

---

## 🔬 Unseen Attack Rejection Architecture
The system uses Open-Set Recognition (OSR) to identify known IoT threat classes (Mirai, DDoS, Spoofing, Brute Force) while asserting an **Unseen-Attack Rejection Class** for novel zero-day malware traffic vectors whose latent feature embedding exceeds the mahalanobis distance / soft-max entropy threshold (`REJECT_THRESHOLD`).

---

## 🩺 Diagnostics & Health Verification

Run the automated Python repository integrity check:
```bash
python3 infrastructure/scripts/verify-structure.py
```

Run the container health audit:
```bash
./infrastructure/scripts/health-check.sh
```
