extends RefCounted
## Le Dragon de brume : tout ce qui se règle sur sa montagne, son énigme et son vol.
## Lui-même : creature_catalog.gd ; ses attaques : creatures/boss_catalog.gd.

## Les dragons qui peuvent dormir sous la montagne : un seul par île (boss_versions.gd).
const KINDS: Array[String] = ["mist_dragon", "aurora_dragon", "hill_dragon"]

# --- La montagne ---
## Sculptées dans les trois modèles (dragon_layouts.gd) : changer une de ces valeurs demande de les
## refaire (tools/concepts/ia/lieux/jeu_montagne.py).
const PLATEAU := 24.0        ## rayon (m) du plateau du sommet, où se livre le combat
const CLIFF := 2.2           ## pente des falaises sous la corniche (tangente)
const RAMP_HALF := 7.0       ## demi-largeur de la corniche
const ROCKS := 6             ## rochers pour se couvrir sur le plateau, à cette distance du milieu
const ROCK_RING := 15.0
## Ce qui arrête, déjà dessiné par le modèle (PlaceCatalog.PROPS).
const SOLID := "peak_stone"

# --- Où elle se pose (dragon_plan.gd) ---
const SITE := {
	"high": 0.45,       ## seulement au-dessus de cette part du plus haut relief de l'île
	"hop": 2,           ## pas de la recherche (cases)
	"clear": 12.0,      ## ce qui ne bouge pas (gaps) reste au moins à cette distance de la montagne (m)
	## Autour de quoi rien ne bouge, à cette distance (m) ; shore : ni plus bas que cette altitude.
	"gaps": {"road": 8.0, "river": 10.0, "shore": 1.5, "home": 8.0, "village": 8.0, "place": 8.0, "lair": 8.0,
			"spawn": 40.0, "castle": 150.0},
	"over": 1.0,        ## le sommet dépasse le plus haut relief de l'île d'autant (m)
	"hides": 0.33,      ## sur cette part du raccord, le relief de l'île disparaît
	"exit": 40.0,       ## à cette distance de la placette, par où l'on vient, le raccord compte davantage
	"exit_cost": 1.5,
	"apart": 24.0,      ## écart entre deux places essayées (m)
	"tries": 12,
	"best": 200,        ## places comparées de près
	"samples": 200,     ## points où l'on compare le relief
}
const BARE_SLOPE := 0.9      ## rien ne pousse où son raccord est plus raide

# --- Le vent de la montée (dragon_wind.gd) ---
## Des rafales descendent du sommet le long de la corniche et emportent qui n'est pas derrière une
## colonne. Entre deux, on a le temps de gagner la suivante, même à la marche.
const WIND := {
	"every": 9.0,         ## s d'une rafale à la suivante
	"rise": 1.6,          ## s où elle se lève : on la voit et on l'entend, elle n'emporte pas encore
	"blow": [2.6, 3.6],   ## s où elle emporte : jamais tout à fait la même durée
	"snap": 0.3,          ## s pour prendre toute sa force
	"fall": 0.6,          ## et pour retomber
	"front": 30.0,        ## elle descend le sentier à cette vitesse (m/s)
	"push": 9.0,          ## et emporte vers le bas à celle-ci (m/s) ; personne ne remonte contre elle
	"high": 4.0,          ## jusqu'à cette hauteur au-dessus du sentier (m) : sauter n'y change rien
	"from": 7.0,          ## du plateau à la porte, elle souffle entre ces distances (m descendus)
	"to": 141.0,
	"soft": 5.0,          ## elle naît et meurt sur autant de mètres
	"shown": 0.5,         ## et n'y emporte que là où l'œil lui voit au moins cette part de sa force
	"swell": 0.55,        ## force qu'on lui voit quand elle va frapper (0 à 1)
	"breeze": 0.12,       ## et ce qu'il reste de vent entre deux rafales
	"lee": 4.6,           ## l'abri va jusqu'à tant de mètres derrière le milieu d'une colonne
	"lee_side": 0.2,      ## et la déborde d'autant de chaque côté
	"stand": 1.2,         ## où un joueur automatique s'y tient, derrière sa face (m)
	"hear": [8.0, 90.0],  ## à plein, puis plus du tout, à ces distances du sentier (m)
	"hear_lee": 0.55,     ## ce qu'on en entend à l'abri
	"howl": 0.45,         ## elle hurle en se levant ; ce qu'il en reste quand elle emporte
	## Ce que le serveur pardonne à un joueur : il apprend l'heure en retard (s), et ses pas aussi (m).
	"late": 0.5,
	"slack": 2.5,
}

