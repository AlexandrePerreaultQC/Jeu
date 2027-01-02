#!/usr/bin/env bash
# Tests du jeu, lancés en parallèle.
#   tools/test.sh            rapide : seulement ce que touchent les changements non commités
#   tools/test.sh rapide REF rapide : changements depuis le commit REF
#   tools/test.sh complet    tout, avant une livraison
#   tools/test.sh liste A B  seulement les essais nommés
set -u
cd "$(dirname "$0")/.."
GODOT=${GODOT:-godot}
MODE=${1:-rapide}
BASE=${2:-HEAD}
LOGS=$(mktemp -d)
start=$(date +%s)

# Chaque essai en réseau a ses ports à lui (le sien et les suivants) : ils tournent en même temps.
declare -A CMD=(
	[combat]="-s tests/combat_test.gd"
	[pouvoirs]="-s tests/powers_test.gd"
	[lueurs]="-s tests/power_look_test.gd"
	[controls]="-s tests/controls_test.gd"
	[pad]="-s tests/pad_test.gd"
	[rules]="-s tests/rules_test.gd"
	[lobby]="-s tests/lobby_test.gd"
	[salle]="-s tests/lobby_fit_test.gd"
	[lobbyfil]="-s tests/lobby_test.gd -- --fil --port=7864"
	[finder]="-s tests/finder_test.gd"
	[serveurs]="-s tests/server_list_test.gd"
	[autoplay]="-s tests/autoplay_test.gd"
	[invite]="-s tests/invite_test.gd"
	[navire]="-s tests/voyage_test.gd"
	[avance]="-s tests/store_test.gd"
	[chargement]="-s tests/loading_test.gd"
	[internet]="-s tests/internet_test.gd"
	[gel]="-s tests/stall_test.gd"
	[online]="-s tests/online_test.gd"
	[guest]="-s tests/guest_test.gd"
	[net]="-s tests/net_test.gd"
	[visibility]="-s tests/visibility_test.gd"
	[view]="-s tests/view_test.gd"
	[gestes]="-s tests/gestures_test.gd"
	[smooth]="--fixed-fps 144 -s tests/smooth_test.gd"
	[obstacles]="-s tests/obstacles_test.gd"
	[wildlife]="-s tests/wildlife_test.gd"
	[vie]="-s tests/life_test.gd"
	[creatures]="-s tests/creatures_test.gd"
	[races]="-s tests/breeds_test.gd"
	[gens]="-s tests/folk_test.gd"
	[plis]="-s tests/joints_test.gd"
	[routines]="-s tests/routines_test.gd"
	[boss]="-s tests/boss_test.gd"
	[essai]="-s tests/boss_lab_test.gd"
	[lairs]="-s tests/lairs_test.gd"
	[dragon]="-s tests/dragon_test.gd"
	[montagne]="-s tests/peak_test.gd"
	[vols]="-s tests/flight_test.gd"
	[montee]="--fixed-fps 60 -s tests/climb_test.gd"
	[meteor]="-s tests/meteor_test.gd"
	[caves]="-s tests/caves_test.gd"
	[sol]="-s tests/grounded_test.gd"
	[nature]="-s tests/nature_test.gd"
	[shaders]="-s tests/shaders_test.gd"
	[chemins]="-s tests/roads_test.gd"
	[emprises]="-s tests/overlap_test.gd"
	[stealth]="-s tests/stealth_test.gd"
	[riding]="-s tests/riding_test.gd"
	[trading]="-s tests/trading_test.gd"
	[places]="-s tests/places_test.gd"
	[team]="-s tests/team_test.gd"
	[revive]="-s tests/revive_test.gd -- --seed=1"
	[glide]="-s tests/glide_test.gd -- --seed=1"
	[loot]="-s tests/loot_test.gd -- --seed=1"
	[coinces]="-s tests/stuck_test.gd"
	[tracks]="-s tests/tracks_test.gd"
	[crown]="-s tests/crown_test.gd"
	[fin]="-s tests/end_test.gd"
	[pause]="-s tests/pause_test.gd"
	[stats]="-s tests/stats_test.gd"
	[challenges]="-s tests/challenges_test.gd"
	[cosmetics]="-s tests/cosmetics_test.gd"
	[training]="-s tests/training_test.gd"
	[claims]="--fixed-fps 60 -s tests/claims_test.gd"
	[sound]="-s tests/sound_test.gd"
	[dialogue]="-s tests/dialogue_test.gd"
	[music]="-s tests/music_test.gd"
	[aim]="--fixed-fps 60 -s tests/aim_test.gd"
	[stairs]="--fixed-fps 60 -s tests/stairs_test.gd"
	[maisons]="--fixed-fps 60 -s tests/homes_test.gd"
	[crates]="--fixed-fps 60 -s tests/crates_test.gd"
	[lights]="-s tests/lights_test.gd"
	[water]="-s tests/water_test.gd"
	[settings]="-s tests/settings_test.gd"
	[convoy]="-s tests/convoy_test.gd"
	[bogue]="-s tests/bug_test.gd"
	[maj]="-s tests/update_test.gd"
	[langue]="-s tests/langue_test.gd"
	[menu]="-s tests/menu_test.gd"
	[intro]="-s tests/intro_test.gd"
	[arrivee]="-s tests/landing_test.gd"
	[fluide]="-s tests/fluid_test.gd"
	[allure]="-s tests/move_test.gd"
	[zones]="-s tests/zones_test.gd"
	[objets]="-s tests/props_test.gd"
	[lointain]="-s tests/far_forms_test.gd"
	[controle]="-s tests/controle_test.gd"
)
want=()
late=()
# Ces essais mesurent des secondes : ils partent en dernier, quand la machine est surtout libre.
declare -A CALM=([bots]=1 [finder]=1)
calm_jobs=$(( $(nproc) / 4 > 2 ? $(nproc) / 4 : 2 ))

