extends RefCounted
## Quelle plante, quel rocher, quelle pierre se dessine où (choix d'Alexandre, 29 décembre 2026, modèles 120 à 128), et de quelle forme
## selon la distance. Ajouter un modèle : sa ligne dans MODELS (il vient de tools/concepts/ia/nature/alleger_nature.py), puis sa place
## dans l'une des tables qui suivent. L'affichage seul s'en sert : ce qui arrête un corps ou cache un joueur est dans island_data.gd
## et sim_ground.gd.
##
## Interface : of_trees(...), of_bushes(...), of_grass(...), of_crops(...) rendent ce que nature_view.gd dessine :
## [{model, at: Transform3D, tint: Color, slope: Vector2 (la pente du sol, montée par mètre vers x et vers z)}] ; planted(...) en fait une
## seule (ground_details.gd, qui sème les petites choses du sol selon ground_style.gd).

const IslandData := preload("res://src/world/island_data.gd")
const Styles := preload("res://src/world/island_styles.gd")
const CropPlan := preload("res://src/world/crop_plan.gd")

## Comment se dessine une sorte. « reach » : jusqu'où (m) se voient la forme de près, celle à mi-distance et, pour les arbres, celle de
## loin, avant la silhouette ; « end » : la clé de display_settings.gd qui dit où elle disparaît (sinon jamais). « sway » : son vent
## (surface_settings.gd), pris entre les hauteurs « rise » (m), ou par mètre de hauteur s'il n'y en a pas. « foot » : le rayon (m) de ce qui
## touche le sol ; la plante en suit la pente jusqu'à la hauteur « settle » (m), aucune racine ne reste en l'air du côté qui descend.
## « deep » : enfoncée d'autant (m), pour que le bout coupé de ses tiges ne se voie pas.
## « clears » : s'efface entre la caméra et le joueur ; « opens » : s'ouvre autour du joueur caché dedans ; « shadow » : porte une ombre.
const SORTS := {
	"tree": {"reach": [34.0, 75.0, 150.0], "foot": 1.0, "settle": 1.4, "sway": "trees", "rise": Vector2(1.5, 6.0), "clears": true, "shadow": true},
	"giant": {"reach": [60.0, 120.0], "foot": 3.0, "settle": 4.0, "sway": "trees", "rise": Vector2(6.0, 18.0), "clears": true, "shadow": true},
	"snag": {"reach": [40.0, 110.0], "foot": 1.0, "settle": 1.4, "clears": true, "shadow": true},
	"rock": {"reach": [45.0, 120.0], "foot": 1.6, "settle": 1.2, "shadow": true},
	"bush": {"reach": [30.0, 80.0], "end": "bush_range", "foot": 1.5, "settle": 1.6, "sway": "bush", "opens": true, "shadow": true},
	"grass": {"reach": [26.0, 70.0], "end": "grass_range", "foot": IslandData.GRASS_RADIUS, "settle": ALL_OVER, "sway": "grass", "opens": true},
	"crop": {"reach": [22.0, 60.0], "foot": IslandData.CROP_RADIUS, "deep": 0.1, "settle": ALL_OVER, "sway": "crops", "opens": true},
	"sprout": {"reach": [36.0], "foot": 0.3, "settle": ALL_OVER, "sway": "tufts", "burns": true},
	"trinket": {"reach": [36.0], "foot": 0.45, "settle": ALL_OVER, "burns": true},
}
const BLEND := 0.16          ## une forme s'efface sur cette part de sa portée, pendant que l'autre paraît
const ALL_OVER := 1000.0     ## m : une touffe se couche tout entière le long du sol, sans pencher ses brins
const STEEP := 0.8           ## la pente la plus raide que suit une plante (nature_common.gdshaderinc)
## Où l'on cherche le jour sous une plante : des cercles, en parts du rayon de son pied -> combien de points ; ce qu'on en laisse (m),
## que cachent ses racines.
const RINGS := {1.0: 12, 0.7: 10, 0.4: 6, 0.0: 1}
const SEAT := 0.05
## Jusqu'où (m) l'ombre est celle de la forme à mi-distance (de près, elle a la même silhouette pour bien moins de faces), puis celle
## de la forme de loin, au plus jusqu'à la portée des ombres (display_settings.gd).
const SHADOW_FINE := 40.0
const SHADOW_FAR := 160.0

