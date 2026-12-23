extends RefCounted
## Qualité d'affichage, choisie sur l'écran de départ (ou « -- --affichage=leger »).
## Un profil = une entrée. « normal » est l'aspect du jeu ; les autres allègent le
## dessin pour un PC modeste, sans rien changer aux règles ni à ce qui cache un joueur.
## Ils peuvent donc baisser les ombres et « scale », jamais les distances du décor
## (« tree_ », « bush_ », « grass_ ») sous celles de « normal » : l'arbre lointain n'a
## pas de tronc, le buisson lointain est plus petit et l'herbe lointaine plus claire,
## on verrait au travers un joueur que les autres ne voient pas (view_test le refuse).

const LocalFile := preload("res://src/game/local_file.gd")

const PATH := "user://display.json"
const MAX_BYTES := 1024
const DEFAULT := "normal"

## Les ombres restent actives partout : sans elles, ce rendu éclaire tout autrement.
## « shadow_splits » : 1 (une seule carte d'ombre) ou 2. Distances en mètres ; « scale » : part de la
## résolution à laquelle la 3D est calculée ; « facade_range » : au-delà, façades et toits unis.
const PRESETS := {
	"normal": {"name": "normal", "shadow_splits": 2, "shadow_range": 220.0, "scale": 1.0,
			"facade_range": 130.0, "tree_detail": 450.0, "bush_detail": 110.0, "bush_range": 420.0,
			"grass_detail": 70.0, "grass_range": 260.0},
	"leger": {"name": "léger (PC modeste)", "shadow_splits": 1, "shadow_range": 70.0, "scale": 0.75,
			"facade_range": 70.0, "tree_detail": 450.0, "bush_detail": 110.0, "bush_range": 420.0,
			"grass_detail": 70.0, "grass_range": 260.0},
}


static func clean(key: Variant) -> String:
	return key if typeof(key) == TYPE_STRING and PRESETS.has(key) else DEFAULT


## Le profil qui suit, dans l'ordre de PRESETS.
static func next(key: String) -> String:
	var keys := PRESETS.keys()
	return keys[(keys.find(clean(key)) + 1) % keys.size()]


static func load_choice(path := PATH) -> String:
	return clean(LocalFile.read(path, MAX_BYTES).get("quality"))


static func save_choice(key: String, path := PATH) -> void:
	LocalFile.write(path, {"quality": clean(key)})