# --- L'énigme des trois échos ---
## Les trois gardiens de pierre : la fresque les montre dans l'ordre à frapper.
const ECHOES := ["renard", "corbeau", "loup"]
const STATUE_BACK := 10.0    ## du pied du sentier au milieu de la placette (m)
const STATUE_DEEP := 6.0     ## les statues sont plus loin d'autant, face à la porte
const STATUE_SIDE := 6.5     ## écart entre deux statues
const STELE := [3.0, 9.5]    ## la stèle gravée : [au-delà du pied, écart au milieu du sentier]
const STATUE_RADIUS := 2.2   ## du milieu d'un gardien à son bord : on le frappe à bout de lame de là
const WAKE_KIND := "goblin"  ## ce qu'une erreur réveille
const WAKE_COUNT := 3
const WAKE_GROUP := 9500     ## numéro de leur bande (population.gd)
const WAKE_PAUSE := 25.0     ## s avant qu'une autre erreur en réveille d'autres
const WAKE_MAX := 3         ## réveils par partie, au plus ; aucun tant que les précédents vivent
const STRIKE_PAUSE := 0.4    ## s entre deux coups comptés sur la pierre ou l'œuf
const FRESCO_SIGHT := 90.0   ## la fresque n'est envoyée qu'à cette distance (m)

# --- L'œuf et le combat (game/dragon_quest.gd) ---
const EGG_HITS := 3
const EGG_RADIUS := 1.4
const GROUP := 9600          ## numéro de bande du dragon (population.gd)
const GATE_HEAR := 260.0     ## la porte qui s'ouvre s'entend à cette distance (m)
const TOP_AGAIN := 20.0      ## s : qui vient de quitter le sommet par son bord peut y remonter d'où il est tombé
const ECHO_HEAR := 70.0      ## un écho, juste ou faux
const ROAR_HEAR := 900.0     ## ses rugissements pendant le combat : presque toute l'île
const ROAR_EVERY := 9.0
## Il reprend son vol sous ces parts de vie, tourne au-dessus du plateau en faisant pleuvoir
## le givre, puis se repose : c'est le moment de frapper.
const TAKEOFF_AT := [0.66, 0.33]
const RAIN := "dragon_rain"  ## attaque lancée du ciel (boss_catalog.gd), toutes les RAIN_EVERY s
const RAIN_EVERY := 2.6
const LANDING := "dragon_slam" ## attaque en se posant

# --- Ses vols (dragon_flight.gd) ---
## Un vol s'écrit par étapes : [s, distance au milieu du plateau (m), hauteur (m), tours depuis turn0, part qu'il
## garde de la place d'où il part] ; il passe de l'une à l'autre sans à-coup. Après tout changement ici ou dans une
## montagne, tests/flight_test.gd dit si son cou, sa queue ou une aile passe à travers quelque chose.
const NARROW := 0.732        ## son cap (tours depuis turn0) à la verticale : ses ailes passent entre les aiguilles des Orgues
const INWARD := NARROW + 0.5 ## … donc de quel côté il vient se poser
const ON_COURSE := [2.0, 5.0] ## m/s : plus lent il garde ce cap, plus vite il regarde où il va
const TURN_AWAY := 1.4       ## s pour s'y tourner en quittant le sol
## Son arrivée : du lointain, il passe au-dessus de tout, puis plonge au milieu, ailes serrées, et freine en les ouvrant.
const ARRIVE_SECONDS := 10.0
const ARRIVE := [[0.0, 140.0, 80.0, INWARD - 0.22, 0.0], [5.0, 26.0, 51.0, INWARD - 0.03, 0.0]]
const DIVE := [[-4.0, 9.0, 46.0, INWARD, 0.0], [-3.4, 3.0, 39.0, INWARD, 0.0], [-2.8, 0.6, 29.5, INWARD, 0.0], [-1.6, 0.0, 11.0, INWARD, 0.0],
		[-0.8, 0.0, 4.0, INWARD, 0.0], [0.0, 0.0, 0.0, INWARD, 0.0]] ## s avant la fin
