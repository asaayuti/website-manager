#!/usr/bin/env bash
# Jalankan Website Manager di 0.0.0.0:4790 (PC + Wi-Fi rumah) memakai data + static dari folder proyek.
set -euo pipefail
cd "$(dirname "$0")/.."
exec /usr/bin/env python3 server.py \
  --host 0.0.0.0 \
  --port 4790 \
  --data-dir "$PWD/data" \
  --static-dir "$PWD/static"
