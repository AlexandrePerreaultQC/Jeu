extends RefCounted
## Niveaux des bots, tout prêts. Données seulement : une entrée de LEVELS = un choix du réglage
## « Niveau des bots ». bot_brain.gd applique les gestes ; match_settings.gd reprend les noms,
## l'habileté et les dégâts (aucun preload ici, pour éviter une boucle).
## « Normal » est le jeu d'origine. Les paires (x, y) vont du bot le moins habile au plus
## habile, sauf reaction, error_deg et react : bornes d'un tirage.
##
## skill, damage : valeurs que le choix du niveau met dans les curseurs.
## reaction : secondes avant le premier coup ; grace : part de Rules.HUMAN_GRACE ;
## error_deg : erreur de visée ; react : délai pour répondre à un coup ou une flèche ;
## guard, roll, parry : réponse à un coup ; arrow_roll, arrow_guard : à une flèche ;
## answer_* : à un coup chargé ; charge : coup chargé ; head : visée à la tête ;
## drop : part de l'erreur sur la chute des flèches ; rest : secondes d'hésitation de plus
## entre deux coups ; discipline : chance de suivre chaque règle de survie (survival.gd).

const NORMAL := 1
## Choix du réglage après les niveaux : la force suit la cote des joueurs (game/rank.gd).
const BY_ELO := 3
const RANKED := 4

const LEVELS: Array[Dictionary] = [
	{"name": "Facile", "skill": 20, "damage": 40,
			"reaction": Vector2(0.8, 1.4), "grace": 1.6, "error_deg": Vector2(5.0, 10.0),
			"react": Vector2(0.2, 0.4),
			"guard": Vector2(0.15, 0.30), "roll": Vector2(0.05, 0.12), "parry": Vector2(0.0, 0.03),
			"arrow_roll": Vector2(0.05, 0.15), "arrow_guard": 0.25,
			"answer_guard": Vector2(0.15, 0.25), "answer_back": Vector2(0.10, 0.15),
			"answer_strike": Vector2(0.0, 0.10),
			"charge": Vector2(0.02, 0.06), "head": 0.02, "drop": 1.4, "rest": 0.6, "discipline": 0.25},
	{"name": "Normal", "skill": 50, "damage": 60,
			"reaction": Vector2(0.4, 0.9), "grace": 1.0, "error_deg": Vector2(3.0, 7.0),
			"react": Vector2(0.12, 0.25),
			"guard": Vector2(0.30, 0.55), "roll": Vector2(0.10, 0.25), "parry": Vector2(0.04, 0.10),
			"arrow_roll": Vector2(0.15, 0.30), "arrow_guard": 0.4,
			"answer_guard": Vector2(0.25, 0.45), "answer_back": Vector2(0.15, 0.20),
			"answer_strike": Vector2(0.10, 0.30),
			"charge": Vector2(0.05, 0.15), "head": 0.04, "drop": 1.0, "rest": 0.0, "discipline": 0.7},
	{"name": "Difficile", "skill": 100, "damage": 100,
			"reaction": Vector2(0.2, 0.4), "grace": 0.5, "error_deg": Vector2(1.0, 2.5),
			"react": Vector2(0.08, 0.14),
			"guard": Vector2(0.35, 0.38), "roll": Vector2(0.25, 0.30), "parry": Vector2(0.20, 0.28),
			"arrow_roll": Vector2(0.40, 0.55), "arrow_guard": 0.45,
			"answer_guard": Vector2(0.30, 0.35), "answer_back": Vector2(0.20, 0.22),
			"answer_strike": Vector2(0.30, 0.42),
			"charge": Vector2(0.15, 0.25), "head": 0.10, "drop": 0.5, "rest": 0.0, "discipline": 1.0},
]


## Habileté d'un bot (0 à 1) : un tirage décalé par le curseur (0 à 100).
static func skill(draw: float, slider: int) -> float:
	return clampf(draw + (slider - 50) / 50.0, 0.0, 1.0)


## Un niveau, ou un mélange de deux voisins (1,5 : entre Normal et Difficile).
static func profile(level: float) -> Dictionary:
	var low := clampi(floori(level), 0, LEVELS.size() - 1)
	var part := clampf(level - low, 0.0, 1.0)
	if part <= 0.0 or low + 1 >= LEVELS.size():
		return LEVELS[low]
	var out := LEVELS[low].duplicate()
	var high := LEVELS[low + 1]
	for key: String in out:
		if typeof(out[key]) == TYPE_VECTOR2:
			out[key] = (out[key] as Vector2).lerp(high[key], part)
		elif typeof(out[key]) != TYPE_STRING:
			out[key] = lerpf(out[key], high[key], part)
	return out
