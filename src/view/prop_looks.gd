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

## Un seul modèle, partout.
const ONE := {Styles.MIST: 1, Styles.GUILD: 1, Styles.SEA: 1, Styles.CASTLE: 1}

## Une épave est toujours sur la plage.
const BEACH := {Styles.MIST: 3, Styles.GUILD: 3, Styles.SEA: 3, Styles.CASTLE: 3}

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
	"castle_raven": ["corbeau", ONE],
	"rubble": ["gravats", EACH],
	"fallen_mast": ["mat", BEACH],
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
	"haystack": ["meule", TOWNS],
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
	"counter": ["comptoir", TOWNS],
	"stage": ["estrade", TOWNS],
	"partition": ["cloison", TOWNS],
	"litter": ["litiere", TOWNS],
	"bales": ["bottes", TOWNS],
	"heap": ["tas_de_foin", TOWNS],
}
## Les maisons entières (sortes de HomeCatalog.HOMES), dedans compris : un modèle par forme, bâti sur son plan
## (tools/concepts/ia/batiments/maisons.py). Les meubles, la lanterne et les volets qui battent restent à part.
## Sorte -> les familles (world/home_families.gd) qui ont leur modèle, « maison_<sorte>_<famille> ».
const HOUSES := {
	"hut": [1, 3],
	"hut_long": [1, 3],
	"hut_ell": [1, 3],
	"house": [1, 2, 3],
	"house_long": [1, 2, 3],
	"house_ell": [1, 2, 3],
	"house_two": [1, 2, 3],
	"house_ell_two": [1, 2, 3],
	"manor": [1, 2, 3],
	"manor_ell": [1, 2, 3],
	"estate": [1, 2, 3],
	"tavern": [1, 2, 3],
	"farm_house": [2, 3],
	"farm_barn": [2, 3],
	"stable": [1, 2, 3],
	"cabin": [1, 2, 3],
	"sawmill": [1, 2, 3],
	# Les lieux à ciel ouvert (tools/concepts/ia/isoles/lieux.py).
	"ruin_tower": [1, 2, 3],
	"ruin_chapel": [1, 2, 3],
	"wreck": [3],
	"outpost": [1, 2, 3],
	"bandit_camp": [1, 3],
	"hunter_camp": [1, 2, 3],
}
## Les meubles que ces modèles montrent déjà.
const HELD := {
	"ruin_chapel": ["altar", "bench"],
	"outpost": ["campfire", "crate"],
	"bandit_camp": ["campfire", "crate", "barrel"],
	"hunter_camp": ["campfire", "crate"],
}
const TABLES: Array[Dictionary] = [PROPS, FIXTURES, FURNITURE]


## Le nom du modèle, « » si cette sorte n'en a pas.
static func of(kind: String, style: int) -> String:
	for table in TABLES:
		if table.has(kind):
			return "%s_%d" % [table[kind][0], table[kind][1][style]]
	return ""


## Le modèle entier de ce bâtiment, « » s'il n'en a pas.
static func house(b: Dictionary) -> String:
	var family: int = b.look.get("family", 0) if b.has("look") else 0
	return "maison_%s_%d" % [b.kind, family] if HOUSES.has(b.kind) and family in HOUSES[b.kind] else ""


## Son modèle entier montre-t-il déjà cette sorte de meuble ?
static func holds(b: Dictionary, item: String) -> bool:
	return house(b) != "" and item in HELD.get(b.kind, [])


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
