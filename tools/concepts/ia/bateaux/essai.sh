#!/bin/bash
# essai.sh <script> <numéro> brouillon|plein [choix…] : les modèles (en parallèle), puis la planche ; rien n'est photographié si un modèle a échoué.
# IMAGES, COUR, PRE, SCULPTURES : où sont les images de matières, la cour, le pré et la réserve de sculptures ; JEU : une copie importée du jeu (les photos en mer s'y prennent).
S=${1%.py}; N=$2; Q=$3; shift 3; K=${@:-1 2 3}
[ "$Q" = plein ] && Q=
ICI=$(dirname "$(readlink -f "$0")"); PY=${PY:-/tmp/bv/bin/python}
mkdir -p /tmp/w/$N; cd "$ICI"
for k in $K; do rm -f /tmp/w/$N/$N-$k.json; $PY "$S.py" /tmp/w/$N $k $Q > /tmp/w/$N/$k.log 2>&1 & done; wait
for k in $K; do grep -E "Error|error|File|===" /tmp/w/$N/$k.log | tail -5; done
for k in $K; do [ -f /tmp/w/$N/$N-$k.json ] || { echo "modèle $k manquant"; exit 1; }; done
$PY planche.py "$S" /tmp/w/$N /tmp/w/$N $(echo $K | tr ' ' ',') $Q 2>&1 | grep -v godot-cpu
