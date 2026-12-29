#!/usr/bin/env bash
# Filme la vidéo d'intro (src/intro/film.gd) dans assets/intro/intro.ogv, que le jeu passe au
# lancement (opening.gd). À refaire quand le film ou les graphismes changent : environ une heure sur 4 cœurs.
# Sans textes (le jeu les pose dans la langue du joueur) ni musique (elle a son réglage).
#   tools/filmer_intro.sh [dossier de travail]
# Un plan déjà tourné dans ce dossier (fichier NOM.ok) n'est pas refait.
set -eu
cd "$(dirname "$0")/.."
GODOT=${GODOT:-godot}
SIZE=${SIZE:-1920x1080}
RATE=${RATE:-6500k}     # débit de l'image : 45 s pèsent environ 37 Mo dans le téléchargement
FPS=30                  # comme STEP dans film_intro.gd
WORK=${1:-$(mktemp -d)}
mkdir -p "$WORK" assets/intro
# --write-movie prend la taille du projet, pas --resolution : on la change le temps du tournage.
[ ! -e override.cfg ] || { echo "override.cfg existe déjà" >&2; exit 1; }
trap 'rm -f override.cfg' EXIT
printf '[display]\nwindow/size/viewport_width=%s\nwindow/size/viewport_height=%s\n' "${SIZE%x*}" "${SIZE#*x}" > override.cfg
# « nom images » par plan, d'après film.gd
grep -oP '"name": "\w+"|"seconds": [0-9.]+' src/intro/film.gd | paste - - \
	| sed -E 's/"name": "(\w+)"\t"seconds": ([0-9.]+)/\1 \2/' \
	| awk -v fps=$FPS '{ printf "%s %d\n", $1, $2 * fps + 0.5 }' > "$WORK/plans.txt"

shoot() { # nom images
	[ -e "$WORK/$1.ok" ] && return
	rm -rf "$WORK/$1"; mkdir -p "$WORK/$1"
	xvfb-run -a -s "-screen 0 ${SIZE}x24" "$GODOT" --audio-driver Dummy --rendering-driver opengl3 \
		--resolution "$SIZE" --path . --write-movie "$WORK/$1/i.png" --fixed-fps $FPS \
		-s tools/film_intro.gd -- --only="$1" --nu > "$WORK/$1.log" 2>&1
	# Les images d'avant le plan (chargement) sont en trop : on garde les dernières.
	ls "$WORK/$1"/i*.png | tail -n "$2" | sed "s/.*/file '&'\nduration 0.0333333/" > "$WORK/$1.txt"
	[ "$(grep -c ^file "$WORK/$1.txt")" = "$2" ]
	ffmpeg -loglevel error -y -r $FPS -f concat -safe 0 -i "$WORK/$1.txt" -r $FPS -frames:v "$2" \
		-c:v ffv1 -pix_fmt yuv420p "$WORK/$1.mkv" < /dev/null
	rm -rf "${WORK:?}/$1"
	touch "$WORK/$1.ok"
}
export -f shoot; export WORK SIZE GODOT FPS
xargs -P 3 -L 1 bash -euc 'shoot "$0" "$1"' < "$WORK/plans.txt"

# Les bruitages seuls, d'un trait : rien n'est dessiné.
xvfb-run -a -s "-screen 0 64x64x24" "$GODOT" --audio-driver Dummy --rendering-driver opengl3 --resolution 64x64 \
	--path . --write-movie "$WORK/son.avi" --fixed-fps $FPS -s tools/film_intro.gd -- \
	--son --nu --sans-musique > "$WORK/son.log" 2>&1
total=$(awk '{ n += $2 } END { print n }' "$WORK/plans.txt")
sed -E "s/^(\w+) .*/file '\1.mkv'/" "$WORK/plans.txt" > "$WORK/film.txt"
length=$(awk -v n="$total" -v fps=$FPS 'BEGIN { print n / fps }')
encode() { # passe, sortie…
	ffmpeg -loglevel error -y -f concat -safe 0 -i "$WORK/film.txt" -sseof "-$length" -i "$WORK/son.avi" \
		-map 0:v -map 1:a -r $FPS -c:v libtheora -b:v "$RATE" -g 60 -pass "$1" -passlogfile "$WORK/passe" \
		-c:a libvorbis -q:a 5 -t "$length" "${@:2}" < /dev/null
}
encode 1 -f null /dev/null
encode 2 assets/intro/intro.ogv
ls -l assets/intro/intro.ogv
