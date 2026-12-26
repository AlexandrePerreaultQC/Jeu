extends Node3D
## Affichage et collisions d'une île, entièrement dérivés de l'IslandData.

const CaveMesh := preload("res://src/world/cave_mesh.gd")
const CaveNet := preload("res://src/world/cave_net.gd")
const CaveNetMesh := preload("res://src/world/cave_net_mesh.gd")
const Massif := preload("res://src/world/massif.gd")
const IslandData := preload("res://src/world/island_data.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const CropPlan := preload("res://src/world/crop_plan.gd")
const CropMesh := preload("res://src/world/crop_mesh.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const DeckPlan := preload("res://src/world/deck_plan.gd")
const DeckMesh := preload("res://src/world/deck_mesh.gd")
const FacadeMesh := preload("res://src/world/facade_mesh.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const HomeMesh := preload("res://src/world/home_mesh.gd")
const LID_SIGHT := 90.0  ## au-delà, un couvercle n'est pas dessiné (à ciel ouvert)
const LID_OPEN := 1.45   ## angle d'un couvercle relevé
const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")
const WaterView := preload("res://src/view/water_view.gd")
const WaterSettings := preload("res://src/view/water_settings.gd")
const BushShader := preload("res://shaders/bush.gdshader")
const GroundShader := preload("res://shaders/ground.gdshader")
const GroundLightShader := preload("res://shaders/ground_light.gdshader")
const Style := preload("res://src/world/ground_style.gd")
const GroundDetails := preload("res://src/view/ground_details.gd")
const VillageDressing := preload("res://src/view/village_dressing.gd")
const Surface := preload("res://src/view/surface_settings.gd")
const BuiltShader := preload("res://shaders/built.gdshader")
const FoliageShader := preload("res://shaders/foliage.gdshader")

const N := IslandData.N
const CELL := IslandData.CELL
const HALF := IslandData.HALF

const CAVE_SEEN := 150.0      ## m : l'intérieur d'une grotte n'est pas dessiné de plus loin
const TERRAIN_CHUNK := 64      ## cases par morceau de relief (256 m)
const PROP_CHUNK := 256.0      ## côté des morceaux de bâtiments et d'arbres
const BUSH_CHUNK := 64.0       ## petits morceaux : on n'en dessine que les proches
const FACADE_CHUNK := 48.0     ## morceaux du menu dessin des maisons
const INNER_CHUNK := 24.0      ## morceaux des intérieurs : petits, leur portée est courte
const GRASS_BLADES := [220, 60] ## brins par touffe, de près et de loin
## Teintes qui multiplient la couleur d'un arbre (tronc compris), pour qu'ils ne soient
## pas tous pareils. Seule la couleur change : les formes cachent ce qu'elles cachaient.
const TREE_TINTS := {
	"oak": [Color(1.0, 1.0, 1.0), Color(1.28, 1.08, 0.72), Color(0.78, 0.88, 0.90),
			Color(1.10, 0.92, 0.62), Color(0.90, 1.02, 0.82)],
	"pine": [Color(1.0, 1.0, 1.0), Color(0.82, 0.86, 1.02), Color(1.18, 1.05, 0.80)],
	"palm": [Color(1.0, 1.0, 1.0), Color(1.14, 1.03, 0.80)],
	"rock": [Color(1.0, 1.0, 1.0), Color(1.08, 1.02, 0.92), Color(0.88, 0.90, 0.94)],
}
const LEAF_SHADE := Vector2(0.62, 1.22) ## clarté du feuillage, du bas au sommet de l'arbre
## Étages d'un sapin vu de près : hauteur, rayon, montée.
const PINE_TIERS := [Vector3(1.5, 2.45, 2.4), Vector3(2.6, 2.1, 2.3), Vector3(3.7, 1.75, 2.2),
		Vector3(4.8, 1.4, 2.0), Vector3(5.9, 1.0, 2.1)]
const TREE_GROVE := 45.0 ## mètres : les arbres voisins tirent vers la même teinte
const HEIGHT_SCALE := 4.0      ## échelle uniforme de la collision du relief
const ThroneHall := preload("res://src/world/throne_hall.gd")
const DOOR_ANGLE := 1.54
const PALM_HEIGHT := 5.8
const PALM_LEAN := 1.3

const SAND := Style.SAND
const SEABED := Style.SEABED
const GRASS := Style.GRASS
const GRASS_HIGH := Style.GRASS_HIGH
const FOREST := Style.FOREST
const ROCK := Style.ROCK
const SNOW := Style.SNOW
const DIRT := Style.DIRT
const BANK := Style.BANK
const PAVING := Style.PAVING
const SOIL := Style.SOIL

# L'alpha des pierres, bois et ardoises dit leur matière (surface_settings.gd).
const STONE := Color(0.66, 0.63, 0.58, Surface.STONE)
const STONE_DARK := Color(0.50, 0.47, 0.45, Surface.STONE)
const WOOD := Color(0.45, 0.29, 0.16, Surface.PLANKS)
const WOOD_DARK := Color(0.29, 0.18, 0.10)
const TILE := Color(0.72, 0.31, 0.19)
const SLATE := Color(0.26, 0.31, 0.41, Surface.TILES)
const GLASS := Color(0.16, 0.19, 0.24)
const BANNER := Color(0.70, 0.13, 0.13)
const CHURCH_WALL := Color(0.92, 0.89, 0.80, Surface.STONE)
const CHURCH_GOLD := Color(0.95, 0.76, 0.25)

var data: IslandData
## Distances et ombres (display_settings.gd), à choisir avant build.
var display: Dictionary = DisplaySettings.PRESETS[DisplaySettings.DEFAULT]
## Prises de l'ambiance (heure, météo).
var sun: DirectionalLight3D
var environment: Environment
var glow_material: StandardMaterial3D ## flammes et lanternes
var water: WaterView                ## mer et rivières (reflets réglés par ambience.gd)
var bush_material: ShaderMaterial
var grass_material: ShaderMaterial
var crop_material: ShaderMaterial
var fires := PackedVector3Array()     ## par maison : où poser sa lumière
var lit: Array[bool] = []             ## par maison : a-t-elle un âtre ?
var lids: Array[Node3D] = []          ## couvercles des coffres, dans l'ordre de Chests.sites
var _open_lids := {}

var _solid: StandardMaterial3D
var _built: Material            ## murs et toits : pierres, planches, tuiles (ou _solid en léger)
var _leaves: ShaderMaterial     ## arbres proches : au vent (immobiles en léger), troués devant la caméra
var _tufts: ShaderMaterial      ## touffes et fleurs du sol au vent ; null en léger
var _lawn: ShaderMaterial       ## herbe rase ; null en léger
var _wind := -1.0
var _ground: ShaderMaterial     ## la matière du relief
var _details: GroundDetails     ## cailloux, touffes et fleurs près du joueur
var _bodies: Array[Array] = [] ## [parent, corps] à attacher à la fin de build
var _chunks := {}              ## Vector2i -> {mb: MeshBuilder, body: StaticBody3D}
var _fine := {}                ## Vector2i -> MeshBuilder : menu dessin des maisons
var _inner := {}               ## de même, pour les intérieurs
var _doors: Array[Node3D] = [] ## pivots des battants ; meta "open" = angle ouvert
var _door_shapes: Array[CollisionShape3D] = []
var _gates_open := false


func build(island) -> void:
	data = island
	for child in get_children():
		remove_child(child)
		child.queue_free()
	_chunks.clear()
	_fine.clear()
	_inner.clear()
	_doors.clear()
	fires.clear()
	lit.clear()
	lids.clear()
	_open_lids.clear()
	_door_shapes.clear()
	_gates_open = false
	_solid = _material()
	_built = _solid
	_leaves = null
	_tufts = null
	_lawn = null
	_wind = -1.0
	if display.surface_detail:
		var built := ShaderMaterial.new()
		built.shader = BuiltShader
		for key: String in Surface.BUILT:
			built.set_shader_parameter(key, Surface.BUILT[key])
		_built = built
		_tufts = ShaderMaterial.new()
		_tufts.shader = FoliageShader
		_tufts.set_shader_parameter("by_uv", true)
		_tufts.set_shader_parameter("speed", 2.1)
	# Dans tous les affichages : la caméra qui passe dans un arbre voit la même chose.
	_leaves = ShaderMaterial.new()
	_leaves.shader = FoliageShader
	_leaves.set_shader_parameter("near_reach", Surface.CAMERA_CLEAR.reach)
	_leaves.set_shader_parameter("near_left", Surface.CAMERA_CLEAR.left)
	_leaves.set_shader_parameter("amplitude", 0.0)
	glow_material = _material()
	glow_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_build_sky()
	_build_terrain()
	_build_water()
	_build_buildings()
	_build_lair_roofs()
	_build_bridges()
	_build_vegetation()
	_build_bushes()
	_build_grass()
	_build_crops()
	_flush_chunks()
	_flush_fine(_fine, FACADE_CHUNK, display.facade_range)
	_flush_fine(_inner, INNER_CHUNK, display.interior_range)
	var dressing := VillageDressing.new()
	dressing.name = "Sol_bourgs"
	add_child(dressing)
	dressing.setup(data, _solid, display.dressing_range)
	_details = GroundDetails.new()
	add_child(_details)
	var marks := _ground_marks(data)
	if _tufts != null:
		_lawn = _tufts.duplicate()
		_lawn.set_shader_parameter("shrink_far", Style.LAWN.range)
	_details.setup(data, _tufts if _tufts != null else _solid, func(i: int) -> Color:
			return _ground_color(data, marks, i, data.heights[i], _up(data, i)),
			display.surface_detail, _lawn)
	set_wind(Surface.wind_strength({}))
	# Les corps entrent dans la scène une fois remplis : ajouter les formes une à une
	# à un corps déjà en place refait sa collision à chaque fois (plus d'une seconde).
	for pair in _bodies:
		pair[0].add_child(pair[1])
	_bodies.clear()


func open_gates() -> void:
	if _gates_open:
		return
	_gates_open = true
	for shape in _door_shapes:
		shape.set_deferred("disabled", true)
	for door in _doors:
		var angle: float = door.get_meta("open")
		if is_inside_tree():
			create_tween().tween_property(door, "rotation:y", angle, 2.5).set_trans(Tween.TRANS_SINE)
		else:
			door.rotation.y = angle


static func _material() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.vertex_color_is_srgb = true
	m.roughness = 1.0
	m.metallic_specular = 0.0
	return m


# --- Ciel et lumière --------------------------------------------------------

func _build_sky() -> void:
	sun = DirectionalLight3D.new()
	sun.name = "Soleil"
	sun.rotation_degrees = Vector3(-46, 38, 0)
	sun.light_color = Color(1.0, 0.94, 0.82)
	sun.light_energy = 0.78
	sun.shadow_enabled = display.shadows
	sun.shadow_bias = 0.15
	sun.shadow_normal_bias = 3.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS \
			if display.shadow_splits > 1 else DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = display.shadow_range
	RenderingServer.directional_shadow_atlas_set_size(display.shadow_atlas, true)
	add_child(sun)
	var sky_material := ProceduralSkyMaterial.new()
	sky_material.sky_top_color = Color(0.30, 0.55, 0.86)
	sky_material.sky_horizon_color = Color(0.74, 0.84, 0.91)
	sky_material.ground_horizon_color = Color(0.74, 0.84, 0.91)
	sky_material.ground_bottom_color = Color(0.55, 0.68, 0.78)
	var sky := Sky.new()
	sky.sky_material = sky_material
	var env := Environment.new()
	environment = env
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.68, 0.74, 0.86)
	env.ambient_light_energy = 0.64
	env.fog_enabled = true
	env.fog_light_color = Color(0.73, 0.83, 0.91)
	env.fog_density = 0.0001
	env.fog_sky_affect = 0.0
	var world_env := WorldEnvironment.new()
	world_env.name = "Ciel"
	world_env.environment = env
	add_child(world_env)


# --- Couleur du sol ---------------------------------------------------------

## Par point : 0 à 200 selon la densité de chênes et de pins, 255 dans un champ.
static func _ground_marks(island: IslandData) -> PackedByteArray:
	var marks := PackedByteArray()
	marks.resize(N * N)
	for t in island.trees:
		if t.kind != "oak" and t.kind != "pine":
			continue
		var i: int = island.index_at(t.pos.x, t.pos.z)
		for dz in range(-2, 3):
			for dx in range(-2, 3):
				var j := i + dz * N + dx
				if j >= 0 and j < N * N:
					marks[j] = mini(marks[j] + maxi(70 - 22 * (absi(dx) + absi(dz)), 0), 200)
	for b in island.buildings:
		if b.kind != "field":
			continue
		var c := Vector2(b.pos.x, b.pos.z)
		for dz in range(-4, 5):
			for dx in range(-4, 5):
				var p := c + Vector2(dx, dz) * CELL
				var i: int = island.index_at(p.x, p.y)
				var local: Vector2 = (island.cell_pos(i) - c).rotated(b.rot)
				if absf(local.x) <= b.size.x * 0.5 + 1.0 and absf(local.y) <= b.size.z * 0.5 + 1.0:
					marks[i] = 255
	return marks


## Couleur du sol au point de grille i ; up = composante verticale de la normale.
## L'alpha porte la sorte de sol (Style.KIND_*). road : faux pour le relief, dont le
## shader dessine lui-même les chemins.
static func _ground_color(island: IslandData, marks: PackedByteArray, i: int, h: float, up: float,
		road := true) -> Color:
	var p: Vector2 = island.cell_pos(i)
	var noise := fposmod(sin(p.x * 12.9898 + p.y * 78.233) * 43758.5453, 1.0)
	var patch := sin(p.x * 0.031 + sin(p.y * 0.017) * 2.0) * sin(p.y * 0.027)
	var shore := Style.SHORE_LINE + Style.SHORE_WOBBLE \
			* (sin(p.x * 0.093 + p.y * 0.041) + sin(p.y * 0.117 - p.x * 0.067) + noise - 0.5)
	var c: Color
	var kind := Style.KIND_GRASS
	var lair: Variant = island.rock_cells.get(i)
	if lair != null:
		var sort := Massif.ground_sort(island, lair, i, p, up)
		if sort > 0:
			c = (lair.spec.floor if sort == 2 else CaveMesh.ROCK as Color).darkened(0.12 * noise)
			return Color(c.r, c.g, c.b, Style.KIND_ROCK)
	if maxf(absf(p.x), absf(p.y)) < IslandData.CASTLE_HALF + 3.0:
		c = PAVING
		kind = Style.KIND_PAVING
	elif h < -0.3:
		c = Style.SAND_WET.lerp(SEABED, clampf(-h / 8.0, 0.0, 1.0))
		kind = Style.KIND_SAND
	elif road and island.road_dist[i] < Style.ROAD_HALF and island.river_dist[i] > 0.0:
		c = DIRT
		kind = Style.KIND_DIRT
	elif marks[i] == 255:
		c = SOIL
		kind = Style.KIND_DIRT
	elif island.river_dist[i] < 2.5:
		c = BANK
		kind = Style.KIND_DIRT
	elif island.inland[i] < shore and h < 4.5:
		c = Style.SAND_WET.lerp(SAND, clampf(h / Style.WET_HEIGHT, 0.0, 1.0))
		kind = Style.KIND_SAND
	elif h > 100.0 + 14.0 * patch and up > 0.55:
		c = SNOW
		kind = Style.KIND_PAVING
	elif up < Style.ROCK_SLOPE:
		c = ROCK.darkened(0.08 * noise)
		kind = Style.KIND_ROCK
	elif h > 82.0 + 10.0 * patch:
		c = ROCK.lerp(GRASS_HIGH, 0.25)
		kind = Style.KIND_ROCK
	else:
		c = GRASS.lerp(GRASS_HIGH, clampf((h - 15.0) / 55.0 + patch * 0.35, 0.0, 1.0))
		if island.inland[i] < shore + Style.SHORE_DRY and h < 5.5: # herbe sèche du bord
			c = c.lerp(SAND, 0.4)
		for v in island.villages:
			if Style.paved(v, p): # la haute ville, ou la place du puits
				c = PAVING.lerp(DIRT, 0.25 if v.tier == 3 else 0.15)
				kind = Style.KIND_PAVING
				break
			elif v.tier == 2 and p.distance_to(v.pos) < v.radius * 0.45:
				c = DIRT.lerp(c, 0.35)
				kind = Style.KIND_DIRT
				break
		c = c.lerp(FOREST, marks[i] / 255.0)
	var k := 0.97 + noise * 0.05
	return Color(c.r * k, c.g * k, c.b * k, kind)


## Une seule couleur pour un triangle du relief : la moyenne de ses coins, la roche si sa
## propre pente l'exige, et un écart de clarté d'une facette à l'autre.
static func _facet(ca: Color, cb: Color, cc: Color, a: Vector3, b: Vector3, c: Vector3) -> Color:
	var color := Color((ca.r + cb.r + cc.r) / 3.0, (ca.g + cb.g + cc.g) / 3.0, (ca.b + cb.b + cc.b) / 3.0)
	# La sorte du milieu : deux coins sur trois l'emportent.
	var kind := maxf(minf(ca.a, cb.a), minf(maxf(ca.a, cb.a), cc.a))
	if kind == Style.KIND_GRASS and (b - a).cross(c - a).normalized().y < Style.ROCK_SLOPE:
		color = ROCK
		kind = Style.KIND_ROCK
	var x := a.x + b.x + c.x
	var z := a.z + b.z + c.z
	var tone := 1.0 + (fposmod(sin(x * 3.171 + z * 7.533) * 43758.5453, 1.0) - 0.5) \
			* Style.FACET_TONE[int(kind * 4.0 + 0.5)]
	return Color(color.r * tone, color.g * tone, color.b * tone, kind)


static func _ground_material() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = GroundShader
	m.set_shader_parameter("cell_size", PackedFloat32Array(Style.GRAIN_SIZE))
	m.set_shader_parameter("cell_tone", PackedFloat32Array(Style.GRAIN_TONE))
	m.set_shader_parameter("cell_tint", PackedFloat32Array(Style.GRAIN_TINT))
	m.set_shader_parameter("cell_tilt", PackedFloat32Array(Style.GRAIN_TILT))
	m.set_shader_parameter("cobble_size", Style.COBBLE_SIZE)
	m.set_shader_parameter("cobble_tone", Style.COBBLE_TONE)
	m.set_shader_parameter("cobble_joint", Style.COBBLE_JOINT)
	m.set_shader_parameter("road_color", Style.DIRT)
	m.set_shader_parameter("road_half", Style.ROAD_HALF)
	m.set_shader_parameter("road_soft", Style.ROAD_SOFT)
	m.set_shader_parameter("road_jag", Vector2(Style.ROAD_JAG[0], Style.ROAD_JAG[1]))
	m.set_shader_parameter("patch_tint", Style.PATCH_TINT)
	m.set_shader_parameter("patch_strength", Style.PATCH_STRENGTH)
	m.set_shader_parameter("patch_tone", Style.PATCH_TONE)
	return m


## Composante verticale de la normale au point de grille i.
static func _up(island: IslandData, i: int) -> float:
	var h := island.heights
	var dx := h[mini(i + 1, N * N - 1)] - h[maxi(i - 1, 0)]
	var dz := h[mini(i + N, N * N - 1)] - h[maxi(i - N, 0)]
	return Vector3(-dx, 2.0 * CELL, -dz).normalized().y


# --- Relief -----------------------------------------------------------------

func _build_terrain() -> void:
	var marks := _ground_marks(data)
	var h := data.heights
	var tones := PackedColorArray()
	tones.resize(N * N)
	for i in N * N:
		if h[i] >= -12.0:
			tones[i] = _ground_color(data, marks, i, h[i], _up(data, i), false)
	_ground = _ground_material()
	if not display.surface_detail:
		_ground.shader = GroundLightShader
	var covers := {} # carré du relief au-dessus d'une galerie -> son réseau
	for lair: Dictionary in data.caves:
		for z in lair.net.size.y - 1:
			for x in lair.net.size.x - 1:
				if CaveNetMesh.covers(lair.net, z * lair.net.size.x + x):
					covers[int(lair.net.first) + z * N + x] = lair.net
	var root := Node3D.new()
	root.name = "Relief"
	add_child(root)
	@warning_ignore("integer_division")
	var chunks := (N - 1) / TERRAIN_CHUNK
	for cz in chunks:
		for cx in chunks:
			var mb := MeshBuilder.new()
			var centre := Vector3((cx + 0.5) * TERRAIN_CHUNK * CELL - HALF, 0, (cz + 0.5) * TERRAIN_CHUNK * CELL - HALF)
			for iz in range(cz * TERRAIN_CHUNK, (cz + 1) * TERRAIN_CHUNK):
				for ix in range(cx * TERRAIN_CHUNK, (cx + 1) * TERRAIN_CHUNK):
					var i := iz * N + ix
					var h00 := h[i]
					var h10 := h[i + 1]
					var h01 := h[i + N]
					var h11 := h[i + N + 1]
					# Le fond profond est caché par la mer.
					if maxf(maxf(h00, h10), maxf(h01, h11)) < -9.0:
						continue
					var x := ix * CELL - HALF - centre.x
					var z := iz * CELL - HALF - centre.z
					var p00 := Vector3(x, h00, z)
					var p10 := Vector3(x + CELL, h10, z)
					var p01 := Vector3(x, h01, z + CELL)
					var p11 := Vector3(x + CELL, h11, z + CELL)
					# Même diagonale (10-01) que la collision de Jolt.
					mb.tri(p00, p01, p10, _facet(tones[i], tones[i + N], tones[i + 1], p00, p01, p10))
					mb.tri(p10, p01, p11, _facet(tones[i + 1], tones[i + N], tones[i + N + 1], p10, p01, p11))
					# Distance au chemin, dans l'ordre des sommets posés par tri().
					for j: int in [i, i + 1, i + N, i + 1, i + N + 1, i + N]:
						mb.uvs.append(Vector2(_road_at(j), 0.0))
					if covers.has(i):
						_cover(mb, covers[i], i, marks, Vector3(x, 0.0, z))
			if mb.is_empty():
				continue
			var node := MeshInstance3D.new()
			node.mesh = mb.mesh(_ground)
			node.position = centre
			root.add_child(node)
	var shape := HeightMapShape3D.new()
	shape.map_width = N
	shape.map_depth = N
	var scaled := h.duplicate()
	for i in scaled.size():
		scaled[i] /= HEIGHT_SCALE
	shape.map_data = scaled
	var body := _body(root)
	var collision := CollisionShape3D.new()
	collision.shape = shape
	collision.scale = Vector3.ONE * HEIGHT_SCALE
	body.add_child(collision)


## La montagne au-dessus d'une galerie, peinte comme le relief dont elle est la suite.
func _cover(mb: MeshBuilder, net: Dictionary, i: int, marks: PackedByteArray, at: Vector3) -> void:
	var points: Array[Vector3] = []
	var tones: Array[Color] = []
	for o: int in [0, 1, N, N + 1]:
		@warning_ignore("integer_division")
		var step := Vector3(o % N, 0.0, o / N) * CELL
		points.append(at + step + Vector3.UP * net.skin[CaveNet.slot(net, i + o)])
		var c := _ground_color(data, marks, i + o, points[-1].y, 1.0, false)
		if CaveNet.kind_at(net, i + o) in [CaveNet.FLOOR, CaveNet.NOOK]: # pas la couleur du sol, celle de la roche
			c = Color(CaveMesh.ROCK.r, CaveMesh.ROCK.g, CaveMesh.ROCK.b, Style.KIND_ROCK)
		tones.append(c)
	for t: Array in [[0, 2, 1], [1, 2, 3]]:
		mb.tri(points[t[0]], points[t[1]], points[t[2]],
				_facet(tones[t[0]], tones[t[1]], tones[t[2]], points[t[0]], points[t[1]], points[t[2]]))
		for k in 3:
			mb.uvs.append(Vector2(Style.ROAD_FAR, 0.0))


## Distance au chemin le plus proche, telle que le shader du sol la lit.
func _road_at(i: int) -> float:
	var p: Vector2 = data.cell_pos(i)
	if maxf(absf(p.x), absf(p.y)) < IslandData.CASTLE_HALF + 3.0 or data.heights[i] < -0.3 \
			or data.river_dist[i] <= 0.0:
		return Style.ROAD_FAR
	return minf(data.road_dist[i], Style.ROAD_FAR)


func _body(parent: Node) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	_bodies.append([parent, body])
	return body


# --- Eau --------------------------------------------------------------------

func _build_water() -> void:
	water = WaterView.new()
	water.name = "Eau"
	add_child(water)
	water.setup(data, display.water_detail)


# --- Bâtiments --------------------------------------------------------------

func _chunk(p: Vector3) -> Dictionary:
	var key := Vector2i(floori(p.x / PROP_CHUNK), floori(p.z / PROP_CHUNK))
	if not _chunks.has(key):
		var centre := Vector3((key.x + 0.5) * PROP_CHUNK, 0, (key.y + 0.5) * PROP_CHUNK)
		var holder := Node3D.new()
		holder.name = "Bloc_%d_%d" % [key.x, key.y]
		add_child(holder)
		_chunks[key] = {"mb": MeshBuilder.new(), "glow": MeshBuilder.new(), "body": _body(holder), "node": holder, "centre": centre}
	return _chunks[key]


func _flush_chunks() -> void:
	for chunk in _chunks.values():
		for lit: bool in [true, false]:
			var mb: MeshBuilder = chunk.mb if lit else chunk.glow
			if mb.is_empty():
				continue
			mb.verts = Transform3D(Basis.IDENTITY, -chunk.centre) * mb.verts
			var node := MeshInstance3D.new()
			node.mesh = mb.mesh(_built if lit else glow_material)
			node.position = chunk.centre
			if not lit:
				node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			chunk.node.add_child(node)


func _fine_chunk(menu: Dictionary, side: float, p: Vector3) -> MeshBuilder:
	var key := Vector2i(floori(p.x / side), floori(p.z / side))
	if not menu.has(key):
		menu[key] = MeshBuilder.new()
	return menu[key]


## Le menu dessin : sans ombre, et seulement près de la caméra.
func _flush_fine(menu: Dictionary, side: float, reach: float) -> void:
	for key: Vector2i in menu:
		var mb: MeshBuilder = menu[key]
		if mb.is_empty():
			continue
		var centre := Vector3((key.x + 0.5) * side, mb.verts[0].y, (key.y + 0.5) * side)
		for i in mb.verts.size():
			mb.verts[i] -= centre
		var node := MeshInstance3D.new()
		node.mesh = mb.mesh(_solid)
		node.position = centre
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.visibility_range_end = reach
		add_child(node)
	menu.clear()


func _collide(body: StaticBody3D, shape: Shape3D, xf: Transform3D) -> CollisionShape3D:
	var node := CollisionShape3D.new()
	node.shape = shape
	node.transform = xf
	body.add_child(node)
	return node


func _collide_box(body: StaticBody3D, xf: Transform3D, lo: Vector3, hi: Vector3) -> CollisionShape3D:
	var shape := BoxShape3D.new()
	shape.size = hi - lo
	return _collide(body, shape, xf * Transform3D(Basis.IDENTITY, (lo + hi) * 0.5))


## Profondeur des fondations : jusque sous le point le plus bas de l'emprise.
func _foundation(xf: Transform3D, hx: float, hz: float) -> float:
	var low := xf.origin.y
	for i in 5:
		for j in 5:
			var p := xf * Vector3(hx * (i - 2) * 0.5, 0, hz * (j - 2) * 0.5)
			low = minf(low, data.height_at(p.x, p.z))
	return xf.origin.y - low + 0.8


func _build_buildings() -> void:
	for b in data.buildings:
		var pos: Vector3 = b.pos
		var xf := Transform3D(Basis(Vector3.UP, b.rot), pos)
		var chunk := _chunk(pos)
		var mb: MeshBuilder = chunk.mb
		var body: StaticBody3D = chunk.body
		var s: Vector3 = b.size
		var depth := _foundation(xf, s.x * 0.5, s.z * 0.5)
		match b.kind:
			_ when BuildingPlan.enterable(b.kind): _home(chunk, xf, b, depth)
			_ when BuildingPlan.is_prop(b.kind): _prop(chunk, xf, b)
			"well": _well(mb, body, xf, depth)
			"field": pass # les cultures : _build_crops
			"church": _church(mb, body, xf, s, depth)
			"castle_wall", "town_wall": _wall(mb, body, xf, s, depth, b.tint)
			"castle_tower": _castle_tower(mb, body, xf, s, depth)
			"town_tower": _town_tower(mb, body, xf, s, depth)
			"castle_gate": _gate(mb, body, xf, s, depth)
			"castle_keep": _keep(mb, body, xf, s, depth)
		var decks := DeckPlan.make(b)
		if not decks.is_empty():
			DeckMesh.build(mb, xf, decks)
			for piece: Array in DeckMesh.solids(decks):
				_collide(body, piece[0], xf * (piece[1] as Transform3D))


## Cavernes creusées dans une montagne (lair_catalog.gd « massif ») : voûte, bouche de grotte
## et braseros. La collision de la roche retient la caméra ; on n'y marche pas.
func _build_lair_roofs() -> void:
	for lair: Dictionary in data.mountains:
		if lair.has("net"):
			_build_cave(lair)
			continue
		var spec: Dictionary = lair.spec
		var centre := Vector3(lair.pos.x, lair.y, lair.pos.y)
		var chunk := _chunk(centre)
		var rock := ConcavePolygonShape3D.new()
		rock.backface_collision = true
		rock.set_faces(CaveMesh.build(chunk.mb, data, lair, spec))
		_collide(chunk.body, rock, Transform3D.IDENTITY)
		for at: Vector3 in CaveMesh.fires(data, lair, spec):
			CaveMesh.brazier(chunk.mb, chunk.glow, at)
			var light := OmniLight3D.new()
			light.light_color = CaveMesh.FIRE_LIGHT
			light.omni_range = CaveMesh.FIRE_RANGE
			light.light_energy = CaveMesh.FIRE_ENERGY
			light.light_specular = 0.0
			light.position = at + Vector3.UP * 2.0
			light.distance_fade_enabled = true
			light.distance_fade_begin = CaveMesh.FIRE_SEEN
			chunk.node.add_child(light)


## Une grotte en réseau : l'intérieur par morceaux, chacun avec ses torches, montrés de près
## seulement ; la face des entrées et leurs feux, de loin aussi.
func _build_cave(cave: Dictionary) -> void:
	var centre := Vector3(cave.pos.x, cave.y, cave.pos.y)
	var chunk := _chunk(centre)
	var parts := CaveNetMesh.build(data, cave)
	var rock := ConcavePolygonShape3D.new()
	rock.backface_collision = true
	rock.set_faces(parts.faces)
	_collide(chunk.body, rock, Transform3D.IDENTITY)
	chunk.mb.verts.append_array(parts.outside.verts)
	chunk.mb.normals.append_array(parts.outside.normals)
	chunk.mb.colors.append_array(parts.outside.colors)
	for mb: MeshBuilder in parts.pieces:
		if mb.is_empty():
			continue
		var middle := mb.verts[0]
		mb.verts = Transform3D(Basis.IDENTITY, -middle) * mb.verts
		var node := MeshInstance3D.new()
		node.mesh = mb.mesh(_solid)
		node.position = middle
		# La montagne seule laisserait passer du soleil : ses crêtes sortent du champ des ombres.
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		node.visibility_range_end = CAVE_SEEN
		chunk.node.add_child(node)
	var torch: Dictionary = CaveNetMesh.TORCH
	for k in cave.net.torches.size():
		var at: Vector3 = cave.net.torches[k]
		CaveNetMesh.flame(chunk.glow, at)
		var light := OmniLight3D.new()
		light.light_color = torch.light
		light.omni_range = torch.range
		light.light_energy = torch.energy
		light.light_specular = 0.0
		light.position = at + Vector3.UP * (float(torch.tall) + 0.5)
		light.distance_fade_enabled = true
		# Celles des entrées, posées les premières, se voient de loin (une sur deux suffit).
		light.distance_fade_begin = torch.mouth_seen if k < cave.net.mouths.size() * 2 and k % 2 == 0 else torch.seen
		chunk.node.add_child(light)


## Bâtiment où l'on entre : maillage d'après son plan, collisions des mêmes murs.
func _home(chunk: Dictionary, xf: Transform3D, b: Dictionary, depth: float) -> void:
	var plan := BuildingPlan.make(b)
	var body: StaticBody3D = chunk.body
	HomeMesh.build(chunk.mb, chunk.glow, xf, b, plan, depth, _fine_chunk(_fine, FACADE_CHUNK, b.pos),
			_fine_chunk(_inner, INNER_CHUNK, b.pos))
	for wing: Dictionary in plan.wings:
		var r: Rect2 = wing.rect
		_collide_box(body, xf, Vector3(r.position.x, -depth, r.position.y), Vector3(r.end.x, BuildingPlan.FLOOR, r.end.y))
	for box: AABB in plan.walls:
		_collide_box(body, xf, box.position, box.end)
	for item: Dictionary in plan.furniture:
		_collide_box(body, xf, item.box.position, item.box.end)
	# Couvercles dans l'ordre de Chests.sites (l'étage a ses propres collisions, decks.gd).
	for item: Dictionary in plan.furniture + plan.above:
		if item.kind == "chest":
			# Dedans, le couvercle disparaît avec son coffre ; à ciel ouvert, le coffre reste.
			var reach: float = LID_SIGHT if plan.get("open", false) else minf(LID_SIGHT, display.interior_range)
			_add_lid(chunk, xf * HomeMesh.lid_hinge(item), item.box, reach)
	# Pans de toit (débords compris, dessus au ras de ce qu'on voit : on y marche) et
	# pignons, creux dessous (aucun à ciel ouvert).
	const T := 0.2
	for pan: Dictionary in plan.roof:
		var shape := ConvexPolygonShape3D.new()
		var points := PackedVector3Array()
		for p: Vector3 in pan.corners:
			points.append(p - Vector3(0, T, 0))
			points.append(p)
		shape.points = points
		_collide(body, shape, xf)
	for gable: Dictionary in plan.gables:
		var shape := ConvexPolygonShape3D.new()
		var points := PackedVector3Array()
		var f := FacadeMesh.gable_frame(Transform3D.IDENTITY, gable)
		var half: float = gable.half
		for z: float in [0.0, -T]:
			points.append(f * Vector3(-half, gable.base, z))
			points.append(f * Vector3(half, gable.base, z))
			points.append(f * Vector3(0, gable.base + gable.rise - T, z))
		shape.points = points
		_collide(body, shape, xf)
	lit.append(plan.has("hearth"))
	var fire := Vector3(0, 1.2, 0) # sans âtre : la pluie reste dehors, sans lumière
	if plan.has("hearth"):
		fire = plan.hearth + Vector3(0, 0.35, 0) \
				+ [Vector3.ZERO, Vector3(0, 0, 0.6), Vector3(-0.7, 0, 0), Vector3(0.7, 0, 0)][plan.hearth_side]
	fires.append(xf * fire)


## Un couvercle à part, pour pouvoir le relever.
func _add_lid(chunk: Dictionary, hinge: Transform3D, box: AABB, reach: float) -> void:
	var node := MeshInstance3D.new()
	node.mesh = HomeMesh.chest_lid(box, _solid)
	node.transform = hinge
	node.visibility_range_end = reach
	chunk.node.add_child(node)
	lids.append(node)


## Relève les couvercles des coffres ouverts (numéro -> true), rabaisse les autres.
func set_open_chests(open: Dictionary) -> void:
	for id: int in _open_lids.keys():
		if not open.has(id):
			lids[id].rotate_object_local(Vector3.RIGHT, LID_OPEN)
			_open_lids.erase(id)
	for id: int in open:
		if id < lids.size() and not _open_lids.has(id):
			lids[id].rotate_object_local(Vector3.RIGHT, -LID_OPEN)
			_open_lids[id] = true


## Décor d'un lieu : la collision est la boîte que connaît la simulation.
func _prop(chunk: Dictionary, xf: Transform3D, b: Dictionary) -> void:
	var box := BuildingPlan.prop_box(b)
	HomeMesh.build_prop(chunk.mb, xf, PlaceCatalog.PROPS[b.kind].shape, b.size, b.tint)
	if b.has("span"): # porte de ville : l'arche au-dessus du passage
		HomeMesh.gate_arch(chunk.mb, xf, b.size, b.span)
	_collide_box(chunk.body, xf, box.position, box.end)


func _well(mb: MeshBuilder, body: StaticBody3D, xf: Transform3D, depth: float) -> void:
	mb.cone(xf, Vector3(0, -depth, 0), 1.2, 1.2, depth + 0.9, 8, STONE)
	mb.cone(xf, Vector3(0, 0.9, 0), 0.85, 0.85, 0.02, 8, Color(0.10, 0.20, 0.28))
	for x: float in [-1.05, 1.05]:
		mb.box(xf, Vector3(x - 0.1, 0, -0.1), Vector3(x + 0.1, 2.4, 0.1), WOOD)
	mb.gable(xf, 1.3, 0.8, 2.3, 0.7, TILE, WOOD, 0.2)
	var shape := CylinderShape3D.new()
	shape.radius = 1.2
	shape.height = depth + 0.9
	_collide(body, shape, xf * Transform3D(Basis.IDENTITY, Vector3(0, (0.9 - depth) * 0.5, 0)))


## L'église : nef de pierre, clocher et croix au-dessus de la porte (+z).
func _church(mb: MeshBuilder, body: StaticBody3D, xf: Transform3D, s: Vector3, depth: float) -> void:
	var hx := s.x * 0.5
	var hz := s.z * 0.5
	mb.box(xf, Vector3(-hx, -depth, -hz), Vector3(hx, s.y, hz), CHURCH_WALL)
	mb.gable(xf, hx, hz, s.y, 3.2, SLATE, CHURCH_WALL)
	mb.box(xf, Vector3(-2.0, s.y, hz - 3.6), Vector3(2.0, s.y + 7.0, hz + 0.05), CHURCH_WALL)
	mb.cone(xf, Vector3(0, s.y + 7.0, hz - 1.8), 2.9, 0.0, 6.0, 4, SLATE, PI * 0.25)
	var top := s.y + 13.0
	mb.box(xf, Vector3(-0.14, top - 0.4, hz - 1.9), Vector3(0.14, top + 2.0, hz - 1.7), CHURCH_GOLD)
	mb.box(xf, Vector3(-0.7, top + 1.0, hz - 1.9), Vector3(0.7, top + 1.28, hz - 1.7), CHURCH_GOLD)
	mb.box(xf, Vector3(-1.1, 0, hz), Vector3(1.1, 3.2, hz + 0.12), WOOD_DARK)
	mb.box(xf, Vector3(-0.8, s.y + 3.6, hz + 0.05), Vector3(0.8, s.y + 5.8, hz + 0.14), GLASS)
	for side: float in [-1.0, 1.0]:
		for z: float in [-3.0, 0.5]:
			mb.box(xf, Vector3(side * hx - 0.06, 1.8, z - 0.5), Vector3(side * hx + 0.06, 4.2, z + 0.5), GLASS)
	_collide_box(body, xf, Vector3(-hx, -depth, -hz), Vector3(hx, s.y, hz))


## Créneaux le long de x, au bord z.
func _merlons(mb: MeshBuilder, xf: Transform3D, hx: float, z: float, y: float, color: Color, size := 1.0) -> void:
	var count := maxi(int(2.0 * hx / (size * 2.0)), 1)
	var step := 2.0 * hx / count
	for k in count:
		var x := -hx + (k + 0.5) * step
		mb.box(xf, Vector3(x - size * 0.5, y, z - 0.35), Vector3(x + size * 0.5, y + size * 1.1, z + 0.35), color)


func _wall(mb: MeshBuilder, body: StaticBody3D, xf: Transform3D, s: Vector3, depth: float, tint: float) -> void:
	var hx := s.x * 0.5
	var hz := s.z * 0.5
	var color := STONE.darkened(tint * 0.1)
	mb.box(xf, Vector3(-hx, -depth, -hz), Vector3(hx, s.y, hz), color)
	mb.box(xf, Vector3(-hx, -depth, -hz - 0.25), Vector3(hx, 0.9, hz + 0.25), STONE_DARK)
	mb.box(xf, Vector3(-hx, s.y - 0.35, -hz - 0.2), Vector3(hx, s.y - 0.05, hz + 0.2), STONE_DARK)
	for k in int(s.x / 8.0):
		var x: float = -hx + (k + 0.5) * s.x / int(s.x / 8.0)
		mb.box(xf, Vector3(x - 0.15, s.y * 0.45, -hz - 0.04), Vector3(x + 0.15, s.y * 0.7, hz + 0.04), GLASS)
	var merlon := 1.2 if s.y > 8.0 else 0.75
	if s.y > 8.0: # les remparts des bourgs ont leur parapet dans DeckPlan
		_merlons(mb, xf, hx, hz - 0.2, s.y, color, merlon)
	if s.z > 3.0:
		_merlons(mb, xf, hx, -hz + 0.2, s.y, color, merlon)
	_collide_box(body, xf, Vector3(-hx, -depth, -hz), Vector3(hx, s.y, hz))


func _crown(mb: MeshBuilder, xf: Transform3D, hx: float, hz: float, y: float, size: float) -> void:
	for side in 4:
		var turned := xf * Transform3D(Basis(Vector3.UP, side * PI * 0.5), Vector3.ZERO)
		_merlons(mb, turned, hx if side % 2 == 0 else hz, (hz if side % 2 == 0 else hx) - 0.35, y, STONE, size)


func _flag(mb: MeshBuilder, xf: Transform3D, base: Vector3, height: float) -> void:
	mb.box(xf, base + Vector3(-0.12, 0, -0.12), base + Vector3(0.12, height, 0.12), WOOD_DARK)
	mb.box(xf, base + Vector3(0.12, height - 1.6, -0.05), base + Vector3(2.8, height, 0.05), BANNER)


func _castle_tower(mb: MeshBuilder, body: StaticBody3D, xf: Transform3D, s: Vector3, depth: float) -> void:
	var hx := s.x * 0.5
	var hz := s.z * 0.5
	mb.box(xf, Vector3(-hx, -depth, -hz), Vector3(hx, s.y, hz), STONE)
	mb.box(xf, Vector3(-hx - 0.4, -depth, -hz - 0.4), Vector3(hx + 0.4, 1.4, hz + 0.4), STONE_DARK)
	mb.box(xf, Vector3(-hx - 0.5, s.y - 1.2, -hz - 0.5), Vector3(hx + 0.5, s.y, hz + 0.5), STONE_DARK)
	_crown(mb, xf, hx + 0.5, hz + 0.5, s.y, 1.3)
	mb.cone(xf, Vector3(0, s.y, 0), hx * 0.95, 0.0, 8.0, 4, SLATE, PI * 0.25)
	_flag(mb, xf, Vector3(0, s.y + 7.0, 0), 4.5)
	for side in 4:
		var turned := xf * Transform3D(Basis(Vector3.UP, side * PI * 0.5), Vector3.ZERO)
		for y: float in [6.0, 12.0]:
			mb.box(turned, Vector3(-0.25, y, hz - 0.1), Vector3(0.25, y + 1.8, hz + 0.08), GLASS)
	_collide_box(body, xf, Vector3(-hx, -depth, -hz), Vector3(hx, s.y, hz))


## La base pleine ; galerie, sommet et escaliers : voir DeckPlan.
func _town_tower(mb: MeshBuilder, body: StaticBody3D, xf: Transform3D, s: Vector3, depth: float) -> void:
	var hx := s.x * 0.5
	var hz := s.z * 0.5
	const WALK: float = DeckPlan.WALL.height
	mb.box(xf, Vector3(-hx, -depth, -hz), Vector3(hx, WALK, hz), STONE)
	mb.box(xf, Vector3(-hx - 0.3, WALK - 0.6, -hz - 0.3), Vector3(hx + 0.3, WALK - 0.02, hz + 0.3), STONE_DARK)
	mb.box(xf, Vector3(-0.2, 2.0, hz - 0.1), Vector3(0.2, 3.2, hz + 0.08), GLASS)
	_collide_box(body, xf, Vector3(-hx, -depth, -hz), Vector3(hx, WALK, hz))


func _gate(mb: MeshBuilder, body: StaticBody3D, xf: Transform3D, s: Vector3, depth: float) -> void:
	var hx := s.x * 0.5
	var hz := s.z * 0.5
	const OPEN_X := 3.2
	const OPEN_H := 8.0
	for side: float in [-1.0, 1.0]:
		var lo := Vector3(minf(side * OPEN_X, side * hx), -depth, -hz)
		var hi := Vector3(maxf(side * OPEN_X, side * hx), s.y, hz)
		mb.box(xf, lo, hi, STONE)
		_collide_box(body, xf, lo, hi)
		# Pilastres et bannières côté extérieur.
		mb.box(xf, Vector3(side * 5.3 - 1.4, -depth, hz), Vector3(side * 5.3 + 1.4, 2.0, hz + 0.6), STONE_DARK)
		mb.box(xf, Vector3(side * 5.2 - 0.8, 5.0, hz), Vector3(side * 5.2 + 0.8, 11.0, hz + 0.15), BANNER)
	mb.box(xf, Vector3(-OPEN_X, OPEN_H, -hz), Vector3(OPEN_X, s.y, hz), STONE)
	_collide_box(body, xf, Vector3(-OPEN_X, OPEN_H, -hz), Vector3(OPEN_X, s.y, hz))
	# Encadrement de l'arche.
	for side: float in [-1.0, 1.0]:
		mb.box(xf, Vector3(side * OPEN_X - 0.45, 0, hz - 0.1), Vector3(side * OPEN_X + 0.45, OPEN_H, hz + 0.3), STONE_DARK)
		# Corbeaux qui adoucissent les coins de l'arche.
		mb.hexa(xf, _ordered(side * OPEN_X, side * (OPEN_X - 0.05), 6.4, hz),
				_ordered(side * OPEN_X, side * (OPEN_X - 1.6), OPEN_H, hz), STONE_DARK)
	mb.box(xf, Vector3(-OPEN_X - 0.45, OPEN_H, hz - 0.1), Vector3(OPEN_X + 0.45, OPEN_H + 0.8, hz + 0.3), STONE_DARK)
	mb.box(xf, Vector3(-hx - 0.3, s.y - 0.8, -hz - 0.3), Vector3(hx + 0.3, s.y, hz + 0.3), STONE_DARK)
	_crown(mb, xf, hx + 0.3, hz + 0.3, s.y, 1.1)
	# Les deux battants, chacun sur son pivot.
	for side: float in [-1.0, 1.0]:
		var pivot := Node3D.new()
		pivot.name = "Battant"
		pivot.transform = xf * Transform3D(Basis.IDENTITY, Vector3(side * OPEN_X, 0, 1.6))
		pivot.set_meta("open", pivot.rotation.y - side * DOOR_ANGLE)
		var leaf := MeshBuilder.new()
		var inner := -side * OPEN_X
		var x0 := minf(0.0, inner)
		var x1 := maxf(0.0, inner)
		leaf.box(Transform3D.IDENTITY, Vector3(x0 + 0.02, 0.05, -0.25), Vector3(x1 - 0.02, OPEN_H, 0.25), WOOD)
		for k in range(1, 5):
			var x := x0 + k * (x1 - x0) / 5.0
			leaf.box(Transform3D.IDENTITY, Vector3(x - 0.04, 0.05, 0.25), Vector3(x + 0.04, OPEN_H, 0.28), WOOD_DARK)
		for y: float in [1.0, 4.0, 6.8]:
			leaf.box(Transform3D.IDENTITY, Vector3(x0 + 0.02, y, -0.33), Vector3(x1 - 0.02, y + 0.35, 0.35), Color(0.22, 0.22, 0.25))
		var node := MeshInstance3D.new()
		node.mesh = leaf.mesh(_built)
		pivot.add_child(node)
		add_child(pivot)
		_doors.append(pivot)
	_door_shapes.append(_collide_box(body, xf, Vector3(-OPEN_X, -depth, 1.35), Vector3(OPEN_X, OPEN_H, 1.85)))


## Quatre coins (-x-z, +x-z, +x+z, -x+z) d'un rectangle entre a et b.
func _ordered(a: float, b: float, y: float, hz: float) -> Array:
	var x0 := minf(a, b)
	var x1 := maxf(a, b)
	return [Vector3(x0, y, hz - 0.3), Vector3(x1, y, hz - 0.3), Vector3(x1, y, hz + 0.2), Vector3(x0, y, hz + 0.2)]


## La salle du trône (throne_hall.gd) : quatre murs à ciel ouvert, une porte sur +z qui
## s'ouvre avec celles du château, et une tour ronde à chaque coin, dehors.
func _keep(mb: MeshBuilder, body: StaticBody3D, xf: Transform3D, s: Vector3, depth: float) -> void:
	const HALF := ThroneHall.HALF
	const OUTER := ThroneHall.OUTER
	const HIGH := ThroneHall.HEIGHT
	const DOOR := ThroneHall.DOOR_HALF
	const DOOR_H := ThroneHall.DOOR_HEIGHT
	var boxes := ThroneHall.walls()
	var throne: AABB = boxes.pop_back()
	for box: AABB in boxes:
		# Le linteau ne descend pas en fondation.
		var low := box.position - Vector3(0, depth if box.position.y == 0.0 else 0.0, 0)
		mb.box(xf, low, box.end, STONE)
		_collide_box(body, xf, low, box.end)
	# Créneaux, dallage et couronnement sombre.
	for side in 4:
		var turned := xf * Transform3D(Basis(Vector3.UP, side * PI * 0.5), Vector3.ZERO)
		_merlons(mb, turned, OUTER, OUTER - 0.4, HIGH, STONE, 1.2)
		_merlons(mb, turned, HALF, HALF + 0.4, HIGH, STONE_DARK, 0.8)
		mb.box(turned, Vector3(-OUTER, HIGH - 0.45, HALF - 0.15), Vector3(OUTER, HIGH - 0.05, HALF), STONE_DARK)
		for x: float in [-11.0, 11.0]:
			mb.box(turned, Vector3(x - 0.3, 3.0, OUTER), Vector3(x + 0.3, 5.5, OUTER + 0.06), GLASS)
		if side == 0:
			continue # le mur de la porte n'a pas de bannières intérieures
		for x: float in [-9.0, 9.0]:
			mb.box(turned, Vector3(x - 1.0, 3.2, HALF - 0.12), Vector3(x + 1.0, 8.6, HALF - 0.02), BANNER)
	const TILE_SIDE := 3.0
	var count := roundi(HALF * 2.0 / TILE_SIDE)
	for ix in count:
		for iz in count:
			var x := -HALF + ix * TILE_SIDE
			var z := -HALF + iz * TILE_SIDE
			mb.quad(xf * Vector3(x, 0.012, z + TILE_SIDE), xf * Vector3(x + TILE_SIDE, 0.012, z + TILE_SIDE),
					xf * Vector3(x + TILE_SIDE, 0.012, z), xf * Vector3(x, 0.012, z),
					STONE.darkened(0.28 if (ix + iz) % 2 == 0 else 0.4))
	# Le trône, sur son dossier.
	var at := throne.position
	mb.box(xf, at, at + Vector3(throne.size.x, 1.0, throne.size.z), STONE_DARK)
	mb.box(xf, at + Vector3(0, 1.0, 0), at + Vector3(throne.size.x, throne.size.y, 0.35), BANNER)
	for x: float in [0.0, throne.size.x - 0.3]:
		mb.box(xf, at + Vector3(x, 1.0, 0.35), at + Vector3(x + 0.3, 1.6, throne.size.z), WOOD_DARK)
	_collide_box(body, xf, throne.position, throne.end)
	# Braseros aux quatre coins : des repères pour s'orienter pendant le combat.
	for x: float in [-HALF + 0.9, HALF - 0.9]:
		for z: float in [-HALF + 0.9, HALF - 0.9]:
			mb.cone(xf, Vector3(x, 0, z), 0.25, 0.4, 1.3, 6, STONE_DARK)
			mb.cone(xf, Vector3(x, 1.3, z), 0.35, 0.0, 0.7, 5, Color(1.0, 0.55, 0.12))
	# La porte : encadrement dehors, et deux battants qui s'ouvrent vers la cour.
	for side: float in [-1.0, 1.0]:
		mb.box(xf, Vector3(side * DOOR - 0.45, 0, OUTER - 0.1), Vector3(side * DOOR + 0.45, DOOR_H, OUTER + 0.35), STONE_DARK)
		var pivot := Node3D.new()
		pivot.name = "BattantSalle"
		pivot.transform = xf * Transform3D(Basis.IDENTITY, Vector3(side * DOOR, 0, ThroneHall.door().get_center().z))
		pivot.set_meta("open", pivot.rotation.y - side * DOOR_ANGLE)
		var leaf := MeshBuilder.new()
		var x0 := minf(0.0, -side * DOOR)
		var x1 := maxf(0.0, -side * DOOR)
		leaf.box(Transform3D.IDENTITY, Vector3(x0 + 0.02, 0.05, -0.25), Vector3(x1 - 0.02, DOOR_H, 0.25), WOOD_DARK)
		for y: float in [1.0, 3.6, 6.0]:
			leaf.box(Transform3D.IDENTITY, Vector3(x0 + 0.02, y, -0.33), Vector3(x1 - 0.02, y + 0.35, 0.33), Color(0.22, 0.22, 0.25))
		var node := MeshInstance3D.new()
		node.mesh = leaf.mesh(_built)
		pivot.add_child(node)
		add_child(pivot)
		_doors.append(pivot)
	mb.box(xf, Vector3(-DOOR - 0.45, DOOR_H, OUTER - 0.1), Vector3(DOOR + 0.45, DOOR_H + 0.8, OUTER + 0.35), STONE_DARK)
	_door_shapes.append(_collide_box(body, xf, ThroneHall.door().position, ThroneHall.door().end))
	for x: float in [-s.x * 0.5, s.x * 0.5]:
		for z: float in [-s.z * 0.5, s.z * 0.5]:
			const R := IslandData.TURRET_RADIUS
			var top := s.y + IslandData.TURRET_RISE
			mb.cone(xf, Vector3(x, -depth, z), R, R, depth + top, 8, STONE)
			mb.cone(xf, Vector3(x, top, z), R + 1.0, 0.0, 9.0, 8, SLATE)
			var shape := CylinderShape3D.new()
			shape.radius = R
			shape.height = top + depth
			_collide(body, shape, xf * Transform3D(Basis.IDENTITY, Vector3(x, (top - depth) * 0.5, z)))
	_flag(mb, xf, Vector3(-s.x * 0.5, s.y + IslandData.TURRET_RISE + 8.0, -s.z * 0.5), 5.0)


# --- Ponts ------------------------------------------------------------------

func _build_bridges() -> void:
	for bridge in data.bridges:
		var pos: Vector3 = bridge.pos
		var xf := Transform3D(Basis(Vector3.UP, bridge.rot), pos)
		var chunk := _chunk(pos)
		var mb: MeshBuilder = chunk.mb
		var body: StaticBody3D = chunk.body
		var half: float = bridge.length * 0.5
		const W := IslandData.BRIDGE_HALF_WIDTH
		mb.box(xf, Vector3(-half, -0.45, -W), Vector3(half, 0, W), WOOD)
		_collide_box(body, xf, Vector3(-half, -0.45, -W), Vector3(half, 0, W))
		for k in int(bridge.length / 1.6):
			var x := -half + 0.8 + k * 1.6
			mb.box(xf, Vector3(x - 0.06, 0, -W), Vector3(x + 0.06, 0.025, W), WOOD_DARK)
		for z: float in [-W + 0.12, W - 0.12]:
			mb.box(xf, Vector3(-half, 0.95, z - 0.1), Vector3(half, 1.15, z + 0.1), WOOD_DARK)
			var posts := maxi(int(bridge.length / 3.5), 2)
			for k in posts + 1:
				var x: float = -half + k * bridge.length / posts
				mb.box(xf, Vector3(x - 0.14, -0.4, z - 0.14), Vector3(x + 0.14, 1.15, z + 0.14), WOOD_DARK)
			_collide_box(body, xf, Vector3(-half, 0, z - 0.12), Vector3(half, 1.15, z + 0.12))
		for x: float in [-half * WaterSettings.PIER_AT, half * WaterSettings.PIER_AT]:
			var p := xf * Vector3(x, 0, 0)
			var low := data.height_at(p.x, p.z) - pos.y - 0.6
			if low < -0.5:
				mb.box(xf, Vector3(x - WaterSettings.PIER_HALF, low, -W + 0.2),
						Vector3(x + WaterSettings.PIER_HALF, -0.4, W - 0.2), STONE_DARK)
		# Rampes aux deux bouts, jusqu'au sol.
		for side: float in [-1.0, 1.0]:
			var ramp := data.bridge_ramp(bridge, side)
			var run := ramp.x
			var rise := ramp.y
			var x0 := side * half
			var x1 := side * (half + run)
			var bottom := [Vector3(minf(x0, x1), (rise if side < 0 else 0.0) - 1.2, -W), Vector3(maxf(x0, x1), (rise if side > 0 else 0.0) - 1.2, -W),
					Vector3(maxf(x0, x1), (rise if side > 0 else 0.0) - 1.2, W), Vector3(minf(x0, x1), (rise if side < 0 else 0.0) - 1.2, W)]
			var top: Array = []
			for v: Vector3 in bottom:
				top.append(v + Vector3(0, 1.2, 0))
			mb.hexa(xf, bottom, top, DIRT.darkened(0.1))
			var shape := ConvexPolygonShape3D.new()
			shape.points = PackedVector3Array(bottom + top)
			_collide(body, shape, xf)


# --- Végétation et rochers --------------------------------------------------

## Axe du tronc du palmier : droit au pied (comme sa collision), puis courbé vers +x.
static func _palm_axis(y: float) -> Vector3:
	var u := maxf(y, 0.0) / PALM_HEIGHT
	return Vector3(PALM_LEAN * u * u, y, 0)


static func _palm(mb: MeshBuilder, detail: bool) -> void:
	var bark := Color(0.56, 0.40, 0.24)
	var sides := 7 if detail else 4
	var count := 9 if detail else 3
	# Chaque anneau s'évase puis le suivant repart plus étroit ; un rebord les raccorde.
	var ys := PackedFloat32Array([-0.6]) # le pied s'enfonce dans le sol
	for k in count + 1:
		ys.append(PALM_HEIGHT * k / count)
	var last: Array[Vector3] = []
	for k in ys.size() - 1:
		var narrow := lerpf(0.33, 0.18, maxf(ys[k], 0.0) / PALM_HEIGHT)
		var wide := lerpf(0.33, 0.18, ys[k + 1] / PALM_HEIGHT) * 1.09
		var low := _palm_ring(ys[k], 0.44 if k == 0 else narrow, sides)
		var high := _palm_ring(ys[k + 1], 0.40 if k == 0 else wide, sides)
		var tone := bark.darkened(0.12 * (k % 2))
		for j in sides:
			var l := (j + 1) % sides
			mb.quad(low[j], low[l], high[l], high[j], tone)
			if not last.is_empty():
				mb.quad(last[j], last[l], low[l], low[j], tone)
		last = high
	var top := _palm_axis(PALM_HEIGHT)
	for j in sides:
		mb.tri(last[j], last[(j + 1) % sides], top + Vector3(0, 0.15, 0), bark.darkened(0.2))
	var leaf := Color(0.27, 0.58, 0.20)
	var fronds := 8 if detail else 6
	for k in fronds:
		var high := k % 2 == 1
		_frond(mb, top, k * TAU / fronds + 0.3, 2.9 if high else 3.4, 1.5 if high else 0.6,
				leaf.lightened(0.10) if high else leaf, 5 if detail else 3)
	if not detail:
		return
	mb.blob(top + Vector3(0, 0.08, 0), Vector3(0.3, 0.36, 0.3), Color(0.40, 0.50, 0.18))
	for k in 4:
		var a := k * TAU / 4.0 + 0.7
		mb.blob(top + Vector3(cos(a) * 0.28, -0.3 - 0.08 * (k % 2), sin(a) * 0.28), Vector3.ONE * 0.2,
				Color(0.36, 0.23, 0.12).lightened(0.08 * (k % 2)))


static func _palm_ring(y: float, radius: float, sides: int) -> Array[Vector3]:
	var centre := _palm_axis(y)
	var up := (_palm_axis(y + 0.05) - _palm_axis(y - 0.05)).normalized()
	var u := up.cross(Vector3.BACK).normalized()
	var v := up.cross(u)
	var ring: Array[Vector3] = []
	for j in sides:
		var a := j * TAU / sides
		ring.append(centre + (u * cos(a) + v * sin(a)) * radius)
	return ring


## Palme : nervure arquée qui part du sommet, folioles en dents de scie, visible des deux côtés.
static func _frond(mb: MeshBuilder, top: Vector3, angle: float, length: float, rise: float, color: Color, steps: int) -> void:
	var out := Vector3(cos(angle), 0, sin(angle))
	var side := Vector3(-out.z, 0, out.x)
	var spine: Array[Vector3] = []
	for k in steps + 1:
		var u := float(k) / steps
		spine.append(top + out * length * u + Vector3(0, rise * 2.0 * u - (rise + 1.3) * u * u, 0))
	for k in steps:
		var a := spine[k]
		var b := spine[k + 1]
		var w := 0.7 * (1.0 - 0.55 * float(k) / steps)
		var end := 1.0 - float(k + 1) / (steps + 1)
		for s: float in [-1.0, 1.0]:
			# Limbe continu, en dents de scie : chaque dent dépasse vers le bout et retombe.
			var inner := a + side * s * w * 0.45 * (1.0 if k > 0 else 0.0) - Vector3(0, w * 0.15, 0)
			var point := a.lerp(b, 1.15) + side * s * w * (0.5 + end * 0.6) - Vector3(0, w * 0.4, 0)
			# Dessus clair, dessous sombre : le sens des triangles dépend du côté.
			var under := color.darkened(0.15)
			for t: Array in [[a, b, point], [a, point, inner]]:
				var p1: Vector3 = t[1] if s < 0.0 else t[2]
				var p2: Vector3 = t[2] if s < 0.0 else t[1]
				mb.tri(t[0], p1, p2, color if s > 0.0 else color.darkened(0.07))
				mb.tri(t[0], p2, p1, under)


## level : 0 de près, 1 à moyenne distance, 2 au loin. Les trois ont la même silhouette.
func _tree_mesh(kind: String, level: int) -> ArrayMesh:
	var mb := MeshBuilder.new()
	var id := Transform3D.IDENTITY
	var bark := Color(0.43, 0.29, 0.17)
	match kind:
		"oak":
			var leaf := Color(0.34, 0.55, 0.20)
			if level < 2:
				mb.cone(id, Vector3.ZERO, 0.42, 0.28, 3.0, 5, bark)
				if level == 0: # racines et maîtresses branches
					for k in 4:
						var out := Transform3D(Basis(Vector3.UP, k * 1.7), Vector3.ZERO)
						mb.hexa(out, [Vector3(-0.12, -0.2, 0.2), Vector3(0.12, -0.2, 0.2), Vector3(0.09, -0.2, 0.85), Vector3(-0.09, -0.2, 0.85)],
								[Vector3(-0.08, 0.7, 0.2), Vector3(0.08, 0.7, 0.2), Vector3(0.04, 0.0, 0.8), Vector3(-0.04, 0.0, 0.8)], bark.darkened(0.12))
				var from := mb.verts.size()
				mb.blob(Vector3(0, 4.3, 0), Vector3(2.7, 2.1, 2.7), leaf, 0.12, 3)
				mb.blob(Vector3(1.0, 5.6, 0.4), Vector3(1.8, 1.5, 1.8), leaf.lightened(0.08), 0.12, 5)
				if level == 0: # masses de feuillage qui cassent la boule
					mb.blob(Vector3(-1.5, 4.9, 0.9), Vector3(1.45, 1.15, 1.45), leaf.lightened(0.05), 0.16, 6)
					mb.blob(Vector3(-0.7, 4.0, -1.9), Vector3(1.4, 1.1, 1.3), leaf.darkened(0.06), 0.16, 7)
					mb.blob(Vector3(1.9, 3.9, -0.8), Vector3(1.3, 1.05, 1.4), leaf.darkened(0.03), 0.16, 8)
					mb.blob(Vector3(0.9, 3.7, 1.9), Vector3(1.35, 1.0, 1.2), leaf, 0.16, 9)
				_shade_leaves(mb, from, 2.4, 6.8)
			else:
				mb.cone(id, Vector3(0, 2.2, 0), 2.7, 2.0, 2.5, 4, leaf)
				mb.cone(id, Vector3(0, 4.7, 0), 2.0, 0.0, 2.0, 4, leaf.lightened(0.08))
		"pine":
			var leaf := Color(0.17, 0.40, 0.27)
			if level == 0:
				mb.cone(id, Vector3.ZERO, 0.35, 0.2, 2.0, 5, bark)
				var from := mb.verts.size()
				for k in PINE_TIERS.size():
					var tier: Vector3 = PINE_TIERS[k]
					_pine_tier(mb, tier.x, tier.y, tier.z, leaf.lightened(0.03 * k), k * 0.37)
				_shade_leaves(mb, from, 1.2, 8.0)
			elif level == 1:
				mb.cone(id, Vector3.ZERO, 0.35, 0.2, 2.0, 5, bark)
				var from := mb.verts.size()
				mb.cone(id, Vector3(0, 1.6, 0), 2.4, 0.0, 3.4, 6, leaf)
				mb.cone(id, Vector3(0, 3.4, 0), 1.9, 0.0, 3.0, 6, leaf.lightened(0.05), 0.5)
				mb.cone(id, Vector3(0, 5.2, 0), 1.35, 0.0, 2.8, 6, leaf.lightened(0.10), 1.0)
				_shade_leaves(mb, from, 1.2, 8.0)
			else:
				mb.cone(id, Vector3(0, 1.4, 0), 2.3, 0.0, 6.5, 4, leaf)
		"palm":
			_palm(mb, level < 2)
		"rock":
			var grey := Color(0.54, 0.51, 0.48)
			mb.blob(Vector3(0, 0.5, 0), Vector3(1.6, 1.1, 1.3), grey, 0.28, 11)
			if level < 2:
				mb.blob(Vector3(1.2, 0.2, 0.5), Vector3(0.7, 0.55, 0.7), grey.darkened(0.08), 0.3, 12)
	# Au loin et pour les rochers : la matière unie, sans vent.
	return mb.mesh(_leaves if level < 2 and kind != "rock" and _leaves != null else _solid)


## Un étage de sapin : branches en pointe qui retombent, creux entre elles.
static func _pine_tier(mb: MeshBuilder, y: float, radius: float, rise: float, color: Color, turn: float) -> void:
	const POINTS := 9
	var top := Vector3(0, y + rise, 0)
	var heart := Vector3(0, y + 0.35, 0)
	for k in POINTS:
		var a := turn + TAU * k / POINTS
		var half := PI / POINTS
		var reach := radius * (1.0 + 0.10 * sin(k * 2.3 + turn * 5.0))
		var tip := Vector3(cos(a) * reach, y - 0.12, sin(a) * reach)
		var left := Vector3(cos(a - half), 0, sin(a - half)) * radius * 0.74 + Vector3.UP * (y + 0.22)
		var right := Vector3(cos(a + half), 0, sin(a + half)) * radius * 0.74 + Vector3.UP * (y + 0.22)
		mb.tri(top, tip, left, color)
		mb.tri(top, right, tip, color)
		mb.tri(heart, left, tip, color.darkened(0.35))
		mb.tri(heart, tip, right, color.darkened(0.35))


## Feuillage plus sombre en bas et dessous, plus clair en haut : du volume sans ombre à calculer.
static func _shade_leaves(mb: MeshBuilder, from: int, low: float, high: float) -> void:
	for v in range(from, mb.verts.size()):
		var up := clampf(inverse_lerp(low, high, mb.verts[v].y), 0.0, 1.0)
		var shade := lerpf(LEAF_SHADE.x, LEAF_SHADE.y, up * 0.75 + (mb.normals[v].y * 0.5 + 0.5) * 0.25)
		var c := mb.colors[v]
		mb.colors[v] = Color(c.r * shade * (1.0 + 0.10 * up), c.g * shade, c.b * shade, c.a)


func _build_vegetation() -> void:
	var root := Node3D.new()
	root.name = "Vegetation"
	add_child(root)
	var groups := {} # [kind, Vector2i] -> liste d'arbres
	for t in data.trees:
		var key := [t.kind, Vector2i(floori(t.pos.x / PROP_CHUNK), floori(t.pos.z / PROP_CHUNK))]
		if not groups.has(key):
			groups[key] = []
		groups[key].append(t)
	var meshes := {} # sorte -> formes, de près à loin
	for kind: String in ["oak", "pine", "palm", "rock"]:
		meshes[kind] = [_tree_mesh(kind, 0), _tree_mesh(kind, 1), _tree_mesh(kind, 2)]
	# Bornes des trois formes ; palmiers et rochers n'en ont que deux.
	var fine: bool = display.tree_near > 0.0
	var reach := [0.0, display.tree_near + PROP_CHUNK * 0.71 if fine else 0.0, display.tree_detail, 0.0]
	var trunk_shapes := {}
	for key: Array in groups:
		var kind: String = key[0]
		var cell: Vector2i = key[1]
		var list: Array = groups[key]
		var centre := Vector3((cell.x + 0.5) * PROP_CHUNK, 0, (cell.y + 0.5) * PROP_CHUNK)
		for t: Dictionary in list:
			centre.y += t.pos.y / list.size()
		var two: bool = kind == "palm" or kind == "rock"
		for level in 3:
			if (two and level == 1) or (not two and level == 0 and not fine):
				continue
			var multi := MultiMesh.new()
			multi.transform_format = MultiMesh.TRANSFORM_3D
			multi.use_colors = true
			multi.mesh = meshes[kind][level]
			multi.instance_count = list.size()
			for k in list.size():
				var t: Dictionary = list[k]
				var basis := Basis(Vector3.UP, t.rot).scaled(Vector3.ONE * t.scale)
				multi.set_instance_transform(k, Transform3D(basis, t.pos - centre))
				multi.set_instance_color(k, _tree_tint(kind, t))
			var node := MultiMeshInstance3D.new()
			node.multimesh = multi
			node.position = centre
			node.visibility_range_begin = reach[level]
			node.visibility_range_end = reach[2 if two and level == 0 else level + 1]
			if level == 2:
				node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(node)
		for t: Dictionary in list:
			# Une forme par type et par taille arrondie : l'échelle est dans la forme.
			var size := snappedf(t.scale, 0.1)
			var id := [kind, size]
			if not trunk_shapes.has(id):
				var shape := CylinderShape3D.new()
				shape.radius = (IslandData.ROCK_RADIUS if kind == "rock" else IslandData.TRUNK_RADIUS) * size
				shape.height = (2.0 if kind == "rock" else 4.0) * size
				trunk_shapes[id] = shape
			var shape: CylinderShape3D = trunk_shapes[id]
			var lift := 0.35 * size if kind == "rock" else shape.height * 0.5
			_collide(_chunk(t.pos).body, shape, Transform3D(Basis.IDENTITY, t.pos + Vector3(0, lift, 0)))


## Teinte d'un arbre : celle de son bosquet, parfois la sienne, plus une clarté propre.
static func _tree_tint(kind: String, t: Dictionary) -> Color:
	var tints: Array = TREE_TINTS[kind]
	var grove := Vector2i((Vector2(t.pos.x, t.pos.z) / TREE_GROVE).floor())
	var pick := hash(grove)
	if fposmod(t.rot * 3.77, 1.0) < 0.3: # quelques isolés
		pick = int(t.rot * 1000.0)
	var tint: Color = tints[posmod(pick, tints.size())]
	var shade := 0.86 + 0.26 * fposmod(t.rot * 7.31, 1.0)
	return Color(tint.r * shade, tint.g * shade, tint.b * shade * 0.95)


## Trois boules cabossées ; assez haut et touffu pour cacher un homme debout.
func _bush_mesh(detail: bool) -> ArrayMesh:
	var mb := MeshBuilder.new()
	var leaf := Color(0.30, 0.50, 0.19)
	if detail:
		mb.blob(Vector3(0, 0.95, 0), Vector3(1.45, 1.25, 1.45), leaf, 0.14, 21)
		mb.blob(Vector3(0.75, 0.65, 0.55), Vector3(1.0, 0.85, 1.0), leaf.darkened(0.10), 0.16, 22)
		mb.blob(Vector3(-0.8, 0.7, 0.35), Vector3(0.95, 0.9, 0.95), leaf.lightened(0.07), 0.16, 23)
		mb.blob(Vector3(0.1, 0.65, -0.85), Vector3(1.0, 0.85, 0.9), leaf.darkened(0.05), 0.16, 24)
		mb.blob(Vector3(-0.1, 1.65, 0.05), Vector3(0.85, 0.65, 0.85), leaf.lightened(0.12), 0.14, 25)
	else:
		mb.blob(Vector3(0, 0.9, 0), Vector3(1.6, 1.35, 1.6), leaf, 0.14, 21)
	return mb.mesh(bush_material)


func _build_bushes() -> void:
	bush_material = ShaderMaterial.new()
	bush_material.shader = BushShader
	var root := Node3D.new()
	root.name = "Buissons"
	add_child(root)
	var groups := {}
	for bush in data.bushes:
		var key := Vector2i(floori(bush.pos.x / BUSH_CHUNK), floori(bush.pos.z / BUSH_CHUNK))
		if not groups.has(key):
			groups[key] = []
		groups[key].append(bush)
	var near := _bush_mesh(true)
	var far := _bush_mesh(false)
	for key: Vector2i in groups:
		var list: Array = groups[key]
		var centre := Vector3((key.x + 0.5) * BUSH_CHUNK, 0, (key.y + 0.5) * BUSH_CHUNK)
		for bush: Dictionary in list:
			centre.y += bush.pos.y / list.size()
		for detail: bool in [true, false]:
			var multi := MultiMesh.new()
			multi.transform_format = MultiMesh.TRANSFORM_3D
			multi.use_colors = true
			multi.mesh = near if detail else far
			multi.instance_count = list.size()
			for k in list.size():
				var bush: Dictionary = list[k]
				var basis := Basis(Vector3.UP, bush.rot).scaled(Vector3.ONE * bush.scale)
				multi.set_instance_transform(k, Transform3D(basis, bush.pos - centre))
				var shade := 0.85 + 0.25 * fposmod(bush.rot * 5.17, 1.0)
				multi.set_instance_color(k, Color(shade, shade, shade * 0.9))
			var node := MultiMeshInstance3D.new()
			node.multimesh = multi
			node.position = centre
			if detail:
				node.visibility_range_end = display.bush_detail
			else:
				node.visibility_range_begin = display.bush_detail
				node.visibility_range_end = display.bush_range
				node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(node)


## night : de 0 (jour) à 1 (nuit).
func set_night(night: float) -> void:
	_ground.set_shader_parameter("lift", night * Style.NIGHT_LIFT)
	if _lawn != null:
		_lawn.set_shader_parameter("lift", night * Style.NIGHT_LIFT)


## wind : de 0 (calme) à 1 (grand vent), d'après la météo.
func set_wind(wind: float) -> void:
	if absf(wind - _wind) < 0.01:
		return
	_wind = wind
	bush_material.set_shader_parameter("sway_amount", Surface.sway("bush", wind))
	grass_material.set_shader_parameter("sway_amount", Surface.sway("grass", wind))
	crop_material.set_shader_parameter("sway_amount", Surface.sway("crops", wind))
	if _tufts != null:
		_leaves.set_shader_parameter("amplitude", Surface.sway("trees", wind))
		_tufts.set_shader_parameter("amplitude", Surface.sway("tufts", wind))
		_lawn.set_shader_parameter("amplitude", Surface.sway("tufts", wind))


## Feuillages qui s'ouvrent autour du joueur, chez lui seulement.
func set_viewer(pos: Vector3) -> void:
	bush_material.set_shader_parameter("viewer", pos)
	grass_material.set_shader_parameter("viewer", pos)
	crop_material.set_shader_parameter("viewer", pos)
	_leaves.set_shader_parameter("viewer", pos)
	_details.update(pos)


# --- Hautes herbes -----------------------------------------------------------

## Une touffe : brins penchés, assez hauts pour couvrir un homme accroupi.
func _grass_mesh(blades: int, width: float) -> ArrayMesh:
	var mb := MeshBuilder.new()
	var draw := RandomNumberGenerator.new()
	draw.seed = 31
	var foot := Color(0.34, 0.47, 0.17)
	var tip := Color(0.74, 0.73, 0.34)
	for k in blades:
		var at := Vector2.from_angle(k * 2.4) * IslandData.GRASS_RADIUS * sqrt((k + 0.5) / blades)
		var base := Vector3(at.x, -0.15, at.y)
		var side := Vector3(width, 0, 0).rotated(Vector3.UP, draw.randf() * TAU)
		var top := base + Vector3(draw.randf_range(-0.3, 0.3), draw.randf_range(1.0, 1.45),
				draw.randf_range(-0.3, 0.3))
		var shade := draw.randf_range(0.85, 1.1)
		mb.shaded_tri(base - side, base + side, top, foot * shade, foot * shade, tip * shade)
	for i in mb.normals.size():
		mb.normals[i] = Vector3.UP
	return mb.mesh(grass_material)


func _build_grass() -> void:
	grass_material = _plant_material()
	_plant(data.grass, [_grass_mesh(GRASS_BLADES[0], 0.05), _grass_mesh(GRASS_BLADES[1], 0.12)],
			display.grass_range)


## Les champs restent dessinés jusqu'à l'horizon.
func _build_crops() -> void:
	crop_material = _plant_material()
	for kind: String in CropPlan.CROPS:
		_plant(data.crops.filter(func(patch: Dictionary) -> bool: return patch.kind == kind),
				[CropMesh.near(kind, crop_material), CropMesh.far(kind, crop_material)], 0.0)


static func _plant_material() -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = BushShader
	material.set_shader_parameter("keep_normal", true)
	return material


## Touffes d'une même sorte, par morceaux : meshes, de près puis de loin ; reach : portée du
## dessin (0 : sans limite).
func _plant(patches: Array, meshes: Array, reach: float) -> void:
	var groups := {}
	for patch: Dictionary in patches:
		var key := Vector2i(floori(patch.pos.x / BUSH_CHUNK), floori(patch.pos.z / BUSH_CHUNK))
		if not groups.has(key):
			groups[key] = []
		groups[key].append(patch)
	for key: Vector2i in groups:
		var list: Array = groups[key]
		var centre := Vector3((key.x + 0.5) * BUSH_CHUNK, 0, (key.y + 0.5) * BUSH_CHUNK)
		for patch: Dictionary in list:
			centre.y += patch.pos.y / list.size()
		for level in 2:
			var multi := MultiMesh.new()
			multi.transform_format = MultiMesh.TRANSFORM_3D
			multi.mesh = meshes[level]
			multi.instance_count = list.size()
			for k in list.size():
				var patch: Dictionary = list[k]
				var basis := Basis(Vector3.UP, patch.rot).scaled(Vector3.ONE * patch.scale)
				multi.set_instance_transform(k, Transform3D(basis, patch.pos - centre))
			var node := MultiMeshInstance3D.new()
			node.multimesh = multi
			node.position = centre
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			node.visibility_range_begin = 0.0 if level == 0 else display.grass_detail
			node.visibility_range_end = display.grass_detail if level == 0 else reach
			add_child(node)


# --- Carte ------------------------------------------------------------------

## Carte vue de dessus : un pixel par point de grille.
static func map_image(island) -> Image:
	var d: IslandData = island
	var marks := _ground_marks(d)
	var img := Image.create_empty(N, N, false, Image.FORMAT_RGB8)
	var light := Vector3(-0.6, 0.7, -0.4).normalized()
	var heights := d.heights.duplicate() # vu du ciel : les montagnes creusées sont entières
	for i: int in d.caps:
		heights[i] = d.caps[i]
	for iz in N:
		for ix in N:
			var i := iz * N + ix
			var h := heights[i]
			var dx := heights[iz * N + mini(ix + 1, N - 1)] - heights[iz * N + maxi(ix - 1, 0)]
			var dz := heights[mini(iz + 1, N - 1) * N + ix] - heights[maxi(iz - 1, 0) * N + ix]
			var normal := Vector3(-dx, 2.0 * CELL, -dz).normalized()
			var c: Color
			if h < 0.0:
				c = Color(0.36, 0.73, 0.74).lerp(Color(0.10, 0.30, 0.50), clampf(-h / 10.0, 0.0, 1.0))
			else:
				c = CaveMesh.ROCK if d.caps.has(i) else _ground_color(d, marks, i, h, normal.y)
				var shade := clampf(1.0 + (normal.dot(light) - light.y) * 0.9, 0.6, 1.3)
				c = Color(c.r * shade, c.g * shade, c.b * shade)
				if marks[i] > 40 and marks[i] < 255:
					c = c.darkened(0.12)
				if d.road_dist[i] < 3.3:
					c = Color(0.78, 0.62, 0.40)
			if d.river_dist[i] < 1.0 and h > -1.0:
				c = Color(0.22, 0.56, 0.74)
			img.set_pixel(ix, iz, c)
	for b in d.bridges:
		_map_rect(img, Vector2(b.pos.x, b.pos.z), b.rot, Vector2(b.length + 4.0, 8), WOOD_DARK)
	for b in d.buildings:
		if b.get("lair", false) and d.caps.has(d.index_at(b.pos.x, b.pos.z)):
			continue # sous la roche
		var colors := {"well": GLASS,
				"field": Color(0.85, 0.72, 0.30), "town_wall": Color(0.32, 0.30, 0.30), "town_tower": Color(0.25, 0.22, 0.22),
				"castle_wall": Color(0.30, 0.28, 0.30), "castle_tower": SLATE.darkened(0.2),
				"castle_gate": WOOD_DARK, "castle_keep": Color(0.42, 0.40, 0.45), "church": Color(0.96, 0.95, 0.90)}
		var least := 3.0 if BuildingPlan.is_prop(b.kind) else 6.0
		if BuildingPlan.is_prop(b.kind):
			colors[b.kind] = PlaceCatalog.PROPS[b.kind].map_color
		var size := Vector2(maxf(b.size.x, least), maxf(b.size.z, least))
		if BuildingPlan.enterable(b.kind) and HomeCatalog.HOMES[b.kind].has("wings"):
			for wing: Dictionary in BuildingPlan.make(b).wings: # la forme se lit sur la carte
				var r: Rect2 = wing.rect
				_map_rect(img, Vector2(b.pos.x, b.pos.z) + r.get_center().rotated(-b.rot), b.rot,
						r.size.max(Vector2.ONE * least), HomeCatalog.HOMES[b.kind].map_color)
			continue
		_map_rect(img, Vector2(b.pos.x, b.pos.z), b.rot, size, HomeCatalog.HOMES[b.kind].map_color
				if BuildingPlan.enterable(b.kind) else colors[b.kind])
	return img


static func _map_rect(img: Image, centre: Vector2, rot: float, size: Vector2, color: Color) -> void:
	var reach := int(size.length() * 0.5 / CELL) + 1
	var cx := roundi((centre.x + HALF) / CELL)
	var cz := roundi((centre.y + HALF) / CELL)
	for z in range(maxi(cz - reach, 0), mini(cz + reach, N - 1) + 1):
		for x in range(maxi(cx - reach, 0), mini(cx + reach, N - 1) + 1):
			var local := (Vector2(x * CELL - HALF, z * CELL - HALF) - centre).rotated(rot)
			if absf(local.x) <= size.x * 0.5 and absf(local.y) <= size.y * 0.5:
				img.set_pixel(x, z, color)
