extends RefCounted
## Troc avec les marchands, sans monnaie : un objet contre un autre. Tout se règle ici ;
## un habitant devient marchand quand sa ligne du catalogue nomme un étal (`stall`).

const Language := preload("res://src/text/language.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Stats := preload("res://src/game/stats.gd")

const REACH := 3.5            ## distance où l'on peut échanger
const PATIENCE := 4.0         ## secondes pendant lesquelles le marchand attend son client
const DEALS := 4              ## échanges proposés au plus par marchand (touches 1 à 4)

## Étals : chaque marchand tire DEALS lignes du sien. give : ce qu'il demande ; get : ce qu'il
## donne ; [sorte d'objet, objet, quantité] comme le butin, et l'arme "" est celle qu'on tient.
## times : nombre de fois où l'échange est possible.
const STALLS := {
	"pedlar": [
		{"give": ["food", "", 2], "get": ["bandage", "", 1], "times": 3},
		{"give": ["bandage", "", 1], "get": ["arrows", "", 10], "times": 3},
		{"give": ["arrows", "", 10], "get": ["food", "", 2], "times": 3},
		{"give": ["bandage", "", 2], "get": ["shield", "", 1], "times": 1},
		{"give": ["food", "", 3], "get": ["armor", "", 1], "times": 1},
		{"give": ["weapon", "", 1], "get": ["bandage", "", 3], "times": 1},
	],
	"merchant": [
		{"give": ["bandage", "", 3], "get": ["potion", "", 1], "times": 2},
		{"give": ["food", "", 4], "get": ["potion", "", 1], "times": 2},
		{"give": ["potion", "", 1], "get": ["armor", "", 3], "times": 1},
		{"give": ["bandage", "", 4], "get": ["shield", "", 2], "times": 1},
		{"give": ["weapon", "", 1], "get": ["armor", "", 2], "times": 1},
		{"give": ["arrows", "", 20], "get": ["bandage", "", 3], "times": 2},
		{"give": ["weapon", "", 1], "get": ["weapon", "crossbow", 10], "times": 1},
	],
}


## Tirage de l'étal d'un marchand.
static func stock(kind: String, rng: RandomNumberGenerator) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var lines: Array = STALLS.get(Catalog.KINDS[kind].get("stall", ""), []).duplicate()
	while out.size() < DEALS and not lines.is_empty():
		var line: Dictionary = lines.pop_at(rng.randi_range(0, lines.size() - 1))
		out.append({"give": line.give, "get": line.get, "left": line.times})
	return out


## Ce qu'un combattant possède, sous la forme de l'état « me » du client.
static func belongings(f: Fighter) -> Dictionary:
	return {"weapons": f.weapons, "slot": f.active_slot, "armor": f.armor, "shield": f.shield,
			"arrows": f.arrows, "supplies": f.supplies}


## Pourquoi cet échange est impossible ("" s'il est possible).
static func problem(deal: Dictionary, me: Dictionary) -> String:
	if deal.left <= 0:
		return Language.t("épuisé")
	var give: Array = deal.give
	var supplies: Dictionary = me.supplies.duplicate()
	var arrows: int = me.arrows
	match give[0]:
		"weapon":
			if me.weapons[me.slot] == "" or Rules.is_instrument(me.weapons[me.slot]):
				return Language.t("il faut une arme en main")
			if me.weapons[me.slot] == deal.get[1]:
				return Language.t("vous l'avez déjà")
		"arrows":
			arrows -= int(give[2])
			if arrows < 0:
				return Language.t("pas assez de flèches")
		_:
			supplies[give[0]] = int(supplies.get(give[0], 0)) - int(give[2])
			if supplies[give[0]] < 0:
				return Language.t("il vous en manque %d") % -supplies[give[0]]
	var kind: String = deal.get[0]
	if Rules.CONSUMABLES.has(kind):
		return "" if Rules.bag_room(supplies, kind) >= int(deal.get[2]) else Language.t("sac plein")
	return "" if Rules.wants({"kind": kind, "item": deal.get[1], "amount": deal.get[2]},
			me.armor, supplies, arrows, me.shield) else Language.t("vous avez déjà aussi bien")


## « Bandage × 2 », dans la langue du joueur.
static func label(thing: Array) -> String:
	match thing[0]:
		"weapon":
			if thing[1] == "":
				return Language.t("l'arme en main")
			return Language.t(Rules.WEAPONS[thing[1]].name) + (Language.t(" (+%d flèches)") % thing[2] if thing[2] > 0 else "")
		"armor":
			return Language.t("Armure niveau %d") % thing[2]
		"shield":
			return Language.t(Rules.SHIELD_NAMES[thing[2]])
		"arrows":
			return Language.t("Flèches × %d") % thing[2]
	return "%s × %d" % [Language.t(Rules.CONSUMABLES[thing[0]].name), thing[2]]


# --- Serveur (sim : MatchSim) ------------------------------------------------

## Le marchand prêt à traiter avec ce combattant, ou null.
static func partner(sim: RefCounted, f: Fighter) -> Fighter:
	if f.mount != null or f.wanted or not f.alive:
		return null
	var found: Fighter = null
	var best := REACH
	for c in sim.population.near(f.pos, REACH):
		var gap := Vector2(c.pos.x - f.pos.x, c.pos.z - f.pos.z).length()
		if not c.deals.is_empty() and gap <= best and sim.time >= c.fear_until and c.duty == "" \
				and not c.asleep \
				and sim.ground.line_clear(c.pos + Vector3.UP * sim.CHEST, f.pos + Vector3.UP * sim.CHEST):
			best = gap
			found = c
	return found


## Ce que voit le joueur : {} loin de tout marchand.
static func offer(sim: RefCounted, f: Fighter) -> Dictionary:
	var merchant := partner(sim, f)
	return {} if merchant == null else {"id": merchant.id, "kind": merchant.kind,
			"deals": merchant.deals.duplicate(true)}


## Conclut l'échange numéro `index` avec le marchand `with`, s'il est bien celui qui traite.
## Faux s'il est refusé.
static func trade(sim: RefCounted, f: Fighter, index: int, with: int) -> bool:
	var merchant := partner(sim, f)
	if merchant == null or merchant.id != with or f.busy() or index < 0 or index >= merchant.deals.size():
		return false
	var deal: Dictionary = merchant.deals[index]
	if problem(deal, belongings(f)) != "":
		return false
	deal.left -= 1
	sim.interrupt(f)
	f.draw = -1.0
	var give: Array = deal.give
	match give[0]:
		"weapon":
			f.weapons[f.active_slot] = ""
		"arrows":
			f.arrows -= int(give[2])
		_:
			f.supplies[give[0]] -= int(give[2])
	# L'objet passe par le ramassage ordinaire : mêmes places, même remplacement.
	sim.take(f, sim.add_loot(deal.get[0], deal.get[1], deal.get[2], f.pos))
	Stats.add(f, "picked", -1.0) # reçu en échange, pas ramassé
	merchant.rest_until = sim.time + PATIENCE
	sim.events.append({"t": "traded", "id": f.id, "with": merchant.id})
	return true
