extends RefCounted
## Quel modèle dessine chaque objet, selon le style du lieu (world/island_styles.gd) : le décor (PlaceCatalog.PROPS), les
## ouvrages (puits, clôtures, lumières) et les meubles des maisons. Choix d'Alexandre du 29 décembre 2026. Un objet de
## plus : une ligne ici et son fichier dans assets/decor/objets (tools/concepts/ia/village/alleger_objet.py, puis
## tools/blender/graver_lieu.gd). Sans ligne ici, l'objet garde la forme que lui donne world/home_mesh.gd.

const Styles := preload("res://src/world/island_styles.gd")

## Variante de chaque style : les trois, selon le lieu ; ou la troisième à la plage et la première partout ailleurs.
const EACH := {Styles.MIST: 1, Styles.GUILD: 2, Styles.SEA: 3, Styles.CASTLE: 2}
const SHORE := {Styles.MIST: 1, Styles.GUILD: 1, Styles.SEA: 3, Styles.CASTLE: 1}
const RACKS := {Styles.MIST: 1, Styles.GUILD: 1, Styles.SEA: 3, Styles.CASTLE: 2}
## Les trois encore, mais la première au château : le sien est de cette famille.
const TOWNS := {Styles.MIST: 1, Styles.GUILD: 2, Styles.SEA: 3, Styles.CASTLE: 1}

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
## Le puits et sa cloche, les clôtures (view/countryside_view.gd), les lumières (view/light_plan.gd).
const FIXTURES := {
	"well": ["puits", TOWNS],
	"bell": ["cloche", TOWNS],
	"fence": ["travee", TOWNS],
	"fence_post": ["poteau", TOWNS],
	"gate": ["portillon", TOWNS],
	"trough": ["auge", TOWNS],
	"hitch": ["attache", TOWNS],
	"torch": ["torche", TOWNS],
	"lantern": ["lanterne", TOWNS],
	"brazier": ["brasero", TOWNS],
	"street_lamp": ["reverbere", TOWNS],
}
## Les meubles (sortes de HomeCatalog) : view/home_fittings.gd dit où et à quelle taille.
const FURNITURE := {
	"bed": ["lit", TOWNS],
	"table": ["table", TOWNS],
	"bench": ["banc", TOWNS],
	"shelf": ["etagere", TOWNS],
	"hearth": ["atre", TOWNS],
	"barrel": ["tonneau", TOWNS],
	"crate": ["caisse", TOWNS],
	"trough": ["auge", TOWNS],
}
const TABLES: Array[Dictionary] = [PROPS, FIXTURES, FURNITURE]


## Le nom du modèle, « » si cette sorte n'en a pas.
static func of(kind: String, style: int) -> String:
	for table in TABLES:
		if table.has(kind):
			return "%s_%d" % [table[kind][0], table[kind][1][style]]
	return ""


## Tous les modèles de ces tables, sans doublon.
static func all(tables := TABLES) -> Array[String]:
	var out: Array[String] = []
	for table in tables:
		for kind: String in table:
			for style: int in table[kind][1]:
				var name := of(kind, style)
				if not name in out:
					out.append(name)
	return out
