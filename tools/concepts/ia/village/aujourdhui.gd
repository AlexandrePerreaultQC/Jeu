extends RefCounted
## Ce que le jeu montre aujourd'hui et qui n'est pas dans PlaceCatalog.PROPS : redessiné avec les mêmes boîtes, pour la vignette des planches.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const HomeMesh := preload("res://src/world/home_mesh.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const TownCatalog := preload("res://src/world/town_catalog.gd")
const Styles := preload("res://src/world/island_styles.gd")
const PropLooks := preload("res://src/view/prop_looks.gd")
const PropModel := preload("res://src/view/prop_model.gd")
const HomeFittings := preload("res://src/view/home_fittings.gd")
const NatureLooks := preload("res://src/view/nature_looks.gd")
const BellView := preload("res://src/view/bell_view.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Surface := preload("res://src/view/surface_settings.gd")
const WaterSettings := preload("res://src/view/water_settings.gd")
## Les bâtiments d'aujourd'hui (« maison:hut ») : la taille où les propositions sont dessinées (longueur, murs, profondeur).
const HOMES := {
	"hut": Vector3(7.2, 2.8, 6.2), "house": Vector3(9.6, 3.8, 7.6), "house_two": Vector3(10.0, 6.1, 7.8), "manor": Vector3(12.0, 6.5, 9.6),
	"tavern": Vector3(13.7, 4.3, 10.0), "farm_house": Vector3(10.0, 6.1, 7.8), "farm_barn": Vector3(13.0, 3.6, 7.2), "stable": Vector3(11.0, 3.4, 7.0),
	"cabin": Vector3(5.8, 2.5, 5.4), "sawmill": Vector3(9.4, 3.2, 7.2), "ruin_tower": Vector3(9.0, 7.4, 9.0), "ruin_chapel": Vector3(9.0, 5.4, 13.0),
	"wreck": Vector3(7.0, 5.6, 15.0), "hunter_camp": Vector3(8.0, 3.0, 8.0), "outpost": Vector3(8.0, 5.0, 8.0), "bandit_camp": Vector3(14.0, 6.0, 13.0),
}

## Les meubles d'aujourd'hui (home_mesh.gd, _furniture, et home_fittings.gd) : [sorte, coin bas, taille].
const FURNITURE := {
	"lit": [["bed", Vector3(-0.55, 0, 0), Vector3(1.1, 0.55, 2.1)]],
	"table": [["bench", Vector3(-0.7, 0, -0.95), Vector3(1.4, 0.45, 0.35)], ["table", Vector3(-0.7, 0, -0.45), Vector3(1.4, 0.75, 0.9)], ["bench", Vector3(-0.7, 0, 0.60), Vector3(1.4, 0.45, 0.35)]],
	"etagere": [["shelf", Vector3(-0.9, 0, 0), Vector3(1.8, 1.9, 0.45)]],
	"atre": [["hearth", Vector3(-0.75, 0, 0), Vector3(1.5, 1.3, 0.8)]],
	"comptoir": [["counter", Vector3(-0.3, 0, -1.7), Vector3(0.6, 1.05, 3.4)]],
	"estrade": [["stage", Vector3(-1.7, 0, 0), Vector3(3.4, 0.25, 1.4)]],
	"salle_de_taverne": [["counter", Vector3(-2.9, 0, 0.1), Vector3(0.6, 1.05, 3.4)], ["stage", Vector3(-1.0, 0, -0.2), Vector3(3.4, 0.25, 1.4)]],
	"autel": [["altar", Vector3(-1.0, 0, 0), Vector3(2.0, 0.95, 0.8)], ["bench", Vector3(-0.9, 0, 1.9), Vector3(1.8, 0.45, 0.5)]],
	"feu": [["campfire", Vector3(0.9, 0, 0.6), Vector3(1.1, 0.45, 1.1)], ["tent", Vector3(-2.6, 0, -1.4), Vector3(2.6, 0.9, 2.0)]],
	"stalle": [["stall", Vector3(-1.36, 0, 0), Vector3(0.12, 1.4, 1.6)], ["stall", Vector3(1.24, 0, 0), Vector3(0.12, 1.4, 1.6)], ["hay", Vector3(-0.8, 0, 0), Vector3(1.6, 0.6, 0.8)],
		["trough", Vector3(1.6, 0, 0), Vector3(0.5, 0.6, 1.6)]],
}


static func _furnish_like_today(items: Array, mb: MeshBuilder, glow: MeshBuilder) -> void:
	for item: Array in items:
		var box := AABB(item[1], item[2])
		if HomeFittings.drawn(item[0]):
			continue # models() le pose
		match item[0]:
			"stage":
				HomeMesh._stage(mb, glow, Transform3D.IDENTITY, box)
			"tent":
				var rng := RandomNumberGenerator.new()
				rng.seed = 3
				HomeMesh._tent(mb, Transform3D.IDENTITY, box, rng)
			_:
				HomeMesh._furniture(mb, glow, Transform3D.IDENTITY, {"kind": item[0], "box": box, "front": Vector3(0, 0, 1)})


## Ce que le jeu dessine à cette place avec un modèle déjà choisi : [modèle, place], dans la famille des brumes.
static func models(key: String) -> Array[Array]:
	const ROOM := {"split": 3.4, "wings": [{"rect": Rect2(-4, -4, 8, 8)}]}
	var out: Array[Array] = []
	for item: Array in FURNITURE.get(key, []):
		if HomeFittings.drawn(item[0]):
			out.append_array(HomeFittings.furniture(ROOM, {"kind": item[0], "box": AABB(item[1], item[2]), "front": Vector3(0, 0, 1)}, Styles.MIST))
	if key.begins_with("maison:"):
		var b := _spec(key.trim_prefix("maison:"))
		var plan := BuildingPlan.make(b)
		for item: Dictionary in plan.furniture:
			if HomeFittings.drawn(item.kind):
				out.append_array(HomeFittings.furniture(plan, item, Styles.MIST))
		out.append_array(HomeFittings.outside(b, plan, Styles.MIST))
	match key:
		"puits": # island_view.gd (_well), bell_view.gd
			out.append([PropLooks.of("well", Styles.MIST), Transform3D.IDENTITY])
			out.append([PropLooks.of("bell", Styles.MIST), Transform3D(Basis.IDENTITY, Vector3(0, 3.55 + BellView.AXIS, 0))])
		"cloture": # countryside_view.gd (_fence)
			for x: float in [-2.4, 0.0, 2.4]:
				out.append([PropLooks.of("fence_post", Styles.MIST), Transform3D(Basis.IDENTITY, Vector3(x, 0, 0))])
			for x: float in [-2.4, 0.0]:
				out.append([PropLooks.of("fence", Styles.MIST), Transform3D(Basis.IDENTITY, Vector3(x, 0, 0))])
		"lanternes":
			out.append([PropLooks.of("lantern", Styles.MIST), Transform3D(Basis.IDENTITY, Vector3(-1.0, 1.75, -0.3))])
			out.append([PropLooks.of("brazier", Styles.CASTLE), Transform3D(Basis.IDENTITY, Vector3(0.7, 0, 0))])
		"chateau":
			for side: float in [-1.0, 1.0]:
				var one := HomeFittings.brazier({"size": TownCatalog.CITADEL.braziers.size})
				out.append([one[0], Transform3D(Basis.IDENTITY, Vector3(side * 7.5, 4.6, 26.0)) * (one[1] as Transform3D)])
	return out


static func build(key: String, mb: MeshBuilder, glow: MeshBuilder) -> void:
	var id := Transform3D.IDENTITY
	if FURNITURE.has(key):
		_furnish_like_today(FURNITURE[key], mb, glow)
		return
	if key.begins_with("maison:"):
		_home(key.trim_prefix("maison:"), mb, glow)
		return
	match key:
		"lanternes": # le mur où la lanterne s'accroche
			mb.box(id, Vector3(-1.4, 0, -0.42), Vector3(-0.6, 2.4, -0.3), Color(0.8, 0.76, 0.68))
		"pont":
			_bridge(mb, 18.0)


## Un pont de rivière (island_view.gd, _build_bridges), sans ses rampes, posé sur un sol plat.
static func _bridge(mb: MeshBuilder, length: float) -> void:
	var id := Transform3D(Basis.IDENTITY, Vector3(0, 1.6, 0))
	var half := length * 0.5
	const W := IslandData.BRIDGE_HALF_WIDTH
	mb.box(id, Vector3(-half, -0.45, -W), Vector3(half, 0, W), Color(HomeCatalog.WOOD, Surface.PLANKS))
	for k in int(length / 1.6):
		var x := -half + 0.8 + k * 1.6
		mb.box(id, Vector3(x - 0.06, 0, -W), Vector3(x + 0.06, 0.025, W), HomeCatalog.WOOD_DARK)
	for z: float in [-W + 0.12, W - 0.12]:
		mb.box(id, Vector3(-half, 0.95, z - 0.1), Vector3(half, 1.15, z + 0.1), HomeCatalog.WOOD_DARK)
		var posts := maxi(int(length / 3.5), 2)
		for k in posts + 1:
			var x := -half + k * length / posts
			mb.box(id, Vector3(x - 0.14, -0.4, z - 0.14), Vector3(x + 0.14, 1.15, z + 0.14), HomeCatalog.WOOD_DARK)
	for x: float in [-half * WaterSettings.PIER_AT, half * WaterSettings.PIER_AT]:
		mb.box(id, Vector3(x - WaterSettings.PIER_HALF, -1.6, -W + 0.2), Vector3(x + WaterSettings.PIER_HALF, -0.4, W - 0.2), Color(HomeCatalog.STONE_DARK, Surface.STONE))


static func _spec(kind: String) -> Dictionary:
	return {"kind": kind, "size": HOMES[kind], "tint": 0.3, "rot": 0.0, "pos": Vector3.ZERO}


static func _home(kind: String, mb: MeshBuilder, glow: MeshBuilder) -> void:
	var b := _spec(kind)
	var detail := MeshBuilder.new()
	var inner := MeshBuilder.new()
	HomeMesh.build(mb, glow, Transform3D.IDENTITY, b, BuildingPlan.make(b), 0.3, detail, inner)
	mb.append(detail)
	mb.append(inner)


## Les plantes et les pierres à cette place (nature_looks.gd) : [modèle, place]. « arbre:oak », « campagne:birch » : tous les modèles de cette
## sorte, côte à côte ; « buisson », « cultures », « herbes ». Rien d'autre : vide.
static func plants(key: String) -> Array[Array]:
	const GAPS := {"arbre": 7.0, "campagne": 9.0, "buisson": 4.2, "cultures": 3.0, "herbes": 4.4}
	var names := []
	var kind := key.get_slice(":", 0)
	match kind:
		"arbre", "campagne":
			var sort := key.get_slice(":", 1)
			names = NatureLooks.PALMS if sort == "palm" else NatureLooks.TREES[sort]
		"buisson":
			names = NatureLooks.BUSHES.oak + NatureLooks.BUSHES.pine
		"cultures":
			names = NatureLooks.CROPS.values().map(func(crop: String) -> String: return crop + NatureLooks.CROP_STYLES[false])
		"herbes":
			names = NatureLooks.GRASS.values()
	var out: Array[Array] = []
	for k in names.size():
		out.append([names[k], Transform3D(Basis.IDENTITY, Vector3((k - (names.size() - 1) * 0.5) * GAPS[kind], 0, 0))])
	return out
