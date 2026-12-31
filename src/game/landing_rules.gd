extends RefCounted
## Arrivée en barque avec choix de la plage (docs/arrivee.md). Que des données.

const CHOICE_SECONDS := 45.0   ## pour choisir
const ALL_CHOSEN_SECONDS := 5.0 ## dès que tout le monde a choisi
const SAIL_SECONDS := 7.5      ## la barque approche, puis on saute à terre (passable)
const BOT_FIRST := 3.0         ## les bots choisissent à des moments étalés entre ces deux-là
const BOT_LAST := 26.0
## Serveur de recherche (landing.gd, « masked ») : un allié bot suit son joueur après ce délai.
const FOLLOW_DELAY := Vector2(2.0, 10.0)
## Tempéraments des bots : « crowd » > 0 vise là où l'on se bouscule (l'action), < 0 la fuit.
const TEMPERS: Array[Dictionary] = [
	{"crowd": 1.2, "weight": 0.3}, # fonceurs
	{"crowd": 0.0, "weight": 0.4}, # au hasard
	{"crowd": -2.0, "weight": 0.3}, # prudents
]
## Les plages : un secteur de côte chacune, dans le sens de Vector2.angle() (0 : est).
const BEACHES: Array[String] = ["Plage de l'est", "Plage du sud-est", "Plage du sud",
		"Plage du sud-ouest", "Plage de l'ouest", "Plage du nord-ouest", "Plage du nord",
		"Plage du nord-est"]
const TEAM_GAP := 150.0     ## écart voulu entre deux équipes au débarquement
const GAP_SHRINK := 0.8    ## s'il n'y a plus la place, l'écart demandé rétrécit d'autant
const CHEST_AWAY := 3.0     ## le coffre, à tant de mètres vers l'intérieur des terres
const CHEST_HEIGHT := 0.6
## Équipe sans joueur : une arme de base, une seule. Un joueur a son propre coffre, qui
## contient le départ qu'il a choisi (departures.gd).
const CHEST_ITEMS := [["weapon", "dagger", 0], ["weapon", "axe", 0], ["weapon", "spear", 0]]
const RESEND_TICKS := 5    ## l'état du choix est renvoyé au moins à ce rythme
