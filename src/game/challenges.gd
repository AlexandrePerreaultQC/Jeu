extends RefCounted
## Défis : une liste à accomplir, sans classement ni récompense en jeu (docs/defis.md).
## Ajouter un défi = une ligne dans LIST. Il n'y a du code à écrire que pour une donnée
## que personne ne compte encore (voir stats.gd). Aucun nœud.

const Language := preload("res://src/text/language.gd")
const Stats := preload("res://src/game/stats.gd")
const LocalFile := preload("res://src/game/local_file.gd")

const PATH := "user://challenges.json"
const VERSION := 1
const MAX_BYTES := 16384

## Clé -> description, dans l'ordre d'affichage.
## text : « {goal} » est remplacé par le but, écrit comme la statistique.
## of : une statistique (stats.gd) ou une donnée du résultat : rank, won, crown_won.
## goal : valeur à atteindre ; at_most : il faut au contraire descendre jusqu'à elle.
## total : on additionne les parties, sinon il faut y arriver en une seule.
## mode : seulement les parties de ce mode (Rules.MODES).
const LIST := {
	"endure": {"title": "Tenir bon", "text": "Rester en vie {goal} au chrono dans une partie.",
			"of": "survived", "goal": 600},
	"final_ten": {"title": "Le dernier carré", "text": "Finir une partie dans les {goal} premiers.",
			"of": "rank", "goal": 10, "at_most": true},
	"victory": {"title": "Dernier debout", "text": "Gagner une partie.", "of": "won", "goal": 1},
	"hand_to_hand": {"title": "Au corps à corps",
			"text": "Éliminer {goal} adversaires en mêlée dans une partie.",
			"of": "melee_kills", "goal": 3},
	"seasoned_blade": {"title": "Lame éprouvée",
			"text": "Éliminer {goal} adversaires en mêlée, toutes parties ensemble.",
			"of": "melee_kills", "goal": 25, "total": true},
	"wall": {"title": "Rien ne passe", "text": "Réussir {goal} parades dans une partie.",
			"of": "parries", "goal": 5},
	"hawk_eye": {"title": "Œil de faucon",
			"text": "Toucher {goal} fois à la tête avec des flèches dans une partie.",
			"of": "headshots", "goal": 3},
	"long_ride": {"title": "Longue chevauchée",
			"text": "Parcourir {goal} à cheval, toutes parties ensemble.",
			"of": "on_horse", "goal": 10000, "total": true},
	"rummager": {"title": "Fouineur", "text": "Ouvrir {goal} coffres dans une partie.",
			"of": "chests", "goal": 8},
	"cabins": {"title": "Portes abandonnées",
			"text": "Ouvrir {goal} coffres de chalets, toutes parties ensemble.",
			"of": "cabin_chests", "goal": 5, "total": true},
	"sawdust": {"title": "Odeur de sciure",
			"text": "Ouvrir {goal} coffres de scieries, toutes parties ensemble.",
			"of": "sawmill_chests", "goal": 3, "total": true},
	"shadow": {"title": "Ni vu ni connu",
			"text": "Voler {goal} fois dans une partie sans qu'aucun habitant ne vous voie.",
			"of": "unseen_thefts", "goal": 3},
	"good_customer": {"title": "Bon client",
			"text": "Conclure {goal} échanges avec des marchands, toutes parties ensemble.",
			"of": "trades", "goal": 10, "total": true},
	"brothers": {"title": "Frères d'armes", "text": "En duo, finir dans les {goal} premières équipes.",
			"of": "rank", "goal": 3, "at_most": true, "mode": "duo"},
	"mace_blow": {"title": "Coup de masse", "text": "Éliminer {goal} adversaire à la masse d'armes.",
			"of": "mace_kills", "goal": 1},
	"fox_hunt": {"title": "Fin renard", "text": "Abattre {goal} renards, toutes parties ensemble.",
			"of": "foxes", "goal": 5, "total": true},
	"trapper": {"title": "Sur la piste",
			"text": "Ouvrir {goal} coffres de bivouacs de chasseur, toutes parties ensemble.",
			"of": "hunter_chests", "goal": 3, "total": true},
	"usurper": {"title": "Nouvelle tête", "text": "Prendre la couronne en éliminant son porteur.",
			"of": "crowns_taken", "goal": 1},
	"reign": {"title": "Long règne", "text": "Gagner une partie la couronne sur la tête.",
			"of": "crown_won", "goal": 1},
}


