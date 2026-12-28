#!/usr/bin/env bash
# Construit des propositions, par trois à la fois : [MODE=leger] finir.sh <copie du jeu> <sortie> <numéros...>
# En pleine qualité ; MODE=leger : la version rangée dans le jeu, deux fois moins de triangles (atelier.py).
set -uo pipefail
GAME=$1; OUT=$2; MODE=${MODE:-}; shift 2
HERE=$(cd "$(dirname "$0")" && pwd); PY=${PYTHON:-python3}
mkdir -p "$OUT"
one() {
  script=$("$PY" -c "import sys; sys.path.insert(0, '$HERE'); from choix import BETES; print(BETES[int('$1'.split('.')[0])][3])")
  "$PY" "$HERE/$script" "$GAME" "$OUT/$1" "$1" $MODE >"$OUT/$1.log" 2>&1 && grep -h "TRIANGLES" "$OUT/$1.log" | sed "s/{.*}//; s/^/$1 /" || { echo "$1 RATÉ"; tail -5 "$OUT/$1.log"; }
}
export -f one; export GAME OUT HERE PY MODE
printf '%s\n' "$@" | xargs -P 3 -I{} bash -c 'one {}'
