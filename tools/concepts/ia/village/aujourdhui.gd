extends RefCounted
## Ce que le jeu montre aujourd'hui et qui n'est pas dans PlaceCatalog.PROPS : redessiné avec les mêmes boîtes, pour la vignette des planches.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const Decor := preload("res://src/view/decor.gd")
const Countryside := preload("res://src/view/countryside_view.gd")
const BushShader := preload("res://shaders/bush_leaves.gdshader")
const HomeMesh := preload("res://src/world/home_mesh.gd")
const CropMesh := preload("res://src/world/crop_mesh.gd")
const CropPlan := preload("res://src/world/crop_plan.gd")
const GroundDetails := preload("res://src/view/ground_details.gd")
const GroundStyle := preload("res://src/world/ground_style.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const TownMesh := preload("res://src/world/town_mesh.gd")
const Surface := preload("res://src/view/surface_settings.gd")
const DeckPlan := preload("res://src/world/deck_plan.gd")
const DeckMesh := preload("res://src/world/deck_mesh.gd")
const CastleDress := preload("res://src/world/castle_dress.gd")
const TownCatalog := preload("res://src/world/town_catalog.gd")
const ThroneHall := preload("res://src/world/throne_hall.gd")
## Les bâtiments d'aujourd'hui (« maison:hut ») : la taille où les propositions sont dessinées (longueur, murs, profondeur).
const HOMES := {
	"hut": Vector3(7.2, 2.8, 6.2), "house": Vector3(9.6, 3.8, 7.6), "house_two": Vector3(10.0, 6.1, 7.8), "manor": Vector3(12.0, 6.5, 9.6),
	"tavern": Vector3(13.7, 4.3, 10.0), "farm_house": Vector3(10.0, 6.1, 7.8), "farm_barn": Vector3(13.0, 3.6, 7.2), "stable": Vector3(11.0, 3.4, 7.0),
	"cabin": Vector3(5.8, 2.5, 5.4), "sawmill": Vector3(9.4, 3.2, 7.2), "ruin_tower": Vector3(9.0, 7.4, 9.0), "ruin_chapel": Vector3(9.0, 5.4, 13.0),
	"wreck": Vector3(7.0, 5.6, 15.0), "hunter_camp": Vector3(8.0, 3.0, 8.0), "outpost": Vector3(8.0, 5.0, 8.0), "bandit_camp": Vector3(14.0, 6.0, 13.0),
}
## Les murs d'une grande ville à colombages (town_catalog.gd), pour le beffroi, les remparts et la porte.
const TOWN := {"stone": Color(0.62, 0.58, 0.52), "dark": Color(0.44, 0.41, 0.38), "roof": Color(0.74, 0.27, 0.17), "banner": Color(0.62, 0.13, 0.12)}
const WOOD := Color(0.42, 0.29, 0.18)
const TILE := Color(0.55, 0.24, 0.18)
const STONE := Color(0.55, 0.55, 0.57)
const IRON := Color(0.30, 0.31, 0.34)
const LAMP := Color(1.0, 0.82, 0.45)
const FLAME := Color(1.0, 0.55, 0.15)

## Les meubles d'aujourd'hui (home_mesh.gd, _furniture) : [sorte, coin bas, taille].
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
		match item[0]:
			"stage":
				HomeMesh._stage(mb, glow, Transform3D.IDENTITY, box)
			"tent":
				var rng := RandomNumberGenerator.new()
				rng.seed = 3
				HomeMesh._tent(mb, Transform3D.IDENTITY, box, rng)
			_:
				HomeMesh._furniture(mb, glow, Transform3D.IDENTITY, {"kind": item[0], "box": box, "front": Vector3(0, 0, 1)}, {"hearth_side": 1}, 0.0)


static func build(key: String, mb: MeshBuilder, glow: MeshBuilder) -> void:
	var id := Transform3D.IDENTITY
	if FURNITURE.has(key):
		_furnish_like_today(FURNITURE[key], mb, glow)
		return
	if key.begins_with("maison:"):
		_home(key.trim_prefix("maison:"), mb, glow)
		return
	match key:
		"puits": # island_view.gd (_well), bell_view.gd, village_flags.gd
			mb.cone(id, Vector3(0, 0, 0), 1.2, 1.2, 0.9, 8, STONE)
			mb.cone(id, Vector3(0, 0.9, 0), 0.85, 0.85, 0.02, 8, Color(0.10, 0.20, 0.28))
			for x: float in [-1.05, 1.05]:
				mb.box(id, Vector3(x - 0.1, 0, -0.1), Vector3(x + 0.1, 2.4, 0.1), WOOD)
			mb.gable(id, 1.3, 0.8, 2.3, 0.7, TILE, WOOD, 0.2)
			var up := Transform3D(Basis.IDENTITY, Vector3(0, 3.55, 0))
			for x: float in [-0.55, 0.55]:
				mb.box(up, Vector3(x - 0.07, -0.65, -0.07), Vector3(x + 0.07, 0.55, 0.07), WOOD)
			mb.box(up, Vector3(-0.65, 0.33, -0.08), Vector3(0.65, 0.47, 0.08), WOOD)
			mb.gable(up, 0.8, 0.5, 0.55, 0.45, TILE, WOOD, 0.1)
			mb.cone(up, Vector3(0, -0.62, 0), 0.34, 0.24, 0.14, 10, Color(0.62, 0.44, 0.20))
			mb.cone(up, Vector3(0, -0.50, 0), 0.24, 0.16, 0.34, 10, Color(0.72, 0.52, 0.24))
			mb.cone(up, Vector3(0, -0.17, 0), 0.16, 0.05, 0.13, 10, Color(0.78, 0.58, 0.30))
			mb.box(up, Vector3(-0.02, 0.9, -0.02), Vector3(0.02, 2.8, 0.02), WOOD)
			mb.box(up, Vector3(0.02, 2.0, -0.01), Vector3(1.6, 2.75, 0.01), Color(0.66, 0.16, 0.14))
		"eglise":
			_church(mb)
		"beffroi": # town_mesh.gd (belfry)
			TownMesh.belfry(mb, glow, id, Vector3(6.4, 7.2, 9.6), 0.0, TownMesh.look(TOWN))
		"rempart":
			_rampart(mb)
		"chateau":
			_castle(mb, glow)
		"trone":
			_throne(mb, id)
		"cloture": # countryside_view.gd (_fence)
			for x: float in [-2.4, 0.0, 2.4]:
				mb.box(id, Vector3(x - 0.08, -0.2, -0.08), Vector3(x + 0.08, 1.05, 0.08), WOOD.darkened(0.2))
			for y: float in [0.5, 0.88]:
				mb.box(id, Vector3(-2.4, y - 0.05, -0.035), Vector3(2.4, y + 0.05, 0.035), WOOD)
		"lanternes": # home_mesh.gd (_door), town_mesh.gd (brazier)
			mb.box(id, Vector3(-1.03, 1.95, -0.3), Vector3(-0.97, 2.01, 0.03), WOOD)
			mb.box(id, Vector3(-1.12, 1.88, -0.12), Vector3(-0.88, 1.95, 0.12), WOOD)
			glow.box(id, Vector3(-1.09, 1.62, -0.09), Vector3(-0.91, 1.88, 0.09), LAMP)
			mb.box(id, Vector3(-1.12, 1.57, -0.12), Vector3(-0.88, 1.62, 0.12), WOOD)
			mb.box(id, Vector3(-1.4, 0, -0.42), Vector3(-0.6, 2.4, -0.3), Color(0.8, 0.76, 0.68))
			mb.cone(id, Vector3(0.7, 0, 0), 0.45, 0.36, 0.3, 8, STONE.darkened(0.4))
			mb.cone(id, Vector3(0.7, 0.3, 0), 0.19, 0.19, 0.8, 8, STONE)
			mb.cone(id, Vector3(0.7, 1.05, 0), 0.20, 0.52, 0.35, 8, STONE.darkened(0.4))
			glow.cone(id, Vector3(0.7, 1.38, 0), 0.38, 0.0, 0.9, 6, FLAME)


## L'église d'aujourd'hui (island_view.gd, _church et _church_window), redessinée avec les mêmes boîtes.
static func _church(mb: MeshBuilder) -> void:
	var id := Transform3D.IDENTITY
	var wall := Color(0.92, 0.89, 0.80, Surface.STONE)
	var trim := Color(0.99, 0.96, 0.86, Surface.STONE)
	var slate := Color(0.26, 0.31, 0.41, Surface.TILES)
	var gold := Color(0.95, 0.76, 0.25)
	var glass := Color(0.16, 0.19, 0.24)
	mb.box(id, Vector3(-4, 0, -6), Vector3(4, 6, 6), wall)
	mb.gable(id, 4, 6, 6, 3.2, slate, wall)
	mb.box(id, Vector3(-2, 6, 2.4), Vector3(2, 13, 6.05), wall)
	mb.cone(id, Vector3(0, 13, 4.2), 2.9, 0.0, 6.0, 4, slate, PI * 0.25)
	mb.box(id, Vector3(-0.14, 18.6, 4.1), Vector3(0.14, 21, 4.3), gold)
	mb.box(id, Vector3(-0.7, 20, 4.1), Vector3(0.7, 20.28, 4.3), gold)
	mb.box(id, Vector3(-1.1, 0, 6), Vector3(1.1, 3.2, 6.12), Color(0.29, 0.18, 0.10))
	mb.box(id, Vector3(-0.8, 9.6, 6.05), Vector3(0.8, 11.8, 6.14), glass)
	for side: float in [-1.0, 1.0]:
		for z: float in [-3.0, 0.5]:
			var at := Transform3D(Basis(Vector3.UP, side * PI * 0.5), Vector3(side * 4.0, 0, z))
			mb.box(at, Vector3(-0.5, 1.8, 0), Vector3(0.5, 3.8, 0.05), glass)
			for k in 3:
				var half := 0.38 - k * 0.14
				mb.box(at, Vector3(-half, 3.8 + k * 0.2, 0), Vector3(half, 4.0 + k * 0.2, 0.05), glass)
				mb.box(at, Vector3(-half - 0.2, 3.8 + k * 0.2, 0), Vector3(-half, 4.02 + k * 0.2, 0.16), trim)
				mb.box(at, Vector3(half, 3.8 + k * 0.2, 0), Vector3(half + 0.2, 4.02 + k * 0.2, 0.16), trim)
			mb.box(at, Vector3(-0.1, 4.4, 0), Vector3(0.1, 4.62, 0.16), trim)
			for x: float in [-0.68, 0.5]:
				mb.box(at, Vector3(x, 1.8, 0), Vector3(x + 0.18, 3.8, 0.16), trim)
			mb.box(at, Vector3(-0.82, 1.62, 0), Vector3(0.82, 1.82, 0.24), trim)
			mb.box(at, Vector3(-0.035, 1.82, 0), Vector3(0.035, 4.3, 0.08), trim)


## Un pan de mur et son escalier, une tour, une porte : island_view.gd (_wall, _town_tower), home_mesh.gd (gatepost, gate_arch).
static func _rampart(mb: MeshBuilder) -> void:
	var look := TownMesh.look(TOWN)
	for part: Array in [["town_wall", -11.6, Vector3(8.8, 4.5, 1.6)], ["town_wall", -0.7, Vector3(2.1, 4.5, 1.6)], ["town_tower", -4.5, Vector3(5.5, 8.5, 5.5)]]:
		var xf := Transform3D(Basis.IDENTITY, Vector3(part[1], 0, 0))
		var s: Vector3 = part[2]
		var h := s * 0.5
		if part[0] == "town_wall":
			mb.box(xf, Vector3(-h.x, 0, -h.z), Vector3(h.x, s.y, h.z), look.stone)
			mb.box(xf, Vector3(-h.x, 0, -h.z - 0.25), Vector3(h.x, 0.9, h.z + 0.25), look.dark)
			mb.box(xf, Vector3(-h.x, s.y - 0.35, -h.z - 0.2), Vector3(h.x, s.y - 0.05, h.z + 0.2), look.dark)
		else:
			mb.box(xf, Vector3(-h.x, 0, -h.z), Vector3(h.x, 4.5, h.z), look.stone)
			mb.box(xf, Vector3(-h.x - 0.3, 3.9, -h.z - 0.3), Vector3(h.x + 0.3, 4.48, h.z + 0.3), look.dark)
			TownMesh.tower_roof(mb, xf, s, look)
		DeckMesh.build(mb, xf, DeckPlan.make({"kind": part[0], "size": s, "pos": Vector3.ZERO, "rot": 0.0, "stair": s.x > 8.0, "walk": 4.5}), look.stone.lightened(0.04))
	for x: float in [1.2, 10.8]:
		HomeMesh.build_prop(mb, Transform3D(Basis.IDENTITY, Vector3(x, 0, 0)), "gatepost", Vector3(1.6, 6.4, 2.2), 0.0, look)
	HomeMesh.gate_arch(mb, Transform3D(Basis.IDENTITY, Vector3(1.2, 0, 0)), Vector3(1.6, 6.4, 2.2), 8.0, look)
	for x: float in [2.15, 9.85]:
		HomeMesh.build_prop(mb, Transform3D(Basis.IDENTITY, Vector3(x, 0, -2.9)), "gateleaf", Vector3(0.3, 4.4, 3.6), 0.0, look)
	HomeMesh.build_prop(mb, Transform3D(Basis.IDENTITY, Vector3(13.3, 0, 0)), "gatewing", Vector3(3.4, 4.5, 1.6), 0.0, look)


static func _home(kind: String, mb: MeshBuilder, glow: MeshBuilder) -> void:
	var b := {"kind": kind, "size": HOMES[kind], "tint": 0.3, "rot": 0.0, "pos": Vector3.ZERO}
	var detail := MeshBuilder.new()
	var inner := MeshBuilder.new()
	HomeMesh.build(mb, glow, Transform3D.IDENTITY, b, BuildingPlan.make(b), 0.3, detail, inner)
	mb.append(detail)
	mb.append(inner)


## Les formes déjà entières du jeu : « arbre:oak » (decor.gd), « campagne:birch » (countryside_view.gd), « buisson ». Rien d'autre : null.
static func painted(key: String, solid: Material) -> Mesh:
	var parts := key.split(":")
	match parts[0]:
		"arbre":
			return Decor.tree(parts[1], false, Decor.leaves())
		"campagne":
			return Countryside.meshes(parts[1], Decor.leaves(), solid)[0]
		"buisson":
			var skin := ShaderMaterial.new()
			skin.shader = BushShader
			Decor.dress(skin, Decor.BUSH)
			var core := ShaderMaterial.new()
			core.shader = BushShader
			Decor.dress(core, Decor.BUSH_CORE)
			return Decor.model("buisson", {"feuilles": skin, "coeur": core})
		"cultures": # crop_mesh.gd : blé, seigle, orge, chanvre, une touffe de chaque
			var all := SurfaceTool.new()
			var x := -1.5 * CropPlan.GAP
			for kind: String in CropPlan.CROPS:
				all.append_from(CropMesh.near(kind, _plants()), 0, Transform3D(Basis.IDENTITY, Vector3(x, 0, 0)))
				x += CropPlan.GAP
			var mesh := all.commit()
			mesh.surface_set_material(0, _plants())
			return mesh
		"herbes": # island_view.gd (_grass_mesh), ground_details.gd : une touffe où se cacher, et ce qui traîne au sol
			return _grass()
	return null


static func _plants() -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = BushShader
	material.set_shader_parameter("keep_normal", true)
	return material


static func _grass() -> ArrayMesh:
	var mb := MeshBuilder.new()
	var draw := RandomNumberGenerator.new()
	draw.seed = 31
	for k in 220:
		var at := Vector2.from_angle(k * 2.4) * 2.0 * sqrt((k + 0.5) / 220.0)
		var base := Vector3(at.x, -0.15, at.y)
		var side := Vector3(0.05, 0, 0).rotated(Vector3.UP, draw.randf() * TAU)
		var top := base + Vector3(draw.randf_range(-0.3, 0.3), draw.randf_range(1.0, 1.45), draw.randf_range(-0.3, 0.3))
		var shade := draw.randf_range(0.85, 1.1)
		mb.shaded_tri(base - side, base + side, top, Color(0.34, 0.47, 0.17) * shade, Color(0.34, 0.47, 0.17) * shade, Color(0.74, 0.73, 0.34) * shade)
	for entry: Dictionary in GroundStyle.DETAILS:
		for k in 7:
			var size := draw.randf_range(entry.size[0], entry.size[1])
			GroundDetails._shape(mb, entry.shape, Vector3(draw.randf_range(-2.4, 2.4), 0, draw.randf_range(2.1, 3.4)), size, draw.randf() * TAU, entry.colors[k % entry.colors.size()])
	for i in mb.normals.size():
		mb.normals[i] = Vector3.UP
	return mb.mesh(_plants())


## Le château d'aujourd'hui (island_view.gd : _wall, _gate, _keep, _merlons ; town_mesh.gd), l'enceinte rapprochée et raccourcie comme dans
## e109_chateau.py : la porte à z = 20, la salle du trône à z = 0, le donjon derrière. Le plateau dépasse du pré de 4,6 m.
static func _castle(mb: MeshBuilder, glow: MeshBuilder) -> void:
	const UP := 4.6
	const FRONT := 20.0
	var spec := TownCatalog.CITADEL
	var look := TownMesh.look(spec.walls)
	var id := Transform3D(Basis.IDENTITY, Vector3(0, UP, 0))
	var stone: Color = look.stone
	var ground: Color = Color(spec.paving, Surface.STONE)
	mb.box(id, Vector3(-37.5, -UP, -56.0), Vector3(37.5, 0, FRONT + 5.0), ground)
	mb.box(id, Vector3(-37.5, -UP, FRONT + 5.0), Vector3(37.5, -3.2, FRONT + 15.0), Color(0.30, 0.09, 0.07))
	mb.box(id, Vector3(-2.6, -0.45, FRONT + 4.0), Vector3(2.6, 0.0, FRONT + 18.0), ground)
	var gate := id * Transform3D(Basis.IDENTITY, Vector3(0, 0, FRONT))
	for side: float in [-1.0, 1.0]:
		mb.box(gate, Vector3(minf(side * 3.2, side * 7.0), 0, -3), Vector3(maxf(side * 3.2, side * 7.0), 14, 3), stone)
		mb.box(gate, Vector3(side * 3.2 - 0.45, 0, 2.9), Vector3(side * 3.2 + 0.45, 8, 3.3), look.dark)
		TownMesh.round_tower(mb, gate, Vector3(side * 7.0, 0, 0), 3.6, 17.5, 9.0, 0.0, look)
		TownMesh.banner(mb, gate, side * 7.0, 12.5, 3.72, 1.9, 6.0, look.banner)
		TownMesh.brazier(mb, glow, gate * Transform3D(Basis.IDENTITY, Vector3(side * 7.5, 0, 6.0)), spec.braziers.size, look)
		CastleDress.lantern(mb, gate, side * 4.0, 4.6, 3.0)
		mb.box(gate, Vector3(side * 3.2 - 0.25, 0, -3.2), Vector3(side * 3.2 + 0.25, 8, 0.2), WOOD)
		var wall := id * Transform3D(Basis.IDENTITY, Vector3(side * 18.0, 0, FRONT))
		mb.box(wall, Vector3(-7.6, 0, -2), Vector3(7.6, 11, 2), stone)
		CastleDress.buttresses(mb, wall, 7.6, 2.0, 11.0, 0.0, look.dark)
		CastleDress.corbels(mb, wall, 7.6, 2.0, 10.65, look.dark)
		_teeth(mb, wall, 7.6, 1.8, 11.0, stone, 1.2)
		TownMesh.round_tower(mb, id, Vector3(side * 31.0, 0, FRONT), 6.0, 21.0, 12.0, 0.0, look)
	mb.box(gate, Vector3(-3.2, 8, -3), Vector3(3.2, 14, 3), stone)
	mb.box(gate, Vector3(-3.65, 8, 2.9), Vector3(3.65, 8.8, 3.3), look.dark)
	mb.box(gate, Vector3(-7.3, 13.2, -3.3), Vector3(7.3, 14, 3.3), look.dark)
	_teeth(mb, gate, 7.3, 2.95, 14.0, stone, 1.1)
	CastleDress.grate(mb, gate, 3.2, 8.0, 2.5)
	var hall := id * Transform3D(Basis.IDENTITY, Vector3(0, 0, -22))
	var boxes := ThroneHall.walls()
	boxes.pop_back()
	for box: AABB in boxes:
		mb.box(hall, box.position, box.end, stone)
	for turn in 4:
		var face := hall * Transform3D(Basis(Vector3.UP, turn * PI * 0.5), Vector3.ZERO)
		_teeth(mb, face, 22.0, 21.6, 11.0, stone, 1.2)
		CastleDress.corbels(mb, face, 22.0, 22.0, 11.0, look.dark)
		for x: float in [-11.0, 11.0]:
			CastleDress.slit(mb, face, x, 3.4, 22.0, look.dark)
	for side: float in [-1.0, 1.0]:
		CastleDress.lantern(mb, hall, side * 4.6, 4.4, 22.0)
		mb.box(hall, Vector3(side * 3.5 - 0.45, 0, 21.9), Vector3(side * 3.5 + 0.45, 7, 22.35), look.dark)
		mb.box(hall, Vector3(minf(0.02 * side, side * 3.48), 0.05, 19.8), Vector3(maxf(0.02 * side, side * 3.48), 7, 20.3), WOOD.darkened(0.3))
		for z: float in [-22.0, 22.0]:
			TownMesh.round_tower(mb, hall, Vector3(side * 22.0, 0, z), 4.0, 20.0, 12.0, 0.0, look)
		TownMesh.crystal(mb, glow, id * Transform3D(Basis.IDENTITY, Vector3(side * 13.5, 0, 9.5)), spec.crystals.size, 0.5, look)
	mb.box(hall, Vector3(-3.95, 7, 21.9), Vector3(3.95, 7.8, 22.35), look.dark)
	TownMesh.donjon(mb, glow, hall * Transform3D(Basis.IDENTITY, Vector3(0, 0, -25.5)), spec.donjon.size, 0.0, look, spec)


## Les créneaux (island_view.gd, _merlons) : une rangée de blocs au bord d'un mur.
static func _teeth(mb: MeshBuilder, xf: Transform3D, hx: float, z: float, y: float, color: Color, size: float) -> void:
	var count := maxi(int(hx / size), 1)
	for k in count:
		var x := -hx + (k + 0.5) * hx * 2.0 / count
		mb.box(xf, Vector3(x - size * 0.5, y, z - 0.35), Vector3(x + size * 0.5, y + size * 1.1, z + 0.35), color)


## Le trône d'aujourd'hui (island_view.gd, _throne), contre un bout de son mur ; le dossier à z = 0.
static func _throne(mb: MeshBuilder, id: Transform3D) -> void:
	var look := TownMesh.look(TownCatalog.CITADEL.walls)
	var size := ThroneHall.THRONE
	var at := Vector3(-size.x * 0.5, 0, 0)
	var arm := (size.x - float(ThroneHall.SEAT.wide)) * 0.5
	var high := float(ThroneHall.SEAT.high)
	var arms := float(ThroneHall.SEAT.arms)
	var back := float(ThroneHall.SEAT.back)
	mb.box(id, at + Vector3(arm, 0, back), at + Vector3(size.x - arm, high, size.z), look.dark)
	mb.box(id, at, at + Vector3(size.x, size.y, back), look.dark)
	mb.box(id, at + Vector3(arm, high, back), at + Vector3(size.x - arm, size.y - 0.3, back + 0.02), look.banner)
	for x: float in [0.0, size.x - arm]:
		mb.box(id, at + Vector3(x, 0, back), at + Vector3(x + arm, arms - 0.07, size.z), look.dark)
		mb.box(id, at + Vector3(x, arms - 0.07, back), at + Vector3(x + arm, arms, size.z), WOOD.darkened(0.3))
