extends RefCounted
## Les gens : sous quelles apparences vit chaque sorte d'habitant, de garde, de hors-la-loi et de
## gobelin. Une apparence ne change que l'image : mêmes forces, mêmes gestes, même butin
## (creature_catalog.gd). Le serveur les tire (assign) ; les clients reçoivent son rang, « breed »
## comme pour les races de bêtes (breeds.gd), et rien quand c'est la première.
## Mode d'emploi : docs/creatures.md. Modèles choisis par Alexandre : docs/styles.md.

const Creature := preload("res://src/creatures/creature.gd")

## Les apparences de chaque sorte, à tour de rôle sur l'île.
##   model  modèle et image, dans assets/decor (tools/blender/graver.gd, FOLK)
##   clan   seulement dans une bande de ce clan ; sans clan : partout
const LOOKS := {
	"castle_guard": [{"model": "garde_braises"}],
	"convoy_guard": [{"model": "garde_routier"}],
	"lord": [{"model": "seigneur_noir"}],
	"bandit": [{"model": "bandit_embusque"}, {"model": "bandit_gibet"}],
	"bandit_chief": [{"model": "chef_ronce"}, {"model": "chef_suaire"}],
	"wrecker": [{"model": "naufrageur_feux"}, {"model": "naufrageur_cloche"}, {"model": "naufrageur_requins"}],
	"wreck_master": [{"model": "maitre_baudroie"}, {"model": "maitre_baleinier"}],
	# Un clan par terrier : les pilleurs de cuisine du roi Casserole, ou les champignons de la vieille Amanite.
	"goblin": [{"model": "gobelin_houppe", "clan": "casserole"}, {"model": "gobelin_couteaux", "clan": "casserole"},
			{"model": "gobelin_champignons", "clan": "amanite"}],
	"goblin_archer": [{"model": "gobelin_fourchettes"}],
	"goblin_chief": [{"model": "roi_casserole", "clan": "casserole"}, {"model": "vieille_amanite", "clan": "amanite"}],
}


## Les apparences de cette sorte ; [] pour qui n'en a pas (bêtes, boss).
static func of(kind: String) -> Array:
	return LOOKS.get(kind, [])


## L'apparence de ce rang, la première si le rang est inconnu (serveur plus récent) ; {} sans apparence.
static func entry(kind: String, breed: int) -> Dictionary:
	var all := of(kind)
	return {} if all.is_empty() else all[breed if breed >= 0 and breed < all.size() else 0]


## Le rang d'une personne venue seule, en cours de partie (convoi, entraînement).
static func any(kind: String, number: int) -> int:
	return posmod(number, maxi(of(kind).size(), 1))


## Donne son apparence à chaque personne d'une partie. Une bande (« group ») a un seul clan ; les
## clans se partagent les bandes et les apparences se suivent, pour qu'on les voie toutes.
static func assign(people: Array[Creature], rng: RandomNumberGenerator) -> void:
	var names := clans()
	var turn := rng.randi_range(0, names.size() - 1)
	var bands := {} # bande -> son clan
	for c in people:
		if of(c.kind).any(func(line: Dictionary) -> bool: return line.has("clan")) and not bands.has(c.group):
			bands[c.group] = names[(turn + bands.size()) % names.size()]
	for kind: String in LOOKS:
		var first := rng.randi_range(0, of(kind).size() - 1)
		var seen := {} # clan -> personnes déjà servies
		for c in people:
			if c.kind != kind:
				continue
			var clan: String = bands.get(c.group, "")
			var free := worn(kind, clan)
			c.breed = free[(first + int(seen.get(clan, 0))) % free.size()]
			seen[clan] = int(seen.get(clan, 0)) + 1


## Les rangs que porte cette sorte dans une bande de ce clan ; tous si le clan n'a rien pour elle.
static func worn(kind: String, clan: String) -> Array[int]:
	var out: Array[int] = []
	var all: Array[int] = []
	for breed: int in of(kind).size():
		all.append(breed)
		if of(kind)[breed].get("clan", clan) == clan:
			out.append(breed)
	return all if out.is_empty() else out


## Les clans, dans l'ordre de LOOKS.
static func clans() -> Array[String]:
	var out: Array[String] = []
	for kind: String in LOOKS:
		for line: Dictionary in of(kind):
			if line.has("clan") and not line.clan in out:
				out.append(line.clan)
	return out
