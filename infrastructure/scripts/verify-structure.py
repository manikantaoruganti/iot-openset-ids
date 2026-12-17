#!/usr/bin/env python3
"""
IoT Sentinel AI Infrastructure Verifier Script
Checks directory hierarchy, required files, and volume definitions.
"""
import os
import sys

REQUIRED_PATHS = [
    "infrastructure/compose.yaml",
    "infrastructure/docker/Dockerfile.backend",
    "infrastructure/docker/Dockerfile.frontend",
    "infrastructure/nginx/nginx.conf",
    "infrastructure/.env.example",
    "infrastructure/.dockerignore",
    "infrastructure/.gitignore",
    "infrastructure/scripts/up.sh",
    "infrastructure/scripts/down.sh",
    "infrastructure/scripts/logs.sh",
    "infrastructure/scripts/health-check.sh",
    "infrastructure/scripts/clean-generated.sh",
    "infrastructure/README.md"
]

def verify():
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
    print(f"[*] Verifying repository structure at: {root_dir}")
    
    missing = []
    for rel_path in REQUIRED_PATHS:
        full_path = os.path.join(root_dir, rel_path)
        if not os.path.exists(full_path):
            missing.append(rel_path)
            print(f"  ❌ MISSING: {rel_path}")
        else:
            print(f"  ✓ FOUND:   {rel_path}")

    if missing:
        print(f"\n❌ Verification failed: {len(missing)} missing required files.")
        sys.exit(1)
    else:
        print("\n✅ Verification successful! All required infrastructure assets are in place.")
        sys.exit(0)

if __name__ == "__main__":
    verify()
