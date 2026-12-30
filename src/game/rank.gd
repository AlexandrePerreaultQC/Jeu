extends RefCounted
## Rangs et cote (Elo) : données, calcul et petit fichier local. Aucun nœud.
## Un rang de plus = une entrée de RANKS. La force des bots suit la cote : BOT_LEVELS.
## La cote est gardée sur l'ordinateur du joueur : elle ne protège de la triche que ce qu'un
## fichier local peut protéger, et ne change que la force des bots.

const LocalFile := preload("res://src/game/local_file.gd")
const Language := preload("res://src/text/language.gd")

const PATH := "user://cote.json"
const MAX_BYTES := 256
const START := 1000
const FLOOR := 800
const CEILING := 2400
const K := 60.0              ## gain au plus : K / 2 pour la victoire, autant de perte au dernier
const KILL_POINTS := 3
const KILLS_COUNTED := 5
const UNRANKED := 0.8        ## hors classement, les bots jouent à cette part de la cote

## Du plus bas au plus haut ; from : cote d'entrée.
const RANKS: Array[Dictionary] = [
	{"name": "Recrue", "from": 0},
	{"name": "Milicien", "from": 950},
	{"name": "Soldat", "from": 1100},
	{"name": "Chevalier", "from": 1300},
	{"name": "Champion", "from": 1500},
	{"name": "Seigneur", "from": 1700},
]
## Cote -> niveau des bots (bot_levels.gd : 0 Facile, 1 Normal, 2 Difficile), entre deux
## points on mélange.
const BOT_LEVELS: Array[Vector2] = [Vector2(800, 0.0), Vector2(1200, 1.0), Vector2(1800, 2.0)]


static func name_of(elo: int) -> String:
	var out: String = RANKS[0].name
	for rank in RANKS:
		if elo >= int(rank.from):
			out = rank.name
	return out


## « Cote 1000 · Milicien ».
static func line(elo: int) -> String:
	return Language.t("Cote %d · %s") % [elo, Language.t(name_of(elo))]


## place : 1 = premier ; teams : nombre d'équipes (ou de joueurs en solo).
static func change(place: int, teams: int, kills: int) -> int:
	var score := 1.0 - float(place - 1) / maxf(teams - 1.0, 1.0)
	return roundi(K * (clampf(score, 0.0, 1.0) - 0.5)) + mini(kills, KILLS_COUNTED) * KILL_POINTS


static func after(elo: int, place: int, teams: int, kills: int) -> int:
	return clampi(elo + change(place, teams, kills), FLOOR, CEILING)


## Niveau des bots d'une partie, d'après les cotes déclarées par les joueurs (moyenne).
## Aucune cote : Normal.
static func bot_level(elos: Array, ranked: bool) -> float:
	if elos.is_empty():
		return 1.0
	var mean := 0.0
	for elo: int in elos:
		mean += elo
	mean /= elos.size()
	if not ranked:
		mean = maxf(mean * UNRANKED, FLOOR)
	if mean <= BOT_LEVELS[0].x:
		return BOT_LEVELS[0].y
	for i in range(1, BOT_LEVELS.size()):
		if mean <= BOT_LEVELS[i].x:
			return remap(mean, BOT_LEVELS[i - 1].x, BOT_LEVELS[i].x, BOT_LEVELS[i - 1].y,
					BOT_LEVELS[i].y)
	return BOT_LEVELS[-1].y


## Fichier absent ou abîmé : la cote de départ.
static func load_elo(path := PATH) -> int:
	var value: Variant = LocalFile.read(path, MAX_BYTES).get("elo")
	if (typeof(value) != TYPE_INT and typeof(value) != TYPE_FLOAT) or is_nan(value):
		return START
	return clampi(int(value), FLOOR, CEILING)


static func save_elo(elo: int, path := PATH) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file != null:
		file.store_string(JSON.stringify({"elo": elo}))
