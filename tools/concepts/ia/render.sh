#!/usr/bin/env bash
# Met un modèle proposé dans une copie du jeu, le photographie (portraits.gd), puis remet la
# copie comme avant.
#   render.sh <copie du jeu> <dossier des glb et png> <préfixe des images> <type> <kind> \
#             [familles, ex. monstres,armes] [options de portraits.gd...]
# La copie est modifiée pendant la photo : jamais deux render.sh en même temps sur la même.
set -euo pipefail
GAME=$(cd "$1" && pwd); PIECES=$(cd "$2" && pwd); OUT=$3; TYPE=$4; KIND=$5; FAMILIES=${6:-monstres}
shift 5; [ $# -gt 0 ] && shift
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$(dirname "$OUT")"; OUT=$(cd "$(dirname "$OUT")" && pwd)/$(basename "$OUT")
LOG=$(mktemp)
cd "$GAME"
restore() { git checkout -q -- assets/style assets/decor; rm -f tools/_portraits.gd; }
trap restore EXIT
restore
for f in ${FAMILIES//,/ }; do
  if [ -f "$PIECES/$f.glb" ]; then cp "$PIECES/$f.glb" "$PIECES/$f.png" assets/style/; fi
done
godot --headless --audio-driver Dummy --path . -s tools/blender/graver.gd -- --seulement="$FAMILIES" >"$LOG" 2>&1 \
  || { tail -30 "$LOG"; exit 1; }
grep -E "SCRIPT ERROR|^ERROR" "$LOG" | head -5 || true
cp "${SCRIPT:-$HERE/portraits.gd}" tools/_portraits.gd  # SCRIPT= pour une autre mise en scène
timeout 600 xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --fixed-fps 30 --path . \
  -s tools/_portraits.gd -- --type="$TYPE" --kind="$KIND" --out="$OUT" "$@" >"$LOG" 2>&1 || { tail -30 "$LOG"; exit 1; }
grep -E "^image|^lueur|^lumières|SCRIPT ERROR|^ERROR" "$LOG" | head -40 || true
ls -d "$OUT"* 2>/dev/null || true
