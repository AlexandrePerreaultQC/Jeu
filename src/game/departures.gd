extends RefCounted
## Départs à débloquer (docs/defis.md) : ce que contient mon coffre de plage. Que des
## données, plus la mémoire du dernier choix. Ajouter un départ : une ligne dans LIST, et
## son défi dans challenges.gd (sauf s'il est offert). Aucun nœud.

const LocalFile := preload("res://src/game/local_file.gd")

const PATH := "user://departure.json"
const DEFAULT := "dagger"

## Clé -> description, dans l'ordre du bouton. items : [sorte, nom, quantité], comme le
## butin. unlock : clé du défi (challenges.gd) qui l'ouvre, "" : offert. any : le serveur
## tire au sort l'un des autres départs, débloqué ou non.
const LIST := {
	"dagger": {"name": "Dague", "unlock": "", "items": [["weapon", "dagger", 0]]},
	"spear": {"name": "Lance", "unlock": "start_spear", "items": [["weapon", "spear", 0]]},
	"axe": {"name": "Hache", "unlock": "start_axe", "items": [["weapon", "axe", 0]]},
	"bow": {"name": "Arc et 5 flèches", "unlock": "start_bow",
			"items": [["weapon", "bow", 0], ["arrows", "", 5]]},
	"bandages": {"name": "3 bandages", "unlock": "start_bandages", "items": [["bandage", "", 3]]},
	"boots": {"name": "Bottes de cuir", "unlock": "start_boots", "items": [["boots", "", 1]]},
	"spyglass": {"name": "Longue-vue", "unlock": "start_spyglass",
			"items": [["weapon", "spyglass", 0]]},
	"lute": {"name": "Luth", "unlock": "start_lute", "items": [["weapon", "lute", 0]]},
	"random": {"name": "Coffre au hasard", "unlock": "start_random", "any": true},
}


static func valid(key: Variant) -> bool:
	return typeof(key) == TYPE_STRING and LIST.has(key)


## Le contenu du coffre ; « random » est tiré avec rng parmi tous les autres départs.
static func items(key: String, rng: RandomNumberGenerator) -> Array:
	var entry: Dictionary = LIST[key if LIST.has(key) else DEFAULT]
	if entry.get("any", false):
		var others := LIST.keys().filter(func(k: String) -> bool: return not LIST[k].has("any"))
		entry = LIST[others[rng.randi_range(0, others.size() - 1)]]
	return (entry.items as Array).duplicate(true)


## Les départs permis. done : les défis accomplis (challenges.gd, « done »).
static func unlocked(done: Dictionary) -> Array[String]:
	var out: Array[String] = []
	for key: String in LIST:
		if LIST[key].unlock == "" or done.has(LIST[key].unlock):
			out.append(key)
	return out


static func load_choice(path := PATH) -> String:
	var key: Variant = LocalFile.read(path, 256).get("departure")
	return key if valid(key) else DEFAULT


static func save_choice(key: String, path := PATH) -> void:
	LocalFile.write(path, {"departure": key})
