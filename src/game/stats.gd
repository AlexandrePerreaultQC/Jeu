extends RefCounted
## Statistiques d'un combattant sur une partie, comptées par le serveur (docs/apres-mort.md).
## Ajouter une statistique : une ligne dans STATS, puis l'endroit où elle est comptée. Si un
## événement de la partie suffit (« event »), la ligne est tout ce qu'il faut.
## Aucun nœud.

const Fighter := preload("res://src/game/fighter.gd")
const Rules := preload("res://src/game/rules.gd")
const CreatureCatalog := preload("res://src/creatures/creature_catalog.gd")

## Clé -> description, dans l'ordre d'affichage. Sans « label » : compteur interne.
## format : « int », « time » (secondes), « meters » ou « percent » (of : [réussis, essais]).
## event : type d'événement compté ; who : sa clé qui nomme le combattant ; flag : clé qui
## doit y être vraie. Sans « event », la valeur est ajoutée dans le code (voir à droite).
## match : valeurs que l'événement doit porter. beast : seulement une bête (ni habitant, ni
## boss, ni convoi).
## melee : seulement si la cause est une arme de mêlée ; place : seulement un coffre de ce
## lieu (place_catalog.gd). feat : envoyé au joueur pour ses défis (challenges.gd), même
## sans être affiché.
const STATS := {
	"survived": {"label": "Temps de survie", "format": "time"},       # MatchSim._die
	"kills": {"label": "Éliminations", "format": "int"},              # Fighter.kills
	"damage_dealt": {"label": "Dégâts infligés", "format": "int"},    # damage, ci-dessous
	"damage_taken": {"label": "Dégâts reçus", "format": "int"},       # damage, ci-dessous
	"accuracy": {"label": "Précision au tir", "format": "percent", "of": ["arrow_hits", "arrows"]},
	"headshots": {"label": "Tirs à la tête", "format": "int",
			"event": "arrow_end", "who": "by", "flag": "head"},
	"parries": {"label": "Parades", "format": "int", "event": "blocked", "who": "id", "flag": "parry"},
	"on_foot": {"label": "Distance à pied", "format": "meters"},      # MatchSim._move
	"on_horse": {"label": "Distance à cheval", "format": "meters"},   # MatchSim._move
	"chests": {"label": "Coffres ouverts", "format": "int", "event": "opened", "who": "id"},
	"picked": {"label": "Objets ramassés", "format": "int", "event": "picked", "who": "id"},
	"thefts": {"label": "Vols commis", "format": "int"},              # Population.theft
	"trades": {"label": "Échanges", "format": "int", "event": "traded", "who": "id"},
	"creatures": {"label": "Créatures abattues", "format": "int", "event": "slain", "who": "by"},
	"arrows": {"event": "arrow", "who": "by"},
	"arrow_hits": {"feat": true, "event": "arrow_end", "who": "by", "flag": "hit"},
	"melee_kills": {"feat": true, "event": "died", "who": "by", "melee": true},
	"cabin_chests": {"feat": true, "event": "opened", "who": "id", "place": "cabin"},
	"sawmill_chests": {"feat": true, "event": "opened", "who": "id", "place": "sawmill"},
	"unseen_thefts": {"feat": true},                                  # Population.theft
	"mace_kills": {"feat": true, "event": "died", "who": "by", "match": {"cause": "mace"}},
	"foxes": {"feat": true, "event": "slain", "who": "by", "match": {"kind": "fox"}},
	"hunter_chests": {"feat": true, "event": "opened", "who": "id", "place": "hunter_camp"},
	"crowns_taken": {"feat": true, "event": "crown", "who": "id"},
	"beasts": {"feat": true, "event": "slain", "who": "by", "beast": true},
	"bow_kills": {"feat": true, "event": "died", "who": "by", "match": {"cause": "bow"}},
}


static func add(f: Fighter, key: String, amount := 1.0) -> void:
	f.tally[key] = float(f.tally.get(key, 0.0)) + amount


