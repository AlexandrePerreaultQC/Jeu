#!/usr/bin/env bash
# Photographie un PNJ proposé sur les os du jeu :
#   photo.sh <copie du jeu> <journal> <options de photos.gd...>
# La copie du jeu garde seulement un script de plus (tools/_photos_pnj.gd) : ses modèles ne sont
# pas touchés, et plusieurs photos peuvent se faire en même temps.
set -euo pipefail
GAME=$(cd "$1" && pwd); LOG=$(realpath -m "$2"); shift 2
HERE=$(cd "$(dirname "$0")" && pwd)
cmp -s "$HERE/photos.gd" "$GAME/tools/_photos_pnj.gd" || cp "$HERE/photos.gd" "$GAME/tools/_photos_pnj.gd"
cd "$GAME"
timeout 300 xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --fixed-fps 30 --path . \
  -s tools/_photos_pnj.gd -- "$@" >"$LOG" 2>&1 || { tail -30 "$LOG"; exit 1; }
grep -E "SCRIPT ERROR|^ERROR|Parse Error" -A 3 "$LOG" | head -20 || true