## Ce qu'une partie finie apporte : ses statistiques, ses compteurs et son issue.
static func result(stats: Dictionary, feats: Dictionary, rank: int, won: bool,
		crowned: bool) -> Dictionary:
	var out := stats.duplicate()
	out.merge(feats, true)
	out.merge({"rank": rank, "won": int(won), "crown_won": int(won and crowned)}, true)
	return out


static func empty() -> Dictionary:
	return {"progress": {}, "done": {}}


static func is_done(state: Dictionary, key: String) -> bool:
	return state.get("done", {}).has(key)


## Ajoute une partie finie. state : {progress : clé -> total ou meilleure partie, done :
## clé -> vrai}. Rend {state, done : clés des défis accomplis à l'instant}.
static func update(state: Dictionary, mode: String, game: Dictionary) -> Dictionary:
	var progress: Dictionary = state.get("progress", {}).duplicate()
	var done: Dictionary = state.get("done", {}).duplicate()
	var news: Array[String] = []
	for key: String in LIST:
		var c: Dictionary = LIST[key]
		if (c.has("mode") and c.mode != mode) or not game.has(c.of):
			continue
		var value := float(game[c.of])
		var at_most: bool = c.get("at_most", false)
		if at_most and value <= 0.0: # pas de rang
			continue
		if c.get("total", false):
			value = float(progress.get(key, 0.0)) + value
		elif progress.has(key):
			value = minf(value, progress[key]) if at_most else maxf(value, progress[key])
		progress[key] = value
		if not done.has(key) and (value <= c.goal if at_most else value >= c.goal):
			done[key] = true
			news.append(key)
	return {"state": {"progress": progress, "done": done}, "done": news}


## La valeur écrite comme à l'écran de fin.
static func _text_of(of: String, value: float) -> String:
	return Stats.text(of, value) if Stats.STATS.get(of, {}).has("format") else str(floori(value))


static func description(key: String) -> String:
	var c: Dictionary = LIST[key]
	return Language.t(c.text).replace("{goal}", _text_of(c.of, c.goal))


## « 3 / 5 » pour un total, « Meilleure partie : 2 / 3 » sinon ; "" s'il n'y a rien à dire.
static func progress_text(state: Dictionary, key: String) -> String:
	var c: Dictionary = LIST[key]
	var value := float(state.get("progress", {}).get(key, 0.0))
	if is_done(state, key):
		return Language.t("Accompli")
	if c.get("at_most", false):
		return "" if value <= 0.0 else Language.t("Meilleur rang : %d") % int(value)
	if c.goal <= 1:
		return ""
	var line := "%s / %s" % [_text_of(c.of, value), _text_of(c.of, c.goal)]
	return line if c.get("total", false) else Language.t("Meilleure partie : ") + line


## Fichier absent ou abîmé : on repart de rien. D'une autre version : on garde ce que l'on
## reconnaît (défis connus, nombres positifs).
static func load_state(path := PATH) -> Dictionary:
	var data := LocalFile.read(path, MAX_BYTES)
	var out := empty()
	var progress: Variant = data.get("progress")
	if typeof(progress) == TYPE_DICTIONARY:
		for key: Variant in progress:
			# Un rang sous 1 n'existe pas : il accomplirait le défi tout seul.
			if LIST.has(key) and LocalFile.is_count(progress[key]) \
					and (progress[key] >= 1 or not LIST[key].get("at_most", false)):
				out.progress[key] = float(progress[key])
	var done: Variant = data.get("done")
	if typeof(done) == TYPE_ARRAY:
		for key: Variant in done:
			if typeof(key) == TYPE_STRING and LIST.has(key):
				out.done[key] = true
	return out


static func save_state(state: Dictionary, path := PATH) -> void:
	LocalFile.write(path, {"version": VERSION, "progress": state.progress,
			"done": state.done.keys()})
