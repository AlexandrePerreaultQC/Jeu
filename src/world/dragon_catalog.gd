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

# --- L'œuf, l'arrivée et le vol (game/dragon_quest.gd) ---
## Au sol, il ne quitte jamais le plateau : ni marche, ni élan, ni bond ne le mènent au-delà
## de ce rayon (m) du milieu (tombé sur la corniche, il n'en remonterait pas).
const HOLD_RADIUS := PLATEAU - 1.5
const EGG_HITS := 3
const EGG_RADIUS := 1.4
const GROUP := 9600          ## numéro de bande du dragon (population.gd)
const GATE_HEAR := 260.0     ## la porte qui s'ouvre s'entend à cette distance (m)
const TOP_AGAIN := 20.0      ## s : qui vient de quitter le sommet par son bord peut y remonter d'où il est tombé
const ECHO_HEAR := 70.0      ## un écho, juste ou faux
const ROAR_HEAR := 900.0     ## ses rugissements pendant le combat : presque toute l'île
const ROAR_EVERY := 9.0
## Son arrivée : il descend du ciel en tournant, de ARRIVE_FAR mètres et ARRIVE_HEIGHT de haut.
const ARRIVE_SECONDS := 10.0
const ARRIVE_HEIGHT := 80.0
const ARRIVE_FAR := 140.0
const ARRIVE_TURNS := 0.75
## Il reprend son vol sous ces parts de vie, tourne au-dessus du plateau en faisant pleuvoir
## le givre, puis se repose : c'est le moment de frapper.
const TAKEOFF_AT := [0.66, 0.33]
const FLIGHT_SECONDS := 11.0
const FLIGHT_HEIGHT := 14.0
const FLIGHT_CIRCLE := 19.0
const FLIGHT_RISE := 2.0     ## s pour monter et pour redescendre
const FLIGHT_SPIN := 0.9     ## rad/s
## Sur cette montagne, des aiguilles courbées couvrent le plateau : il tourne plus haut et au large d'elles.
const FLIGHT_AROUND := {"orgues": {"height": 20.0, "circle": 32.0, "spin": 0.6}}
const RAIN := "dragon_rain"  ## attaque lancée du ciel (boss_catalog.gd), toutes les RAIN_EVERY s
const RAIN_EVERY := 2.6
const LANDING := "dragon_slam" ## attaque en se posant
