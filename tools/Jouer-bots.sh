#!/usr/bin/env bash
# Joueurs automatiques (docs/essai-reseau.md). À placer à côté de BattleRoyale.x86_64.
# Ctrl+C arrête ; le bilan est dans bilan-bots.txt. Options : voir le document.
cd "$(dirname "$(readlink -f "$0")")" || exit 1
if [ ! -f BattleRoyale.x86_64 ]; then
	echo "BattleRoyale.x86_64 introuvable : placez ce fichier dans le dossier du jeu."
	read -r -p "Entrée pour fermer."
	exit 1
fi
# Au double-clic : deux questions. En argument : ./Jouer-bots.sh 50 hote:7777 --parties=2
# (le nombre et l'adresse d'abord, facultatifs ; puis les options du document).
nombre=""
adresse=""
if [ $# -eq 0 ]; then
	read -r -p "Nombre de joueurs automatiques (1 à 64) [8] : " nombre
	read -r -p "Adresse du serveur (Entrée = celle du jeu) : " adresse
fi
if [[ ${1:-} =~ ^[0-9]+$ ]]; then
	nombre=$1
	shift
	if [ $# -gt 0 ] && [[ $1 != --* ]]; then
		adresse=$1
		shift
	fi
fi
options=("--joueurs-auto=${nombre:-8}")
[ -z "$adresse" ] || options+=("--adresse=$adresse")
options+=("$@")
if [[ ${nombre:-8} =~ ^[0-9]+$ ]] && [ "${nombre:-8}" -gt 8 ]; then
	echo "Plus de 8 : le serveur doit être lancé avec  -- --par-adresse=${nombre}"
fi
chmod +x BattleRoyale.x86_64
./BattleRoyale.x86_64 --headless -- "${options[@]}" "--bilan=$PWD/bilan-bots.txt"
