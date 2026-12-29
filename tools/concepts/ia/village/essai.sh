#!/bin/bash
# essai.sh <script> <numéro> [brouillon] [choix…] : modèles (en parallèle) puis planche ; rien n'est photographié si un modèle a échoué
S=$1; N=$2; Q=$3; shift 3; K=${@:-1 2 3}
[ "$Q" = plein ] && Q=
mkdir -p /tmp/w/$N; cd /home/user/Jeu/tools/concepts/ia/village
for k in $K; do rm -f /tmp/w/$N/$N-$k.json; /tmp/bv/bin/python $S.py /tmp/w/$N $k $Q > /tmp/w/$N/$k.log 2>&1 & done; wait
for k in $K; do grep -E "Error|error|File|TRIANGLES|===" /tmp/w/$N/$k.log | tail -5; done
for k in $K; do [ -f /tmp/w/$N/$N-$k.json ] || { echo "modèle $k manquant"; exit 1; }; done
/tmp/bv/bin/python planche.py $S /tmp/w/$N /tmp/w/$N $(echo $K | tr ' ' ',') $Q 2>&1 | grep -v godot-cpu
