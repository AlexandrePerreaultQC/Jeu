#!/bin/bash
# essai.sh <script> <numéro> brouillon|plein [choix…] : modèles (en parallèle) puis planche dans /tmp/w/<numéro> ; rien n'est photographié si un
# modèle a échoué. SANS_PLANCHE=1 : les modèles seulement.
S=${1%.py}; N=$2; Q=$3; shift 3; K=${@:-1 2 3}
[ "$Q" = plein ] && Q=
ICI=$(dirname "$(readlink -f "$0")")
PY=${PYTHON:-/tmp/bv/bin/python}
mkdir -p /tmp/w/$N; cd "$ICI"
for k in $K; do rm -f /tmp/w/$N/$N-$k.json; $PY "$ICI/$S.py" /tmp/w/$N $k $Q > /tmp/w/$N/$k.log 2>&1 & done; wait
for k in $K; do grep -E "Error|error|File|TRIANGLES|===" /tmp/w/$N/$k.log | tail -6; done
for k in $K; do [ -f /tmp/w/$N/$N-$k.json ] || { echo "modèle $k manquant"; exit 1; }; done
[ -n "$SANS_PLANCHE" ] && exit 0
$PY planche_divers.py "$S" /tmp/w/$N /tmp/w/$N $(echo $K | tr ' ' ',') $Q 2>&1 | grep -v godot-cpu
