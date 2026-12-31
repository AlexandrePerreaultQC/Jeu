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
## boss, all_bosses : à la place de « of », les succès des boss (beat_boss).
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
	# Les départs à débloquer (departures.gd, « unlock ») : accomplir le défi ouvre le choix.
	"start_spear": {"title": "Départ : lance", "text": "Abattre {goal} bêtes, toutes parties ensemble.",
			"of": "beasts", "goal": 10, "total": true},
	"start_axe": {"title": "Départ : hache",
			"text": "Éliminer {goal} adversaires, toutes parties ensemble.",
			"of": "kills", "goal": 5, "total": true},
	"start_bow": {"title": "Départ : arc",
			"text": "Éliminer {goal} adversaires à l'arc, toutes parties ensemble.",
			"of": "bow_kills", "goal": 10, "total": true},
	"start_bandages": {"title": "Départ : bandages",
			"text": "Ouvrir {goal} coffres, toutes parties ensemble.",
			"of": "chests", "goal": 15, "total": true},
	"start_boots": {"title": "Départ : bottes",
			"text": "Parcourir {goal} à pied, toutes parties ensemble.",
			"of": "on_foot", "goal": 10000, "total": true},
	"start_spyglass": {"title": "Départ : longue-vue",
			"text": "Finir {goal} fois dans les 10 premiers.",
			"of": "top_ten", "goal": 3, "total": true},
	"start_lute": {"title": "Départ : luth", "text": "Terminer {goal} parties.",
			"of": "games", "goal": 5, "total": true},
	"start_random": {"title": "Départ : coffre au hasard", "text": "Terminer {goal} parties.",
			"of": "games", "goal": 10, "total": true},
	# Un succès par boss (« boss » : sa clé dans creature_catalog.gd), accompli dès qu'il
	# tombe (beat_boss), puis celui qui les réunit, à garder après eux.
	"boss_troll": {"title": "Troll des cavernes", "text": "Abattre le troll des cavernes.",
			"boss": "troll", "goal": 1},
	"boss_troll_epaves": {"title": "Troll des épaves", "text": "Abattre le troll des épaves.",
			"boss": "troll_epaves", "goal": 1},
	"boss_troll_clochers": {"title": "Troll des clochers", "text": "Abattre le troll des clochers.",
			"boss": "troll_clochers", "goal": 1},
	"boss_sorcerer": {"title": "Porteur de menhirs", "text": "Abattre le porteur de menhirs.",
			"boss": "sorcerer", "goal": 1},
	"boss_sorcerer_raven": {"title": "Sorcier-corbeau", "text": "Abattre le sorcier-corbeau.",
			"boss": "sorcerer_raven", "goal": 1},
	"boss_cursed_knight": {"title": "Le Gisant", "text": "Abattre le Gisant.",
			"boss": "cursed_knight", "goal": 1},
	"boss_knight_thorns": {"title": "Chevalier aux ronces", "text": "Abattre le chevalier aux ronces.",
			"boss": "knight_thorns", "goal": 1},
	"boss_knight_swords": {"title": "Les neuf épées", "text": "Abattre l'armure aux neuf épées.",
			"boss": "knight_swords", "goal": 1},
	"boss_magma_golem": {"title": "Idole d'obsidienne", "text": "Abattre l'idole d'obsidienne.",
			"boss": "magma_golem", "goal": 1},
	"boss_mist_dragon": {"title": "Vieux Roi des glaces", "text": "Abattre le Vieux Roi des glaces.",
			"boss": "mist_dragon", "goal": 1},
	"boss_aurora_dragon": {"title": "Dragon des aurores", "text": "Abattre le Dragon des aurores.",
			"boss": "aurora_dragon", "goal": 1},
	"boss_hill_dragon": {"title": "Dormeur sous la colline", "text": "Abattre le Dormeur sous la colline.",
			"boss": "hill_dragon", "goal": 1},
	"boss_lord": {"title": "Seigneur du château", "text": "Abattre le seigneur du château.",
			"boss": "lord", "goal": 1},
	"all_bosses": {"title": "Fléau des géants", "text": "Abattre les {goal} boss du jeu, toutes parties ensemble.",
			"all_bosses": true, "goal": 13, "total": true},
}


## Ce qu'une partie finie apporte : ses statistiques, ses compteurs et son issue.
static func result(stats: Dictionary, feats: Dictionary, rank: int, won: bool,
		crowned: bool, teams := 50) -> Dictionary:
	var out := stats.duplicate()
	out.merge(feats, true)
	out.merge({"rank": rank, "won": int(won), "crown_won": int(won and crowned), "games": 1,
			# Peu d'équipes : les 10 premiers ne doivent pas être tout le monde.
			"top_ten": int(rank >= 1 and rank <= 10 and rank * 2 <= teams)}, true)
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
		# Sans « of » : un succès de boss, compté à part.
		if (c.has("mode") and c.mode != mode) or not game.has(c.get("of", "")):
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


## Mon équipe vient d'abattre ce boss. Comme update : rend {state, done}.
static func beat_boss(state: Dictionary, kind: String) -> Dictionary:
	var progress: Dictionary = state.get("progress", {}).duplicate()
	var done: Dictionary = state.get("done", {}).duplicate()
	var news: Array[String] = []
	var beaten := 0
	for key: String in LIST:
		var c: Dictionary = LIST[key]
		if c.get("boss", "") == kind:
			progress[key] = 1.0
			if not done.has(key):
				done[key] = true
				news.append(key)
		beaten += int(c.has("boss") and done.has(key))
	for key: String in LIST:
		if LIST[key].get("all_bosses", false):
			progress[key] = float(beaten)
			if not done.has(key) and beaten >= LIST[key].goal:
				done[key] = true
				news.append(key)
	return {"state": {"progress": progress, "done": done}, "done": news}


## La valeur écrite comme à l'écran de fin.
static func _text_of(of: String, value: float) -> String:
	return Stats.text(of, value) if Stats.STATS.get(of, {}).has("format") else str(floori(value))


static func description(key: String) -> String:
	var c: Dictionary = LIST[key]
	return Language.t(c.text).replace("{goal}", _text_of(c.get("of", ""), c.goal))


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
	var of: String = c.get("of", "")
	var line := "%s / %s" % [_text_of(of, value), _text_of(of, c.goal)]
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
