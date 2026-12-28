#!/usr/bin/env bash
# Photographie une bête proposée dans une copie du jeu (photos.gd), puis remet la copie comme avant.
#   photos.sh <copie du jeu> <dossier des glb et png, ou « actuel »> <préfixe des images> <animal|cave> <kind> [options de photos.gd...]
# La copie est modifiée pendant la photo : jamais deux photos.sh en même temps sur la même.
set -euo pipefail
GAME=$(cd "$1" && pwd); FROM=$2; OUT=$3; TYPE=$4; KIND=$5; shift 5
HERE=$(cd "$(dirname "$0")" && pwd)
FAMILY=betes; [ "$TYPE" = cave ] && FAMILY=monstres
mkdir -p "$(dirname "$OUT")"; OUT=$(cd "$(dirname "$OUT")" && pwd)/$(basename "$OUT")
LOG=$(mktemp)
LIGHTS=()
if [ "$FROM" != actuel ]; then
  FROM=$(cd "$FROM" && pwd)
  if [ -f "$FROM/lumieres.json" ]; then LIGHTS=(--lumieres="$FROM/lumieres.json"); fi
  if [ -f "$FROM/cadre.json" ]; then LIGHTS+=(--tete="$(tr -d '[] ' <"$FROM/cadre.json")"); fi
fi
cd "$GAME"
BREEDS=src/creatures/breeds.gd                              # le temps de la photo, cette bête a pour seule race le modèle essayé
restore() {                                                 # le modèle essayé n'est pas suivi par git : on l'enlève par son nom
  rm -f assets/style/"$FAMILY".{glb,png} assets/decor/corps/"$FAMILY"_*.res assets/decor/images/"$FAMILY".res tools/_photos.gd
  git checkout -q -- assets/style assets/decor "$BREEDS"
}
trap 'restore; rm -f "$LOG"' EXIT
restore
if [ "$FROM" != actuel ]; then
  cp "$FROM/$FAMILY.glb" "$FROM/$FAMILY.png" assets/style/
  godot --headless --audio-driver Dummy --path . -s tools/blender/graver.gd -- --seulement="$FAMILY" >"$LOG" 2>&1 || { tail -30 "$LOG"; exit 1; }
  grep -E "SCRIPT ERROR|^ERROR" "$LOG" | head -5 || true
  sed -i "/^\t\"$KIND\": \[/d; s/^const BREEDS := {\$/&\n\t\"$KIND\": [{\"model\": \"$FAMILY\"}],/" "$BREEDS"
fi
cp "$HERE/photos.gd" tools/_photos.gd
timeout 300 xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . \
  -s tools/_photos.gd -- --type="$TYPE" --kind="$KIND" --out="$OUT" ${LIGHTS[@]+"${LIGHTS[@]}"} "$@" >"$LOG" 2>&1 || { tail -30 "$LOG"; exit 1; }
grep -E "SCRIPT ERROR|^ERROR|Parse Error" -A 3 "$LOG" | head -20 || true
