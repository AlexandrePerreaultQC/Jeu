extends RefCounted
## La famille des maisons d'un village : 1 fer des brumes, 2 guilde des hauts bourgs, 3 os, corne et mer. Une seule par
## village (choix d'Alexandre, 29 décembre 2026). Elle choisit le modèle de chaque maison (view/prop_looks.gd) et
## change ce que les règles en savent. Des données seulement, aucun nœud de scène.

const IslandData := preload("res://src/world/island_data.gd")
const Styles := preload("res://src/world/island_styles.gd")
const TownCatalog := preload("res://src/world/town_catalog.gd")

## Ce que chaque famille change au style de ses maisons (home_catalog.gd).
const LOOKS := {
	1: {"family": 1},
	2: {"family": 2},
	3: {"family": 3},
}
## Ce que chaque famille ajoute aux grandes maisons, hors de leurs murs : [nom, boîte dans le repère de la maison]. On ne
## passe pas au travers, on peut s'y tenir ; tout commence plus haut qu'une tête. Le nom dit au dessin quoi y mettre
## (tools/concepts/ia/batiments/manoirs.py). Dans un lieu à ciel ouvert, ce sont des blocs de plus, posés au sol.
const PARTS := {
	"tavern": {
		1: [["porch", AABB(Vector3(-1.9, 2.75, 4.8), Vector3(3.8, 1.15, 1.6))],
				["porch", AABB(Vector3(-0.95, 3.9, 4.8), Vector3(1.9, 1.05, 1.6))],
				["louver", AABB(Vector3(-2.3, 7.45, -1.3), Vector3(4.6, 2.35, 2.6))]],
		2: [["jetty", AABB(Vector3(-2.2, 3.8, 3.5), Vector3(4.4, 1.7, 1.95))],
				["jetty", AABB(Vector3(-1.1, 5.5, 2.4), Vector3(2.2, 2.2, 3.05))],
				["awning", AABB(Vector3(-5.9, 2.15, 4.8), Vector3(4.1, 0.6, 1.05))],
				["awning", AABB(Vector3(1.8, 2.15, 4.8), Vector3(4.1, 0.6, 1.05))]],
		3: [["porch", AABB(Vector3(-2.6, 2.85, 4.8), Vector3(5.2, 1.27, 2.08))]],
	},
	"farm_barn": {
		2: [["porch", AABB(Vector3(-1.29, 2.8, 3.6), Vector3(3.9, 1.0, 1.5))],
				["porch", AABB(Vector3(-0.29, 3.8, 3.6), Vector3(1.9, 1.05, 1.5))],
				["dovecote", AABB(Vector3(-3.8, 5.9, -0.8), Vector3(1.6, 2.3, 1.6))]],
		3: [["cupola", AABB(Vector3(-3.4, 5.9, -0.8), Vector3(1.6, 2.2, 1.6))]],
	},
	"cabin": {
		1: [["chimney", AABB(Vector3(-3.7, 0.0, -1.86), Vector3(0.8, 1.8, 1.62))],
				["chimney", AABB(Vector3(-3.6, 1.8, -1.54), Vector3(0.7, 2.55, 0.98))]],
		2: [["porch", AABB(Vector3(-0.59, 2.3, 2.7), Vector3(2.32, 0.55, 1.02))],
				["porch", AABB(Vector3(0.0, 2.85, 2.7), Vector3(1.14, 0.6, 1.02))],
				["chimney", AABB(Vector3(-1.75, 3.6, -1.35), Vector3(0.7, 1.7, 0.7))]],
		3: [["bow", AABB(Vector3(-4.0, 2.15, -0.9), Vector3(1.1, 1.6, 1.8))]],
	},
	"sawmill": {
		1: [["louver", AABB(Vector3(-2.0, 5.0, -1.0), Vector3(4.0, 1.6, 2.0))]],
		2: [["mill", AABB(Vector3(-2.65, 4.6, -1.1), Vector3(2.2, 3.75, 2.2))],
				["chimney", AABB(Vector3(2.66, 3.9, -1.46), Vector3(0.78, 3.4, 0.62))]],
		3: [["chimney", AABB(Vector3(2.54, 3.9, -1.53), Vector3(0.72, 3.2, 0.66))]],
	},
	"manor": {
		1: [["turret", AABB(Vector3(4.73, 2.3, 3.53), Vector3(2.44, 5.6, 2.44))]],
		2: [["balcony", AABB(Vector3(-2.2, 3.0, 4.8), Vector3(4.4, 0.42, 1.0))]],
		3: [["stern", AABB(Vector3(-2.1, 2.9, 4.8), Vector3(4.2, 2.85, 1.05))],
				["lookout", AABB(Vector3(-1.86, 8.6, -1.6), Vector3(3.72, 2.34, 3.2))],
				["lantern", AABB(Vector3(-0.95, 10.94, -0.95), Vector3(1.9, 2.9, 1.9))]],
	},
	"manor_ell": {
		1: [["turret", AABB(Vector3(5.65, 2.3, -0.2), Vector3(2.2, 5.6, 2.2))]],
		2: [["balcony", AABB(Vector3(1.86, 3.0, 0.95), Vector3(2.4, 0.42, 0.9))]],
		3: [["lookout", AABB(Vector3(-0.3, 7.9, -4.324), Vector3(3.2, 2.26, 2.8))],
				["lantern", AABB(Vector3(0.35, 10.16, -3.874), Vector3(1.9, 2.9, 1.9))]],
	},
	"estate": {
		1: [["turret", AABB(Vector3(7.95, 2.3, 5.95), Vector3(2.0, 5.8, 2.0))],
				["turret", AABB(Vector3(-9.95, 2.3, 5.95), Vector3(2.0, 5.8, 2.0))]],
		2: [["balcony", AABB(Vector3(-1.05, 3.0, 0.7), Vector3(2.1, 0.42, 0.9))]],
		3: [["lookout", AABB(Vector3(-1.86, 8.0, -4.65), Vector3(3.72, 2.34, 3.0))],
				["lantern", AABB(Vector3(-0.95, 10.34, -4.1), Vector3(1.9, 2.9, 1.9))]],
	},
	"wreck": {
		3: [["tentacle", AABB(Vector3(1.95, 0.0, -6.85), Vector3(1.05, 1.9, 1.2))],
				["tentacle", AABB(Vector3(-3.75, 0.0, -5.1), Vector3(1.0, 1.9, 0.9))],
				["tentacle", AABB(Vector3(3.4, 0.0, -3.65), Vector3(0.95, 1.9, 1.0))],
				["tentacle", AABB(Vector3(3.4, 0.0, -1.0), Vector3(0.7, 1.9, 0.85))],
				["tentacle", AABB(Vector3(3.4, 0.0, 2.15), Vector3(0.95, 1.9, 1.0))],
				["tentacle", AABB(Vector3(-4.35, 0.0, 3.4), Vector3(0.95, 1.9, 1.45))],
				["tentacle", AABB(Vector3(-3.05, 0.0, 6.5), Vector3(0.8, 1.6, 1.15))]],
	},
}
const EACH := {Styles.MIST: 1, Styles.GUILD: 2, Styles.SEA: 3, Styles.CASTLE: 2}
## Les bâtiments posés hors des villages : leur famille, selon le style de l'endroit (island_styles.gd).
const OUTSIDE := {
	"farm_house": {Styles.MIST: 2, Styles.GUILD: 2, Styles.SEA: 3, Styles.CASTLE: 2},
	"farm_barn": {Styles.MIST: 2, Styles.GUILD: 2, Styles.SEA: 3, Styles.CASTLE: 2},
	"stable": EACH,
	"cabin": EACH,
	"sawmill": EACH,
	"ruin_tower": EACH,
	"ruin_chapel": EACH,
	"wreck": {Styles.MIST: 3, Styles.GUILD: 3, Styles.SEA: 3, Styles.CASTLE: 3}, # toujours sur la plage
	"outpost": EACH,
	"bandit_camp": {Styles.MIST: 1, Styles.GUILD: 1, Styles.SEA: 3, Styles.CASTLE: 1}, # la 117.2 ne faisait pas pillard
	"hunter_camp": EACH,
}
## Un mur à redans borde le toit au pignon : il n'y déborde presque plus (« verge »).
const STEPPED := {3: {"verge": 0.06}}
## Ce qu'une famille change de plus à une seule sorte : l'écurie des dunes a un toit de chaume, épais ; un chalet a de
## l'herbe sur le sien, un autre une barque retournée.
const KIND_LOOKS := {
	"house": STEPPED, "house_long": STEPPED, "house_ell": STEPPED, "house_two": STEPPED, "house_ell_two": STEPPED,
	"farm_house": STEPPED, "manor": STEPPED, "manor_ell": STEPPED, "estate": STEPPED,
	"stable": {3: {"thick": 0.6}},
	"cabin": {1: {"thick": 0.48}, 3: {"thick": 0.3}},
}
## Les familles que se partagent à tour de rôle les villages d'un niveau, sans style de ville ; les autres ont la première.
const TURNS := {2: [1, 2, 3]}


