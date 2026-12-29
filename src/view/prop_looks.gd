extends RefCounted
## Quel modèle dessine chaque objet du décor (PlaceCatalog.PROPS), selon le style du lieu (world/island_styles.gd).
## Choix d'Alexandre du 29 décembre 2026. Un objet de plus : une ligne ici et son fichier dans assets/decor/objets
## (tools/concepts/ia/village/alleger_objet.py, puis tools/blender/graver_lieu.gd). Sans ligne ici, l'objet garde la
## forme que lui donne world/home_mesh.gd.

const Styles := preload("res://src/world/island_styles.gd")

## Variante de chaque style : les trois, selon le lieu ; ou la troisième à la plage et la première partout ailleurs.
const EACH := {Styles.MIST: 1, Styles.GUILD: 2, Styles.SEA: 3, Styles.CASTLE: 2}
const SHORE := {Styles.MIST: 1, Styles.GUILD: 1, Styles.SEA: 3, Styles.CASTLE: 1}
const RACKS := {Styles.MIST: 1, Styles.GUILD: 1, Styles.SEA: 3, Styles.CASTLE: 2}

## Sorte -> [début du nom du modèle, variantes].
const PROPS := {
	"cart": ["charrette", EACH],
	"barrels": ["tonneaux", EACH],
	"crates": ["caisses", EACH],
	"stall": ["etal", EACH],
	"hay": ["foin", SHORE],
	"firewood": ["bois", SHORE],
	"rack": ["ratelier", RACKS],
	"log_pile": ["rondins", SHORE],
	"plank_stack": ["planches", SHORE],
	"sawhorse": ["chevalet", SHORE],
}


## Le nom du modèle, « » si cette sorte n'en a pas.
static func of(kind: String, style: int) -> String:
	if not PROPS.has(kind):
		return ""
	return "%s_%d" % [PROPS[kind][0], PROPS[kind][1][style]]


## Tous les modèles, sans doublon.
static func all() -> Array[String]:
	var out: Array[String] = []
	for kind: String in PROPS:
		for style: int in PROPS[kind][1]:
			var name := of(kind, style)
			if not name in out:
				out.append(name)
	return out
