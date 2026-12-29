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
## Les bâtiments d'aujourd'hui (« maison:hut ») : la taille où les propositions sont dessinées (longueur, murs, profondeur).
const HOMES := {
	"hut": Vector3(7.2, 2.8, 6.2), "house": Vector3(9.6, 3.8, 7.6), "house_two": Vector3(10.0, 6.1, 7.8), "manor": Vector3(12.0, 6.5, 9.6),
	"tavern": Vector3(13.7, 4.3, 10.0), "farm_house": Vector3(10.0, 6.1, 7.8), "farm_barn": Vector3(13.0, 3.6, 7.2), "stable": Vector3(11.0, 3.4, 7.0),
	"cabin": Vector3(5.8, 2.5, 5.4), "sawmill": Vector3(9.4, 3.2, 7.2), "ruin_tower": Vector3(9.0, 7.4, 9.0), "ruin_chapel": Vector3(9.0, 5.4, 13.0),
	"wreck": Vector3(7.0, 5.6, 15.0), "hunter_camp": Vector3(8.0, 3.0, 8.0), "outpost": Vector3(8.0, 5.0, 8.0), "bandit_camp": Vector3(14.0, 6.0, 13.0),
}
const WOOD := Color(0.42, 0.29, 0.18)
const TILE := Color(0.55, 0.24, 0.18)
const STONE := Color(0.55, 0.55, 0.57)
const IRON := Color(0.30, 0.31, 0.34)
const LAMP := Color(1.0, 0.82, 0.45)
const FLAME := Color(1.0, 0.55, 0.15)


static func build(key: String, mb: MeshBuilder, glow: MeshBuilder) -> void:
	var id := Transform3D.IDENTITY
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