## Modèle -> sa sorte. Ceux d'une sorte à trois portées ont une silhouette.
const MODELS := {
	"chene_1": "tree", "chene_2": "tree", "sapin_1": "tree", "sapin_2": "tree", "palmier_1": "tree", "palmier_2": "tree",
	"palmier_3": "tree", "bouleau": "tree", "erable": "tree", "pommier": "tree", "geant": "giant", "mort": "snag",
	"rocher_3": "rock", "rocher_4": "rock", "rocher_5": "rock", "rocher_6": "rock", "pierre_1": "rock", "pierre_2": "rock", "cristal": "rock",
	"buisson_1": "bush", "buisson_2": "bush", "buisson_4": "bush", "buisson_5": "bush", "buisson_6": "bush",
	"herbes_1": "grass", "herbes_3": "grass", "ble_2": "crop", "ble_3": "crop", "seigle_2": "crop", "seigle_3": "crop",
	"orge_2": "crop", "orge_3": "crop", "chanvre_2": "crop", "chanvre_3": "crop", "bord_2": "crop", "bord_3": "crop",
	"bruyere": "sprout", "fougerette": "sprout", "touffe": "sprout", "armerie": "sprout", "oyat": "sprout",
	"champignons": "trinket", "pommes_de_pin": "trinket", "ardoise": "trinket", "ardoises": "trinket", "galet": "trinket", "galets": "trinket",
	"coquillages": "trinket", "etoile_de_mer": "trinket", "crabe": "trinket", "bois_flotte": "trinket",
}

## Sorte de l'île -> ses modèles, mêlés au hasard d'une plante à l'autre. Les palmiers font exception : une même sorte par plage.
const TREES := {"oak": ["chene_1", "chene_2"], "pine": ["sapin_1", "sapin_2"], "rock": ["rocher_4", "rocher_5", "rocher_6"],
		"giant": ["geant"], "snag": ["mort"], "maple": ["erable"], "birch": ["bouleau"], "apple": ["pommier"],
		"standing_stone": ["pierre_1", "pierre_2"], "crystal": ["cristal"]}
const PALMS := ["palmier_1", "palmier_2", "palmier_3"]
const PALM_GAP := 50.0       ## m : des palmiers plus proches que ça sont de la même plage
const SHORE_ROCK := "rocher_3" ## à quelques endroits de chaque île :
const SHORE_ROCKS := 18      ## les rochers les plus près du rivage
## Les buissons sans fleurs suivent les arbres qui les entourent ; un sur RARE est l'un des deux autres.
const BUSHES := {"oak": ["buisson_4", "buisson_5"], "pine": ["buisson_6"]}
const RARE_BUSHES := ["buisson_1", "buisson_2"]
const RARE := 12
const AROUND := 24.0         ## m : les arbres qui comptent pour un buisson
const GRASS := {true: "herbes_3", false: "herbes_1"} ## touche la plage ou non
const CROPS := {"wheat": "ble", "rye": "seigle", "barley": "orge", "hemp": "chanvre"}
const CROP_STYLES := {true: "_3", false: "_2"}
## Une culture trop pâle ou trop bleue de loin passe pour un défaut : sa couleur est réchauffée.
const CROP_TINTS := {"seigle_3": Color(1.0, 0.80, 0.40), "ble_3": Color(1.02, 0.86, 0.50), "orge_3": Color(1.02, 0.86, 0.52),
		"seigle_2": Color(0.98, 0.86, 0.62)}
const CROP_EDGE := "bord"    ## les fleurs que la faux a laissées au bord d'un champ,
const EDGE_OUT := 0.88       ## à cette distance (m) du milieu de la dernière touffe

## Teintes qui multiplient la couleur d'une plante, pour que les arbres ne soient pas tous pareils : une par bosquet.
const TINTS := {
	"oak": [Color(1.0, 1.0, 1.0), Color(1.10, 1.03, 0.86), Color(0.88, 0.94, 0.95), Color(1.03, 0.99, 0.84), Color(0.93, 1.03, 0.90)],
	"pine": [Color(1.0, 1.0, 1.0), Color(0.88, 0.92, 1.02), Color(1.10, 1.03, 0.90)],
	"palm": [Color(1.0, 1.0, 1.0), Color(1.08, 1.02, 0.90)],
	"rock": [Color(1.0, 1.0, 1.0), Color(1.06, 1.02, 0.95), Color(0.90, 0.92, 0.95)],
}
const GROVE := 45.0          ## m : les arbres voisins tirent vers la même teinte
const LONERS := 0.3          ## part de ceux qui n'en font qu'à leur tête
const SHADES := Vector2(0.88, 1.12) ## la clarté propre à chaque plante


