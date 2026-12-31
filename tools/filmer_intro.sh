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
LIKENESS=${LIKENESS:-20} # ressemblance la plus basse permise, en décibels (plan sain : 22 et plus ; abîmé : 10 à 18)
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
	# Mauvaise taille : override.cfg a disparu pendant le tournage (un autre Godot, un « git clean »).
	[ "$(ffprobe -v error -show_entries stream=width,height -of csv=p=0:s=x "$WORK/$1.mkv")" = "$SIZE" ] \
		|| { echo "$1 : tourné à la mauvaise taille" >&2; return 1; }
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
mapfile -t shots < <(sed -E "s#^(\w+) .*#$WORK/\1.mkv#" "$WORK/plans.txt")
films=(); for shot in "${shots[@]}"; do films+=(-i "$shot"); done
# Un décodeur par plan : à la file (« -f concat »), un plan d'une autre taille sort en bruit coloré, sans erreur.
join="$(for n in "${!shots[@]}"; do printf '[%d:v]' "$n"; done)concat=n=${#shots[@]}:v=1:a=0"
length=$(awk -v n="$total" -v fps=$FPS 'BEGIN { print n / fps }')
encode() { # passe, sortie…
	ffmpeg -loglevel error -y "${films[@]}" -sseof "-$length" -i "$WORK/son.avi" \
		-filter_complex "${join}[film]" -map '[film]' -map "${#shots[@]}:a" -r $FPS -c:v libtheora -b:v "$RATE" -g 60 -pass "$1" -passlogfile "$WORK/passe" \
		-c:a libvorbis -q:a 5 -t "$length" "${@:2}" < /dev/null
}
encode 1 -f null /dev/null
encode 2 assets/intro/intro.ogv
# Contrôle : en petit (le grain de la compression s'efface), chaque image du film doit ressembler à celle
# du plan tourné. Une coupe en rate une ou deux ; un plan abîmé (bruit, images mêlées) les rate toutes.
small="scale=192:108:flags=area"
ffmpeg -loglevel error -y "${films[@]}" -i assets/intro/intro.ogv -filter_complex \
	"${join},$small[a];[${#shots[@]}:v]$small[b];[a][b]psnr=stats_file=$WORK/ressemblance.txt" -f null - < /dev/null
awk -v min="$LIKENESS" -v total="$total" '{ match($0, /psnr_avg:[0-9.inf]+/); v = substr($0, RSTART + 9, RLENGTH - 9)
	bad[NR] = v != "inf" && v + 0 < min; near += bad[NR] - bad[NR - 30]
	if (near > 5) { broken = 1; print "film abîmé vers l\047image " NR; exit } }
	END { if (!broken) print NR " images contrôlées sur " total; exit (broken || NR != total) }' "$WORK/ressemblance.txt"
