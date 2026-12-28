extends RefCounted
## Les gens : sous quelles apparences vit chaque sorte d'habitant, de garde, de hors-la-loi et de
## gobelin. Une apparence ne change que l'image : mêmes forces, mêmes gestes, même butin
## (creature_catalog.gd). Le serveur les tire (assign) ; les clients reçoivent son rang, « breed »
## comme pour les races de bêtes (breeds.gd), et rien quand c'est la première.
## Mode d'emploi : docs/creatures.md. Modèles choisis par Alexandre : docs/styles.md.

const Creature := preload("res://src/creatures/creature.gd")

## Les apparences de chaque sorte, à tour de rôle sur l'île.
##   model   modèle et image, dans assets/decor (tools/blender/graver.gd, FOLK)
##   clan    seulement dans une bande de ce clan ; sans clan : partout
##   weapon  seulement pour qui porte cette arme de rules.gd ; sans elle : toutes
##   feminine    une femme : prénom, voix et métier au féminin (dialogue/characters.gd)
##   instrument  ce que joue un musicien
const LOOKS := {
	"pauper": [{"model": "pauvre_pecheur"}, {"model": "pauvre_fagots", "feminine": true}, {"model": "pauvre_veteran"}],
	# Un seul par taverne (home_catalog.gd, « crew ») : à tour de rôle, donc un instrument par ville.
	"musician": [{"model": "musicien_vielle", "instrument": "vielle"}, {"model": "musicien_harpe", "feminine": true, "instrument": "harpe"},
			{"model": "musicien_luth", "instrument": "luth"}],
	"patron": [{"model": "habitue_bucheron"}, {"model": "habitue_tricheuse", "feminine": true}, {"model": "habitue_pipe"}],
	"farmer": [{"model": "fermier_semeur"}],
	"villager": [{"model": "artisan_pierre"}, {"model": "artisan_souliers"}],
	"burgher": [{"model": "bourgeois_notaire"}, {"model": "bourgeois_armatrice", "feminine": true}, {"model": "bourgeois_elegant"}],
	"pedlar": [{"model": "colporteur_oiseleur"}, {"model": "colporteur_herboriste"}],
	"merchant": [{"model": "marchand_epices"}, {"model": "marchand_fourrures"}, {"model": "marchand_soies", "feminine": true}],
	"militia": [{"model": "milicien_sergent", "weapon": "spear"}, {"model": "milicien_recrue"}],
	"soldier": [{"model": "soldat_sentinelle", "weapon": "sword"}, {"model": "soldat_arbaletrier", "weapon": "crossbow"}],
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


## Donne son apparence à chaque personne d'une partie, une fois les armes données. Une bande
## (« group ») a un seul clan ; les clans se partagent les bandes et les apparences se suivent, pour
## qu'on les voie toutes.
static func assign(people: Array[Creature], rng: RandomNumberGenerator) -> void:
	var names := clans()
	var turn := rng.randi_range(0, names.size() - 1)
	var bands := {} # bande -> son clan
	for c in people:
		if of(c.kind).any(func(line: Dictionary) -> bool: return line.has("clan")) and not bands.has(c.group):
			bands[c.group] = names[(turn + bands.size()) % names.size()]
	for kind: String in LOOKS:
		var first := rng.randi_range(0, of(kind).size() - 1)
		var served := {} # apparences au choix -> personnes déjà servies
		for c in people:
			if c.kind != kind:
				continue
			var free := worn(kind, bands.get(c.group, ""), c.weapon())
			var choice := str(free)
			c.breed = free[(first + int(served.get(choice, 0))) % free.size()]
			served[choice] = int(served.get(choice, 0)) + 1


## Donne son apparence à qui arrive en cours de partie (un convoi, des gobelins qu'on réveille) : dans
## le clan de sa bande s'il y en a déjà un parmi « people », sinon dans un clan tiré du numéro de la bande.
static func join(c: Creature, people: Array[Creature]) -> void:
	if of(c.kind).is_empty():
		return
	var names := clans()
	var clan := names[posmod(c.group, names.size())]
	for other in people:
		if other != c and other.group == c.group and entry(other.kind, other.breed).has("clan"):
			clan = entry(other.kind, other.breed).clan
			break
	var free := worn(c.kind, clan, c.weapon())
	c.breed = free[posmod(c.id, free.size())]


## Les rangs que porte cette sorte dans une bande de ce clan, avec cette arme ; tous si rien ne va.
static func worn(kind: String, clan: String, weapon: String) -> Array[int]:
	return fitting(of(kind), clan, weapon)


## Même chose dans une liste d'apparences.
static func fitting(looks: Array, clan: String, weapon: String) -> Array[int]:
	var out: Array[int] = []
	for breed: int in looks.size():
		if looks[breed].get("clan", clan) == clan and looks[breed].get("weapon", weapon) == weapon:
			out.append(breed)
	if out.is_empty():
		out.assign(range(looks.size()))
	return out


## Les clans, dans l'ordre de LOOKS.
static func clans() -> Array[String]:
	var out: Array[String] = []
	for kind: String in LOOKS:
		for line: Dictionary in of(kind):
			if line.has("clan") and not line.clan in out:
				out.append(line.clan)
	return out