static var _rim := _points()  ## les points de RINGS


static func _points() -> PackedVector2Array:
	var out := PackedVector2Array()
	for ring: float in RINGS:
		for k in RINGS[ring]:
			out.append(Vector2.from_angle(k * TAU / RINGS[ring]) * ring)
	return out


## Les arbres, rochers et pierres de cette liste (IslandData.trees) ; ceux d'une sorte inconnue ici sont laissés à d'autres.
static func of_trees(data: IslandData, trees: Array[Dictionary]) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var palms: Array[Dictionary] = []
	var rocks := trees.filter(func(t: Dictionary) -> bool: return t.kind == "rock")
	var inland := func(t: Dictionary) -> float: return data.inland[data.index_at(t.pos.x, t.pos.z)]
	rocks.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return inland.call(a) < inland.call(b))
	var shore := {}
	for t: Dictionary in rocks.slice(0, SHORE_ROCKS):
		shore[t.pos] = true
	for t in trees:
		if t.kind == "palm":
			palms.append(t)
		elif TREES.has(t.kind):
			out.append(_tree(data, SHORE_ROCK if shore.has(t.pos) else _pick(TREES[t.kind], t.pos), t))
	for beach in _beaches(palms):
		var model := _pick(PALMS, beach[0].pos)
		for t: Dictionary in beach:
			out.append(_tree(data, model, t))
	return out


static func of_bushes(data: IslandData) -> Array[Dictionary]:
	var count := {} # case -> {"oak": combien, "pine": combien}
	for t in data.trees:
		if BUSHES.has(t.kind):
			var key := _cell(t.pos, AROUND)
			if not count.has(key):
				count[key] = {"oak": 0, "pine": 0}
			count[key][t.kind] += 1
	var out: Array[Dictionary] = []
	for bush in data.bushes:
		var near := {"oak": 0, "pine": 0}
		for x in range(-1, 2):
			for z in range(-1, 2):
				var here: Dictionary = count.get(_cell(bush.pos, AROUND) + Vector2i(x, z), {})
				for kind: String in here:
					near[kind] += here[kind]
		var most := "pine" if near.pine > near.oak else "oak"
		var rare := int(_chance(bush.pos, 3) * RARE) == 0
		out.append(planted(data, _pick(RARE_BUSHES if rare else BUSHES[most], bush.pos), bush))
	return out


static func of_grass(data: IslandData) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for tuft in data.grass:
		out.append(planted(data, GRASS[Styles.at(data, tuft.pos.x, tuft.pos.z) == Styles.SEA], tuft))
	return out


static func of_crops(data: IslandData) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var gap := CropPlan.GAP
	var taken := {} # case -> les touffes qui y poussent
	var styles := {} # champ -> son style, le même d'un bord à l'autre
	for patch in data.crops:
		if not styles.has(patch.field):
			var middle: Vector3 = data.buildings[patch.field].pos
			styles[patch.field] = CROP_STYLES[Styles.at(data, middle.x, middle.z) == Styles.SEA]
		var key := _cell(patch.pos, gap)
		if not taken.has(key):
			taken[key] = []
		taken[key].append(patch.pos)
	for patch in data.crops:
		var style: String = styles[patch.field]
		var model: String = CROPS[patch.kind] + style
		out.append(planted(data, model, patch, CROP_TINTS.get(model, Color.WHITE)))
		for side in 4:
			var turn := Basis(Vector3.UP, patch.rot + side * PI * 0.5)
			var next: Vector3 = patch.pos + turn.z * gap
			var bare := true
			for x in range(-1, 2):
				for z in range(-1, 2):
					for other: Vector3 in taken.get(_cell(next, gap) + Vector2i(x, z), []):
						bare = bare and Vector2(other.x - next.x, other.z - next.z).length() > gap * 0.5
			if bare:
				var edge: Vector3 = patch.pos + turn.z * EDGE_OUT
				edge.y = data.surface_at(edge.x, edge.z)
				out.append(planted(data, CROP_EDGE + style, {"pos": edge, "rot": patch.rot + side * PI * 0.5, "scale": 1.0}))
	return out