## Ses envols, selon la montagne. ways : en combien de sens il peut faire ce vol (il prend le plus proche de son cap ;
## 0 : droit devant lui) ; rain : entre ces instants (s) il fait pleuvoir le givre ; land : les étapes de la fin.
const FLIGHTS := {
	# Un tour au-dessus du plateau, puis il y revient par-dessus les rochers.
	"escalier": {"seconds": 11.0, "ways": 0, "rain": [2.0, 9.0], "keys": [
			[0.0, 0.0, 0.0, INWARD - 1.02, 1.0], [0.3, 0.0, 0.0, INWARD - 1.02, 1.0], [1.3, 1.0, 7.6, INWARD - 1.01, 0.4],
			[2.5, 9.5, 12.0, INWARD - 0.93, 0.1], [3.8, 16.5, 15.0, INWARD - 0.765, 0.0], [7.3, 17.0, 15.0, INWARD - 0.24, 0.0]],
			"land": [[-2.9, 14.5, 14.2, INWARD - 0.115, 0.0], [-1.9, 8.0, 10.8, INWARD - 0.03, 0.0], [-1.1, 3.0, 6.5, INWARD, 0.0],
			[-0.5, 0.7, 2.6, INWARD, 0.0], [0.0, 0.0, 0.0, INWARD, 0.0]]},
	"glacier": {"seconds": 11.0, "ways": 0, "rain": [2.0, 9.0], "keys": [
			[0.0, 0.0, 0.0, INWARD - 1.12, 1.0], [0.3, 0.0, 0.0, INWARD - 1.12, 1.0], [1.3, 1.0, 7.6, INWARD - 1.11, 0.4],
			[2.5, 8.0, 12.0, INWARD - 1.01, 0.1], [3.8, 12.5, 15.0, INWARD - 0.8, 0.0], [7.3, 13.0, 15.0, INWARD - 0.21, 0.0]],
			"land": [[-2.9, 11.5, 14.2, INWARD - 0.09, 0.0], [-1.9, 7.0, 10.8, INWARD - 0.02, 0.0], [-1.1, 3.0, 6.5, INWARD, 0.0],
			[-0.5, 0.7, 2.6, INWARD, 0.0], [0.0, 0.0, 0.0, INWARD, 0.0]]},
	# Des aiguilles courbées couvrent le plateau : il monte tout droit entre elles, fait un demi-tour au-dessus, et replonge.
	"orgues": {"seconds": 13.5, "ways": 2, "rain": [2.5, 10.5], "land": DIVE, "keys": [
			[0.0, 0.0, 0.0, NARROW, 1.0], [0.3, 0.0, 0.0, NARROW, 1.0], [1.7, 0.0, 6.0, NARROW, 0.0], [3.2, 0.0, 25.0, NARROW, 0.0],
			[4.0, 1.5, 37.0, NARROW, 0.0], [4.9, 9.0, 43.0, NARROW + 0.05, 0.0], [5.9, 15.0, 45.0, NARROW + 0.17, 0.0],
			[8.7, 16.0, 48.0, INWARD - 0.05, 0.0]]},
}
