extends RefCounted
## Les races : sous quelles apparences vit chaque bête, et où. Une race ne change que l'image :
## mêmes forces, mêmes gestes, même butin (creature_catalog.gd). Le serveur les tire (assign) ;
## les clients reçoivent le rang de la race, « breed », et rien quand c'est la première.
## Mode d'emploi : docs/creatures.md. Modèles choisis par Alexandre : docs/styles.md.

const Creature := preload("res://src/creatures/creature.gd")

## Les races de chaque bête, la plus courante d'abord.
##   model  modèle et image, dans assets/decor (tools/blender/graver.gd)
##   boss   seulement sur une île où ce boss a son repaire, et dans les bandes les plus proches de lui
##   share  avec « boss » : part des bêtes ; au moins un territoire, jamais tous
const BREEDS := {
	"rabbit": [{"model": "lapin_garenne"}],
	"fox": [{"model": "renard_bruyeres"}],
	"deer": [{"model": "cerf_futaies"}],
	"boar": [{"model": "sanglier_solitaire"}],
	"wolf": [{"model": "loup_gris"}, {"model": "loup_enchaine"}],
	# Les pierres du second portent les mêmes runes que le sorcier des pierres.
	"bear": [{"model": "ours_balafre"}, {"model": "ours_pierres", "boss": "sorcerer", "share": 0.3}],
	"bat": [{"model": "chauve_rousse"}, {"model": "chauve_vampire"}, {"model": "chauve_veilleuse"}],
	"spider": [{"model": "araignee_roches"}, {"model": "araignee_verre"}],
	"brood_spider": [{"model": "mere_oeufs"}, {"model": "mere_voilee"}, {"model": "mere_champignons"}],
	"pony": [{"model": "poney_colporteur"}, {"model": "poney_mine"}],
	"horse": [{"model": "cheval_labours"}, {"model": "cheval_raid"}],
	"courser": [{"model": "coursier_jarl"}, {"model": "coursier_cimes"}],
	"warhorse": [{"model": "destrier_braise"}, {"model": "destrier_parade"}],
}
## Deux races d'une même bête ne vivent jamais côte à côte : les bandes à moins de tant de fois
## leur laisse (« leash » du catalogue) l'une de l'autre sont de la même race. 0 : les bandes se
## mêlent, seule une même bande garde sa race. Sans entrée : MIX.
const APART := {"bear": 1.2, "pony": 0.0, "horse": 0.0, "courser": 0.0, "warhorse": 0.0}
const MIX := 2.3


## Les races de cette bête ; [] pour qui n'en a pas (habitants, boss).
static func of(kind: String) -> Array:
	return BREEDS.get(kind, [])


## La race de ce rang, la première si le rang est inconnu (serveur plus récent) ; {} sans race.
static func entry(kind: String, breed: int) -> Dictionary:
	var all := of(kind)
	return {} if all.is_empty() else all[breed if breed >= 0 and breed < all.size() else 0]


## La bête dont ce modèle est une race ; "" sinon.
static func kind_of(model: String) -> String:
	for kind: String in BREEDS:
		if (BREEDS[kind] as Array).any(func(breed: Dictionary) -> bool: return breed.model == model):
			return kind
	return ""


## Donne sa race à chaque bête d'une partie. homes : boss présents -> place de leur repaire.
static func assign(beasts: Array[Creature], homes: Dictionary, rng: RandomNumberGenerator) -> void:
	for kind: String in BREEDS:
		var lands := territories(kind, beasts.filter(func(c: Creature) -> bool: return c.kind == kind))
		var free: Array[int] = [] # races de partout
		for breed: int in of(kind).size():
			var line: Dictionary = of(kind)[breed]
			if not line.has("boss"):
				free.append(breed)
			elif homes.has(line.boss) and not lands.is_empty():
				var lair: Vector2 = homes[line.boss]
				lands.sort_custom(func(a: Array, b: Array) -> bool: return _gap(a, lair) < _gap(b, lair))
				var left := roundi(lands.reduce(func(sum: int, land: Array) -> int: return sum + land.size(), 0) * float(line.share))
				while true:
					left -= lands[0].size()
					_dye(lands.pop_front(), breed)
					if lands.size() <= 1 or lands[0].size() > left:
						break
		# À tour de rôle : sur une île à plusieurs territoires, on voit toutes les races.
		var first := rng.randi_range(0, free.size() - 1)
		for k in lands.size():
			_dye(lands[k], free[(first + k) % free.size()])


## Les bêtes d'une sorte, groupées par territoire : les bandes qui peuvent se croiser ensemble.
static func territories(kind: String, beasts: Array) -> Array[Array]:
	var lands: Array[Array] = []
	for c: Creature in beasts:
		var reach := float(APART.get(kind, MIX)) * float(c.stats.leash)
		var joined: Array = [c]
		var others: Array[Array] = []
		for land: Array in lands:
			if land.any(func(o: Creature) -> bool: return o.group == c.group or o.home.distance_to(c.home) < reach):
				joined = land + joined
			else:
				others.append(land)
		others.append(joined)
		lands = others
	return lands


static func _gap(land: Array, to: Vector2) -> float:
	return land.map(func(c: Creature) -> float: return c.home.distance_to(to)).min()


static func _dye(land: Array, breed: int) -> void:
	for c: Creature in land:
		c.breed = breed
