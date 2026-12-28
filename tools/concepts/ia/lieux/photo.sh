#!/usr/bin/env bash
# Photographie un lieu proposé dans une copie du jeu, sans y laisser de trace.
#   photo.sh <copie du jeu> <plan.json> <préfixe des images> [--vues=haut,rue] [--format=1500x1000]
# Jamais deux à la fois sur la même copie.
set -euo pipefail
GAME=$(cd "$1" && pwd); PLAN=$(realpath "$2"); OUT=$(realpath -m "$3"); shift 3
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$(dirname "$OUT")"
LOG=$(mktemp)
cd "$GAME"
trap 'rm -f tools/_lieux.gd tools/_lieux.gd.uid' EXIT
cp "$HERE/lieux.gd" tools/_lieux.gd
timeout 600 xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --fixed-fps 30 --path . \
  -s tools/_lieux.gd -- --plan="$PLAN" --out="$OUT" "$@" >"$LOG" 2>&1 || { tail -30 "$LOG"; exit 1; }
grep -E "^image|SCRIPT ERROR|^ERROR|at: " "$LOG" | sort | uniq -c | sort -rn | head -20 || true
