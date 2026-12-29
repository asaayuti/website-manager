#!/usr/bin/env bash
# Buka Markas sebagai jendela aplikasi Chrome; pastikan service lokal hidup dulu.
set -u
systemctl --user start markas.service >/dev/null 2>&1 || true

for _ in 1 2 3 4 5 6 7 8 9 10; do
  if curl -fsS -m 0.3 http://127.0.0.1:4790/api/health >/dev/null 2>&1; then
    break
  fi
  sleep 0.2
done

exec /usr/bin/google-chrome \
  --app=http://127.0.0.1:4790/ \
  --class=Markas \
  --name=Markas
