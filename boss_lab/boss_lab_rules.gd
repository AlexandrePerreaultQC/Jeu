extends RefCounted
## Réglages de l'outil « Essai des boss » (docs/essai-boss.md). Ce dossier n'est exporté
## que par le préréglage « Essai boss Windows » : jamais dans le jeu des joueurs.

const Rules := preload("res://src/game/rules.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")

const ISLAND := 1                ## numéro de l'île d'essai
const START := 100.0             ## heure de partie au début du combat (s)
const DISTANCE := 11.0           ## distance au boss à l'arrivée, dans un repaire (m)
const SPAWN_AHEAD := 8.0         ## boss sans lieu : posé à cette distance du joueur (m)
const SUPPLIES := {"bandage": 3, "potion": 1}
## Choix proposés au départ (les autres armes et niveaux sont aussi au menu).
const WEAPON := "sword"
const SPARE := "bow"
const ARMOR := 2
const SHIELD := 1


## Les boss et mini-boss : tout ce que le catalogue marque « boss ».
static func bosses() -> Array[String]:
	var out: Array[String] = []
	for kind: String in Catalog.KINDS:
		if Catalog.KINDS[kind].get("boss", false):
			out.append(kind)
	return out


## Les armes qu'un combattant peut porter : ni poings, ni armes des bêtes, ni instruments.
static func weapons() -> Array[String]:
	var out: Array[String] = []
	for key: String in Rules.WEAPONS:
		if Rules.WEAPONS[key].has("value") and not Rules.is_instrument(key):
			out.append(key)
	return out


static func default_config() -> Dictionary:
	return {"kind": bosses()[0], "weapon": WEAPON, "spare": SPARE, "armor": ARMOR, "shield": SHIELD}
