#!/bin/bash
# essai.sh <script> <numéro> brouillon|plein [choix…] : modèles (en parallèle) puis planche ; rien n'est photographié si un modèle a échoué
# le script se cherche dans le dossier d'où l'on lance, puis ici (celui d'un autre dossier peut se dire en entier : ../nature/e120_chene)
S=${1%.py}; N=$2; Q=$3; shift 3; K=${@:-1 2 3}
[ "$Q" = plein ] && Q=
ICI=$(dirname "$(readlink -f "$0")")
[ -f "$S.py" ] || S=$ICI/$S
D=$(cd "$(dirname "$S")" && pwd); S=$(basename "$S"); export PYTHONPATH=$D:$ICI
mkdir -p /tmp/w/$N; cd "$ICI"
for k in $K; do rm -f /tmp/w/$N/$N-$k.json; /tmp/bv/bin/python "$D/$S.py" /tmp/w/$N $k $Q > /tmp/w/$N/$k.log 2>&1 & done; wait
for k in $K; do grep -E "Error|error|File|TRIANGLES|===" /tmp/w/$N/$k.log | tail -5; done
for k in $K; do [ -f /tmp/w/$N/$N-$k.json ] || { echo "modèle $k manquant"; exit 1; }; done
/tmp/bv/bin/python planche.py "$S" /tmp/w/$N /tmp/w/$N $(echo $K | tr ' ' ',') $Q 2>&1 | grep -v godot-cpu