if [ "$MODE" = complet ]; then
	CMD[iles]="-s tests/run_tests.gd -- --count=100"
	CMD[iles90]="-s tests/run_tests.gd -- --count=30 --size=90"
	CMD[walk]="--fixed-fps 60 -s tests/walk_test.gd"
	CMD[bots]="-s tests/bots_test.gd"
	CMD[monde]="--fixed-fps 60 -s tests/world_test.gd -- --seed=1"
	CMD[monde2]="--fixed-fps 60 -s tests/world_test.gd -- --seed=8"
	want=(arrivee fluide chemins sol nature shaders emprises smooth gestes obstacles langue menu intro bogue maj convoy iles iles90 monde monde2 rules navire avance chargement lobby salle lobbyfil serveurs autoplay invite internet gel online guest combat creatures races gens plis routines boss lairs dragon montagne vols montee essai caves riding trading places team revive glide loot coinces fin pause stats tracks crown net visibility claims view aim walk stealth stairs challenges cosmetics training sound crates maisons dialogue music wildlife vie lights water controls pad settings pouvoirs lueurs meteor allure zones objets lointain controle bots finder)
	# Le lot de 20 parties passe seul, après le reste : il mesure aussi les temps de calcul.
	CMD[parties]="-s tests/match_batch.gd -- --matches=20 --first=1"
	late=(parties)
	# Le contrôle avant livraison (docs/controle.md) le lance lui-même, contre la version d'avant.
	[ -z "${SANS_PARTIES:-}" ] || late=()
elif [ "$MODE" = liste ]; then
	want=("${@:2}") # ces essais-là seulement (contrôle court)
