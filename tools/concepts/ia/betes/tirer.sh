#!/usr/bin/env bash
# Photographie des propositions finies : tirer.sh <copie du jeu> <dossier des modèles> <dossier des photos> <vues> <numéros...>
set -uo pipefail
GAME=$1; FROM=$2; OUT=$3; VIEWS=$4; shift 4
HERE=$(cd "$(dirname "$0")" && pwd); PY=${PYTHON:-python3}
mkdir -p "$OUT"
for n in "$@"; do
  read -r kind type < <("$PY" -c "import sys; sys.path.insert(0, '$HERE'); from choix import BETES; b = BETES[int('$n'.split('.')[0])]; print(b[1], b[2])")
  views=$VIEWS                                             # « nuit » : seulement ce qui luit
  [ -f "$FROM/$n/lumieres.json" ] || { views=${views/,nuit/}; rm -f "$OUT/${n}_nuit.png"; }
  "$HERE/photos.sh" "$GAME" "$FROM/$n" "$OUT/$n" "$type" "$kind" --vues="$views"
done