## Ce que la famille de ce bâtiment ajoute hors de ses murs (PARTS).
static func parts(b: Dictionary) -> Array:
	var family: int = b.look.get("family", 0) if b.has("look") else 0
	return (PARTS.get(b.kind, {}) as Dictionary).get(family, [])


## Ce que la famille change au style de cette maison (LOOKS, KIND_LOOKS).
static func look(kind: String, family: int) -> Dictionary:
	var more: Dictionary = (KIND_LOOKS.get(kind, {}) as Dictionary).get(family, {})
	return (LOOKS[family] as Dictionary).merged(more)


## Le même, pour un bâtiment posé là hors des villages ; vide s'il n'a pas de famille.
static func look_outside(data: IslandData, kind: String, x: float, z: float) -> Dictionary:
	return look(kind, OUTSIDE[kind][Styles.at(data, x, z)]) if OUTSIDE.has(kind) else {}


## La famille d'une maison de cette sorte dans le village k : une ville peut en donner une autre à une sorte (« others »).
static func of_home(data: IslandData, k: int, kind: String) -> int:
	return (TownCatalog.of(data.villages[k]).get("others", {}) as Dictionary).get(kind, of_village(data, k))


## La famille du village k : celle de son style de ville, celle de la plage s'il la touche, sinon la suivante de son niveau.
static func of_village(data: IslandData, k: int) -> int:
	var town: Dictionary = TownCatalog.of(data.villages[k])
	if town.has("family"):
		return town.family
	if Styles.of_village(data, k) == Styles.SEA:
		return 3
	var tier: int = data.villages[k].tier
	var turns: Array = TURNS.get(tier, [1])
	var rank := 0
	for other in k:
		var village: Dictionary = data.villages[other]
		if int(village.tier) == tier and not TownCatalog.of(village).has("family") and Styles.of_village(data, other) != Styles.SEA:
			rank += 1
	return turns[rank % turns.size()]