## Ce modèle finit-il en silhouette ? Sinon, sa forme de loin reste jusqu'au bout.
static func has_skyline(model: String) -> bool:
	return SORTS[MODELS[model]].reach.size() > 2


static func _tree(data: IslandData, model: String, t: Dictionary) -> Dictionary:
	var tints: Array = TINTS.get(t.kind, [Color.WHITE])
	var pick := hash(_cell(t.pos, GROVE)) if _chance(t.pos, 7) >= LONERS else int(t.rot * 1000.0)
	return planted(data, model, t, tints[posmod(pick, tints.size())])


## plant : {pos, rot, scale}. Au bord d'une paroi, que la pente ne suffit pas à suivre, elle s'enfonce : rien ne reste en l'air.
## Celle qui donne elle-même sa pente (« slope ») pousse sur la voûte d'une montagne creuse (cave_mesh.gd) : elle y est déjà à sa
## hauteur, et ne s'enfonce que de ce qu'elle ne suit pas de la pente. Le relief, dessous, est le sol de la caverne : elle y tomberait.
static func planted(data: IslandData, model: String, plant: Dictionary, tint := Color.WHITE) -> Dictionary:
	var p: Vector3 = plant.pos
	var sort: Dictionary = SORTS[MODELS[model]]
	var foot: float = sort.foot * plant.scale
	var slope: Vector2
	if plant.has("slope"):
		slope = plant.slope.clampf(-STEEP, STEEP)
		p.y -= (plant.slope - slope).length() * foot
	else:
		slope = Vector2(data.surface_at(p.x + foot, p.z) - data.surface_at(p.x - foot, p.z), data.surface_at(p.x, p.z + foot) - data.surface_at(p.x, p.z - foot)) / (2.0 * foot)
		slope = slope.clampf(-STEEP, STEEP)
		var air := 0.0
		for side in _rim:
			air = maxf(air, p.y + slope.dot(side) * foot - data.surface_at(p.x + side.x * foot, p.z + side.y * foot))
		p.y -= maxf(air - SEAT, 0.0) + sort.get("deep", 0.0)
	var shade := lerpf(SHADES.x, SHADES.y, fposmod(plant.rot * 7.31, 1.0))
	return {"model": model, "at": Transform3D(Basis(Vector3.UP, plant.rot).scaled(Vector3.ONE * plant.scale), p),
			"tint": Color(tint.r * shade, tint.g * shade, tint.b * shade), "slope": slope}


## Toujours le même tirage au même endroit, entre 0 et 1.
static func _chance(pos: Vector3, salt: int) -> float:
	return float(hash(Vector3i(roundi(pos.x * 10.0), roundi(pos.z * 10.0), salt)) % 1009) / 1009.0


static func _pick(models: Array, pos: Vector3) -> String:
	return models[int(_chance(pos, 1) * models.size())]


static func _cell(pos: Vector3, side: float) -> Vector2i:
	return Vector2i(floori(pos.x / side), floori(pos.z / side))


## Les palmiers réunis par plage : de proche en proche, jamais à plus de PALM_GAP l'un de l'autre.
static func _beaches(palms: Array[Dictionary]) -> Array[Array]:
	var cells := {}
	for t in palms:
		var key := _cell(t.pos, PALM_GAP)
		if not cells.has(key):
			cells[key] = []
		cells[key].append(t)
	var out: Array[Array] = []
	var done := {}
	for t in palms:
		if done.has(t):
			continue
		var beach := []
		var next := [t]
		done[t] = true
		while not next.is_empty():
			var one: Dictionary = next.pop_back()
			beach.append(one)
			for x in range(-1, 2):
				for z in range(-1, 2):
					for other: Dictionary in cells.get(_cell(one.pos, PALM_GAP) + Vector2i(x, z), []):
						if not done.has(other) and one.pos.distance_to(other.pos) < PALM_GAP:
							done[other] = true
							next.append(other)
		out.append(beach)
	return out