elif [ "$MODE" = rapide ]; then
	CMD[iles]="-s tests/run_tests.gd -- --count=10"
	CMD[walk]="--fixed-fps 60 -s tests/walk_test.gd -- --seeds=1"
	CMD[bots]="-s tests/bots_test.gd -- --seeds=1 --matches=1"
	CMD[parties]="-s tests/match_batch.gd -- --matches=2 --first=1"
	CMD[monde]="--fixed-fps 60 -s tests/world_test.gd -- --seed=1"
	changed=$( (git diff --name-only "$BASE"; git ls-files --others --exclude-standard) | sort -u)
	declare -A sel=()
	for f in $changed; do
		# À part : ces fichiers tombent aussi dans les grands cas qui suivent.
		case $f in
			src/world/dragon_*|src/game/dragon_*|src/view/dragon_*|src/view/mist_puffs.gd|src/world/peak_ground.gd|src/view/site_part.gd|src/view/site_glows.gd|src/view/wind_*.gd|src/bots/dragon_hunt.gd|src/bots/nav_grid.gd) sel[dragon]=1; sel[montagne]=1; sel[vols]=1; sel[montee]=1 ;;
			src/bots/lair_raid.gd|src/creatures/boss_*|src/creatures/lair_*|src/world/lair_*|src/world/massif.gd|src/world/cave_mesh.gd|src/view/boss_*) sel[lairs]=1 ;;
			src/game/meteor*|src/creatures/boss_*|src/view/meteor_view.gd|src/bots/bot_brain.gd) sel[meteor]=1 ;;
		esac
		case $f in
			src/view/packed_mesh.gd|assets/decor/objets/*|assets/decor/lieux/*|tests/far_forms_test.gd) sel[lointain]=1 ;;
		esac
		case $f in
			*.gdshader|*.gdshaderinc|tests/shaders_test.gd) sel[shaders]=1 ;;
		esac
		case $f in
			src/creatures/boss_*|src/view/zone_marks.gd|tests/zones_test.gd) sel[zones]=1 ;;
		esac
		case $f in
			src/view/prop_*|src/view/home_fittings.gd|src/view/chest_view.gd|src/world/island_styles.gd|src/world/place_catalog.gd|src/world/throne_hall.gd|assets/decor/objets/*|assets/decor/corps/coffre*|assets/decor/corps/couvercle*|tests/props_test.gd) sel[objets]=1 ;;
		esac
		case $f in
			src/view/cart_view.gd|assets/decor/objets/convoi*) sel[convoy]=1 ;;
			src/view/crown_view.gd) sel[crown]=1 ;;
			src/view/ritual_view.gd|assets/decor/objets/rituel*) sel[revive]=1 ;;
			src/view/ground_patch.gd|src/view/scorch.gd|shaders/meteor_*|shaders/scorched*|assets/decor/objets/cratere*|assets/decor/objets/meteorite*) sel[meteor]=1 ;;
		esac
		case $f in
			src/view/nature_*|src/view/ground_details.gd|src/world/ground_style.gd|assets/decor/nature/*|tests/nature_test.gd) sel[nature]=1; sel[sol]=1; sel[view]=1 ;;
		esac
		case $f in
			src/game/rules.gd|src/game/match_sim.gd|src/world/island_data.gd|tests/move_test.gd) sel[allure]=1 ;;
		esac
		case $f in
			src/game/match_sim.gd|src/player/player.gd|tests/climb_test.gd) sel[montee]=1 ;;
		esac
		case $f in
			src/world/cave_*|src/world/massif.gd|src/world/lair_plan.gd|src/game/cave_loot.gd|src/view/cave_beast_view.gd|src/ui/map_marks.gd|src/creatures/creature_catalog.gd|tests/caves_test.gd) sel[caves]=1 ;;
		esac
		case $f in
			src/creatures/breeds.gd|src/creatures/population.gd|src/creatures/creature_catalog.gd|src/world/island_styles.gd|src/view/breed_looks.gd|src/view/packed_mesh.gd|src/view/animal_view.gd|src/view/cave_beast_view.gd|src/view/body_parts.gd|src/view/decor.gd|assets/decor/corps/*|tests/breeds_test.gd) sel[races]=1 ;;
		esac
		case $f in
			src/creatures/folk.gd|src/creatures/population.gd|src/creatures/creature_catalog.gd|src/view/folk_looks.gd|src/view/breed_looks.gd|src/view/packed_mesh.gd|src/view/fighter_view.gd|src/view/resident_view.gd|src/view/body_rig.gd|src/view/body_parts.gd|src/view/soft_joints.gd|src/view/loot_view.gd|src/view/decor.gd|src/view/display_settings.gd|src/view/warmup.gd|shaders/body*|assets/decor/corps/*|tests/folk_test.gd) sel[gens]=1 ;;
		esac
		case $f in
			src/view/weave.gd|src/view/packed_mesh.gd|src/view/decor.gd|assets/decor/images/*|assets/decor/lieux/*) sel[races]=1; sel[places]=1; sel[fluide]=1 ;;
		esac
		case $f in
			src/view/soft_joints.gd|src/view/body_parts.gd|tests/joints_test.gd) sel[plis]=1 ;;
		esac
		case $f in
			boss_lab/*|tests/boss_lab_test.gd|export_presets.cfg|project.godot|src/main.gd|src/creatures/creature_catalog.gd|src/world/lair_*) sel[essai]=1 ;;
		esac
		case $f in
			src/view/small_beasts.gd|src/view/village_life*|src/view/wildlife_*|shaders/small_beast.gdshader|src/view/animal_view.gd|src/view/body_parts.gd) sel[wildlife]=1; sel[convoy]=1 ;;
		esac
		case $f in
			src/view/small_beasts.gd|src/view/wildlife_*|src/view/work_view.gd|src/view/work_catalog.gd|src/view/shutters_view.gd|src/view/tracks_view.gd|src/view/village_*|src/world/work_spots.gd|tests/life_test.gd) sel[vie]=1 ;;
		esac
		case $f in
			src/game/*|src/net/*|src/world/*|src/ui/match_settings_panel.gd|src/creatures/population.gd) sel[settings]=1 ;;
		esac
		case $f in
			src/*.gd|tests/langue_test.gd) sel[langue]=1 ;;
		esac
		case $f in
			src/ui/lobby_screen.gd|src/ui/menu_theme.gd|tests/lobby_fit_test.gd) sel[salle]=1 ;;
		esac
		case $f in
			src/view/voyage/*|src/view/boat_view.gd|src/view/landing_view.gd|src/ui/lobby_screen.gd|src/ui/finder_screen.gd|src/net/room*.gd|src/main.gd|tests/voyage_test.gd) sel[navire]=1 ;;
		esac
		case $f in
			src/world/*|src/view/view_maker.gd|src/game/island_store.gd|src/game/next_match.gd|src/intro/opening.gd|src/main.gd|tests/store_test.gd) sel[avance]=1 ;;
		esac
		case $f in
			src/ui/loading_*|src/game/load_steps.gd|src/game/next_match.gd|src/view/view_maker.gd|src/view/warmup.gd|src/world/island_view.gd|src/world/island_generator.gd|src/main.gd|assets/loading/*|tests/loading_test.gd) sel[chargement]=1 ;;
		esac
		case $f in
			src/view/powers/altar_view.gd|src/view/ground_details.gd|src/world/ground_style.gd) sel[pouvoirs]=1 ;;
		esac
		case $f in
			src/powers/*|src/view/powers/*|src/view/power_view.gd|src/ui/power_*|src/ui/icons.gd|src/view/gestures.gd|shaders/power_*|tests/power_look_test.gd) sel[lueurs]=1 ;;
		esac
		case $f in
			src/net/*|tests/lobby_test.gd) sel[lobbyfil]=1 ;;
		esac
		case $f in
			src/net/server_thread.gd|src/net/match_*|src/view/warmup.gd|src/view/sharpness.gd|src/view/fighter_view.gd|src/view/*_view.gd|src/view/display_settings.gd|src/world/mesh_builder.gd|src/main.gd) sel[fluide]=1 ;;
		esac
		case $f in
			src/autoplay/*|src/net/*|src/main.gd|tests/autoplay_test.gd) sel[autoplay]=1 ;;
		esac
		case $f in
			src/net/*|src/ui/finder_screen.gd|src/autoplay/*|docs/serveurs.exemple.json|tests/server_list_test.gd) sel[serveurs]=1 ;;
		esac
		case $f in
			src/report/*|src/ui/bug_panel.gd|src/main.gd|tests/bug_test.gd) sel[bogue]=1 ;;
		esac
		case $f in
			src/intro/*|assets/intro/*|src/view/*|src/world/*|src/audio/tunes.gd|src/ui/main_menu.gd|tests/intro_test.gd) sel[intro]=1 ;;
		esac
		case "$f" in
			src/ui/main_menu.gd|src/ui/menu_theme.gd|src/text/*|tests/menu_test.gd) sel[menu]=1 ;;
		esac
		case $f in
			src/boot/*|src/update/*|src/ui/update_panel.gd|src/main.gd|tests/update_test.gd|tools/sign_release.gd) sel[maj]=1 ;;
		esac
		case $f in
			src/game/landing*|src/game/beaches.gd|src/game/chests.gd|src/game/match_sim.gd|src/net/*|src/ui/landing_screen.gd|src/view/landing_view.gd|src/main.gd|tests/landing_test.gd) sel[arrivee]=1 ;;
		esac
		case $f in
			*.md|*.uid|src/text/*|src/intro/*|tests/intro_test.gd|tools/film_intro.gd|shaders/ink.gdshader|shaders/cartoon.gdshader|tests/langue_test.gd|src/report/*|tests/bug_test.gd|src/boot/*|src/update/*|tests/update_test.gd|tools/sign_release.gd|boss_lab/*|tests/boss_lab_test.gd|export_presets.cfg|tools/Tester-boss.bat|tools/Jouer-bots.*|src/autoplay/*|tests/autoplay_test.gd|tests/server_list_test.gd|docs/serveurs.exemple.json) ;;
			src/dialogue/*|src/view/speech_view.gd|tests/dialogue_test.gd|tools/talk_walk.gd) sel[routines]=1; sel[dialogue]=1; sel[view]=1 ;;
			src/world/*) sel[chemins]=1; sel[sol]=1; sel[emprises]=1; sel[obstacles]=1; sel[visibility]=1; sel[routines]=1; sel[water]=1; sel[lights]=1; sel[wildlife]=1; sel[vie]=1; sel[music]=1; sel[maisons]=1; sel[crates]=1; sel[claims]=1; sel[training]=1; sel[stairs]=1; sel[stealth]=1; sel[places]=1; sel[iles]=1; sel[walk]=1; sel[monde]=1 ;;
			src/creatures/*) sel[convoy]=1; sel[routines]=1; sel[music]=1; sel[crates]=1; sel[training]=1; sel[cosmetics]=1; sel[challenges]=1; sel[stairs]=1; sel[stats]=1; sel[team]=1; sel[stealth]=1; sel[creatures]=1; sel[boss]=1; sel[riding]=1; sel[trading]=1; sel[places]=1; sel[parties]=1; sel[net]=1; sel[sound]=1; sel[dialogue]=1 ;;
			tests/power_look_test.gd) ;;
			src/powers/*|tests/powers_test.gd|src/world/altar_plan.gd) sel[pouvoirs]=1; sel[glide]=1; sel[combat]=1; sel[rules]=1; sel[claims]=1; sel[net]=1; sel[training]=1; sel[view]=1; sel[sound]=1; sel[parties]=1 ;;
			src/game/*|src/net/*) sel[pouvoirs]=1; sel[glide]=1; sel[loot]=1; sel[obstacles]=1; sel[convoy]=1; sel[routines]=1; sel[music]=1; sel[crates]=1; sel[training]=1; sel[cosmetics]=1; sel[stairs]=1; sel[challenges]=1; sel[stats]=1; sel[fin]=1; sel[tracks]=1; sel[crown]=1; sel[team]=1; sel[revive]=1; sel[stealth]=1; sel[places]=1; sel[creatures]=1; sel[boss]=1; sel[riding]=1; sel[trading]=1; sel[aim]=1; sel[combat]=1; sel[rules]=1; sel[claims]=1; sel[net]=1; sel[visibility]=1; sel[lobby]=1; sel[finder]=1; sel[invite]=1; sel[internet]=1; sel[gel]=1; sel[online]=1; sel[guest]=1; sel[parties]=1; sel[sound]=1; sel[dialogue]=1 ;;
			src/bots/*) sel[coinces]=1; sel[music]=1; sel[maisons]=1; sel[crates]=1; sel[boss]=1; sel[stairs]=1; sel[tracks]=1; sel[team]=1; sel[revive]=1; sel[places]=1; sel[bots]=1; sel[parties]=1; sel[monde]=1 ;;
			src/ui/*) sel[loot]=1; sel[finder]=1; sel[controls]=1; sel[pad]=1; sel[invite]=1; sel[guest]=1; sel[online]=1; sel[training]=1; sel[cosmetics]=1; sel[challenges]=1; sel[stats]=1; sel[fin]=1; sel[pause]=1; sel[crown]=1; sel[view]=1; sel[aim]=1; sel[sound]=1 ;;
			src/view/*|shaders/*) sel[gestes]=1; sel[smooth]=1; sel[routines]=1; sel[water]=1; sel[lights]=1; sel[cosmetics]=1; sel[tracks]=1; sel[crown]=1; sel[view]=1 ;;
			src/player/*|src/main.*) sel[loot]=1; sel[gestes]=1; sel[smooth]=1; sel[controls]=1; sel[pad]=1; sel[crates]=1; sel[guest]=1; sel[online]=1; sel[cosmetics]=1; sel[training]=1; sel[stairs]=1; sel[challenges]=1; sel[fin]=1; sel[pause]=1; sel[stealth]=1; sel[aim]=1; sel[combat]=1; sel[walk]=1; sel[view]=1; sel[sound]=1 ;;
			src/audio/*|src/ui/sound_panel.gd) sel[music]=1; sel[sound]=1; sel[fin]=1; sel[training]=1 ;;
			tests/fluid_test.gd|tools/bench_*.gd|tools/count_view.gd) sel[fluide]=1 ;;
			tests/grounded_test.gd) sel[sol]=1 ;;
			tests/roads_test.gd) sel[chemins]=1 ;;
			tests/overlap_test.gd) sel[emprises]=1 ;;
			tests/convoy_test.gd) sel[convoy]=1 ;;
			tests/move_test.gd|tests/zones_test.gd|tests/nature_test.gd) ;;
			tools/controle/*|tests/controle_test.gd) sel[controle]=1 ;;
			tests/shaders_test.gd|tests/far_forms_test.gd) ;;
			tests/obstacles_test.gd) sel[obstacles]=1 ;;
			tests/smooth_test.gd) sel[smooth]=1 ;;
			tests/settings_test.gd) sel[settings]=1 ;;
			tests/sound_test.gd) sel[sound]=1 ;;
			tests/wildlife_test.gd) sel[wildlife]=1 ;;
			tests/life_test.gd) sel[vie]=1 ;;
			tests/lights_test.gd) sel[lights]=1 ;;
			tests/water_test.gd) sel[water]=1 ;;
			tests/combat_test.gd) sel[combat]=1 ;;
			tests/controls_test.gd) sel[controls]=1 ;;
			tests/pad_test.gd) sel[pad]=1 ;;
			tests/world_test.gd) sel[monde]=1 ;;
			tests/creatures_test.gd) sel[lairs]=1; sel[tracks]=1; sel[crown]=1; sel[creatures]=1; sel[boss]=1; sel[riding]=1; sel[trading]=1; sel[places]=1; sel[team]=1 ;;
			tests/breeds_test.gd) ;;
			tests/folk_test.gd|tests/joints_test.gd) ;;
			tests/places_test.gd) sel[places]=1 ;;
			tests/routines_test.gd) sel[routines]=1 ;;
			tests/boss_test.gd) sel[boss]=1 ;;
			tests/lairs_test.gd) sel[lairs]=1 ;;
			tests/dragon_test.gd) sel[dragon]=1; sel[montagne]=1 ;;
			tests/peak_test.gd) sel[montagne]=1 ;;
			tests/flight_test.gd) sel[vols]=1 ;;
			tests/climb_test.gd) sel[montee]=1 ;;
			tests/meteor_test.gd) sel[meteor]=1 ;;
			tests/caves_test.gd) sel[caves]=1 ;;
			tests/team_test.gd) sel[team]=1 ;;
			tests/landing_test.gd) ;;
			tests/revive_test.gd) sel[revive]=1 ;;
			tests/glide_test.gd) sel[glide]=1 ;;
			tests/loot_test.gd) sel[loot]=1 ;;
			tests/stuck_test.gd) sel[coinces]=1 ;;
			tests/tracks_test.gd) sel[tracks]=1 ;;
			tests/crown_test.gd) sel[crown]=1 ;;
			tests/end_test.gd) sel[fin]=1 ;;
			tests/pause_test.gd) sel[pause]=1 ;;
			tests/stats_test.gd) sel[stats]=1 ;;
			tests/challenges_test.gd) sel[challenges]=1 ;;
			tests/cosmetics_test.gd) sel[cosmetics]=1 ;;
			tests/trading_test.gd) sel[trading]=1 ;;
			src/training/*|tests/training_test.gd) sel[training]=1 ;;
			tests/riding_test.gd) sel[riding]=1 ;;
			tests/rules_test.gd) sel[rules]=1 ;;
			tests/net_test.gd) sel[net]=1 ;;
			tests/visibility_test.gd) sel[visibility]=1 ;;
			tests/claims_test.gd) sel[claims]=1 ;;
			tests/lobby_test.gd) sel[lobby]=1 ;;
			tests/finder_test.gd|tests/finder_peer.gd) sel[finder]=1 ;;
			tests/invite_test.gd) sel[invite]=1 ;;
			tests/stall_test.gd) sel[gel]=1 ;;
			tests/internet_test.gd|tools/udp_relay.gd) sel[internet]=1 ;;
			tests/online_test.gd|tests/online_peer.gd) sel[online]=1 ;;
			tests/view_test.gd) sel[view]=1 ;;
			tests/gestures_test.gd) sel[gestes]=1 ;;
			tests/guest_test.gd) sel[guest]=1 ;;
			tests/aim_test.gd) sel[aim]=1 ;;
			tests/stealth_test.gd) sel[stealth]=1 ;;
			tests/bots_test.gd) sel[bots]=1 ;;
			tests/walk_test.gd) sel[walk]=1 ;;
			tests/stairs_test.gd) sel[stairs]=1 ;;
			tests/homes_test.gd) sel[maisons]=1 ;;
			tests/music_test.gd) sel[music]=1 ;;
			tests/crates_test.gd) sel[crates]=1 ;;
			tests/run_tests.gd) sel[iles]=1 ;;
			tests/match_batch.gd) sel[parties]=1 ;;
			*) sel[aim]=1; sel[combat]=1; sel[view]=1 ;;
		esac
	done
	# Le lot mesure des temps de calcul : il passe seul.
	[ -z "${sel[parties]:-}" ] || { unset 'sel[parties]'; late=(parties); }
	want=("${!sel[@]}")
else
	echo "Usage : tools/test.sh [rapide [REF] | complet | liste ESSAI…]"; exit 2
fi

if [ $(( ${#want[@]} + ${#late[@]} )) -eq 0 ]; then echo "Rien à tester."; exit 0; fi

# Sous Windows (Git Bash), Godot range user:// sous APPDATA : jamais dans les fichiers du joueur.
user_folder() {
	if command -v cygpath >/dev/null; then cygpath -w "$LOGS/$1.user"; else echo "${APPDATA:-}"; fi
}

fail=0
run_group() {
	local -A pid=()
	for name in "$@"; do
		while [ -n "${CALM[$name]:-}" ] && [ "$(jobs -rp | wc -l)" -ge "$calm_jobs" ]; do wait -n 2>/dev/null || break; done
		# shellcheck disable=SC2086
		( s=$(date +%s); mkdir -p "$LOGS/$name.user" # chacun son user:// : ils se gêneraient
		  XDG_DATA_HOME="$LOGS/$name.user" APPDATA="$(user_folder "$name")" timeout 1500 "$GODOT" --headless --path . ${CMD[$name]} >"$LOGS/$name.log" 2>&1
		  code=$?; echo "$(( $(date +%s) - s ))" >"$LOGS/$name.time"; exit $code ) &
		pid[$name]=$!
		while [ "$(jobs -rp | wc -l)" -ge "$(nproc)" ]; do wait -n 2>/dev/null || break; done
	done
	for name in "$@"; do
		if wait "${pid[$name]}"; then r=OK; else r=ÉCHEC; fail=1; fi
		printf '%-10s %-6s %4ss  %s\n' "$name" "$r" "$(cat "$LOGS/$name.time")" \
			"$(grep -E 'RÉSUMÉ|view_test :' "$LOGS/$name.log" | tail -1 | cut -c1-150)"
		[ $r = OK ] || grep -E 'ÉCHEC|SCRIPT ERROR' "$LOGS/$name.log" | head -5
	done
}

[ ${#want[@]} -eq 0 ] || run_group "${want[@]}"
[ ${#late[@]} -eq 0 ] || run_group "${late[@]}"
echo "Total : $(( $(date +%s) - start )) s. Journaux : $LOGS"
exit $fail