## Dégâts réellement perdus par « target » (by : 0 pour la brume). sim : MatchSim.
static func damage(sim: RefCounted, target: Fighter, by: int, amount: float) -> void:
	if target.kind == "":
		add(target, "damage_taken", amount)
	if _is_fighter(sim, by) and by != target.id:
		add(sim.fighters[by - 1], "damage_dealt", amount)


## Compte les événements d'un tic.
static func read(sim: RefCounted) -> void:
	for e: Dictionary in sim.events:
		for key: String in STATS:
			var stat: Dictionary = STATS[key]
			if stat.get("event") != e.t or (stat.has("flag") and not e.get(stat.flag, false)):
				continue
			if stat.has("match") and not _matches(e, stat.match):
				continue
			if stat.has("melee") and not _is_melee(e.get("cause", "")):
				continue
			if stat.has("place") and _chest_place(sim, e.chest) != stat.place:
				continue
			if stat.has("beast") and not _is_beast(e.get("kind", "")):
				continue
			var id: int = e.get(stat.who, 0)
			if _is_fighter(sim, id):
				add(sim.fighters[id - 1], key)


static func _is_beast(kind: String) -> bool:
	var spec: Dictionary = CreatureCatalog.KINDS.get(kind, {})
	return not spec.is_empty() and not (spec.has("resident") or spec.has("boss") or spec.has("convoy"))


static func _matches(e: Dictionary, wanted: Dictionary) -> bool:
	for key: String in wanted:
		if e.get(key) != wanted[key]:
			return false
	return true


static func _is_fighter(sim: RefCounted, id: int) -> bool:
	return id >= 1 and id <= sim.fighters.size()


## Une arme de main, ou la plaie qu'elle a laissée (« melee » dans Rules.ATTACKS).
static func _is_melee(cause: String) -> bool:
	if Rules.WEAPONS.has(cause):
		return float(Rules.WEAPONS[cause].speed) == 0.0
	return Rules.cause(cause).get("melee", false)


## La sorte de lieu isolé où se trouve ce coffre, "" dans un village.
static func _chest_place(sim: RefCounted, chest: int) -> String:
	var home: int = sim.chests.list[chest].home
	if home < 0: # coffre de plage : dehors
		return ""
	var building: int = sim.ground.homes.list[home].index
	for place: Dictionary in sim.data.places:
		if place.building == building:
			return place.kind
	return ""


## Les compteurs qui servent aux défis : clé -> nombre.
static func feats(f: Fighter) -> Dictionary:
	var out := {}
	for key: String in STATS:
		if STATS[key].get("feat", false):
			out[key] = float(f.tally.get(key, 0.0))
	return out


## Les statistiques affichées d'un combattant : clé -> nombre (-1 : sans objet).
static func report(sim: RefCounted, f: Fighter) -> Dictionary:
	var out := {}
	for key: String in shown():
		var stat: Dictionary = STATS[key]
		var value := float(f.tally.get(key, 0.0))
		if key == "kills":
			value = f.kills
		elif key == "survived" and f.alive:
			value = sim.time
		elif stat.has("of"):
			var tries := float(f.tally.get(stat.of[1], 0.0))
			value = -1.0 if tries <= 0.0 else float(f.tally.get(stat.of[0], 0.0)) / tries
		out[key] = value
	return out


## Clés affichées, dans l'ordre.
static func shown() -> Array:
	return STATS.keys().filter(func(key: String) -> bool: return STATS[key].has("label"))


## La valeur telle qu'on l'écrit à l'écran.
static func text(key: String, value: float) -> String:
	match STATS[key].format:
		"time":
			var s := floori(value)
			@warning_ignore("integer_division")
			return "%d:%02d" % [s / 60, s % 60]
		"meters":
			return "%d m" % roundi(value)
		"percent":
			return "—" if value < 0.0 else "%d %%" % roundi(value * 100.0)
	return str(roundi(value))
