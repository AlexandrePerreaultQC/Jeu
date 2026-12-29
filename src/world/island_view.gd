extends Node3D
## Affichage et collisions d'une île, entièrement dérivés de l'IslandData.

const CaveMesh := preload("res://src/world/cave_mesh.gd")
const CaveNet := preload("res://src/world/cave_net.gd")
const CaveNetMesh := preload("res://src/world/cave_net_mesh.gd")
const CaveTorches := preload("res://src/view/cave_torches.gd")
const LairRoom := preload("res://src/view/lair_room.gd")
const LairRooms := preload("res://src/view/lair_room_settings.gd")
const Massif := preload("res://src/world/massif.gd")
const MapRelief := preload("res://src/world/map_relief.gd")
const IslandData := preload("res://src/world/island_data.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const CropPlan := preload("res://src/world/crop_plan.gd")
const CropMesh := preload("res://src/world/crop_mesh.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const DeckPlan := preload("res://src/world/deck_plan.gd")
const RoofPlan := preload("res://src/world/roof_plan.gd")
const DeckMesh := preload("res://src/world/deck_mesh.gd")
const CoastPlan := preload("res://src/world/coast_plan.gd")
const SiteModel := preload("res://src/view/site_model.gd")
const SiteView := preload("res://src/view/site_view.gd")
const Styles := preload("res://src/world/island_styles.gd")
const PropField := preload("res://src/view/prop_field.gd")
const PropModel := preload("res://src/view/prop_model.gd")
const PropLooks := preload("res://src/view/prop_looks.gd")
const HomeFittings := preload("res://src/view/home_fittings.gd")
const Flames := preload("res://src/view/flames.gd")
const ChestView := preload("res://src/view/chest_view.gd")
const FacadeMesh := preload("res://src/world/facade_mesh.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const HomeMesh := preload("res://src/world/home_mesh.gd")
const CHEST_SIGHT := 160.0 ## au-delà, un coffre n'est pas dessiné (à ciel ouvert ; dedans, il part avec les meubles)
const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")
const WaterView := preload("res://src/view/water_view.gd")
const WaterSettings := preload("res://src/view/water_settings.gd")
const BushShader := preload("res://shaders/bush.gdshader")
const GroundShader := preload("res://shaders/ground.gdshader")
const GroundLightShader := preload("res://shaders/ground_light.gdshader")
const Style := preload("res://src/world/ground_style.gd")
const Surroundings := preload("res://src/world/lair_surroundings.gd")
const GroundDetails := preload("res://src/view/ground_details.gd")
const AltarView := preload("res://src/view/powers/altar_view.gd")
const VillageDressing := preload("res://src/view/village_dressing.gd")
const Surface := preload("res://src/view/surface_settings.gd")
const BuiltShader := preload("res://shaders/built.gdshader")
const FoliageShader := preload("res://shaders/foliage.gdshader")
const BladesShader := preload("res://shaders/blades.gdshader")
const BushLeavesShader := preload("res://shaders/bush_leaves.gdshader")
const Decor := preload("res://src/view/decor.gd")
const CountrysideView := preload("res://src/view/countryside_view.gd")
const ScreenEffects := preload("res://src/view/screen_effects.gd")
const Sky3D := preload("res://src/view/sky_settings.gd")

const N := IslandData.N
const CELL := IslandData.CELL
const HALF := IslandData.HALF

const CAVE_SEEN := 150.0      ## m : l'intérieur d'une grotte n'est pas dessiné de plus loin
const SHARP_CREST := 2.5       ## crête plus haute que ses flancs (m) : la diagonale de la case se retourne
const TERRAIN_CHUNK := 64      ## cases par morceau de relief (256 m)
const PROP_CHUNK := 256.0      ## côté des morceaux d'arbres
const BLOCK_CHUNK := 256.0     ## côté des blocs de bâtiments : leurs corps, portes et feux
const WALL_CHUNK := 64.0       ## côté des morceaux de murs : on ne dessine que ceux qu'on regarde
## Tailles (m) des petits morceaux de murs que l'on cesse de dessiner quand ils tiennent dans
## un point de l'écran (MeshBuilder.mesh).
const WALL_CRUMBS: Array[float] = [0.3, 0.8]
const BUSH_CHUNK := 64.0       ## petits morceaux : on n'en dessine que les proches
const FACADE_CHUNK := 48.0     ## morceaux du menu dessin des maisons
const INNER_CHUNK := 24.0      ## morceaux des intérieurs : petits, leur portée est courte
const FURNITURE_NEAR := 26.0   ## plus loin (m), les meubles d'un même carré ne font qu'une maille
const BRAZIER_SEEN := 240.0    ## portée (m) des flammes des braseros du château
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
## Couleur moyenne des feuillages peints, pour les arbres du lointain.
const OAK_FAR := Color(0.40, 0.47, 0.24)
const PINE_FAR := Color(0.19, 0.33, 0.24)
const TREE_GROVE := 45.0 ## mètres : les arbres voisins tirent vers la même teinte
const HEIGHT_SCALE := 4.0      ## échelle uniforme de la collision du relief
const TownPlan := preload("res://src/world/town_plan.gd")
const TownCatalog := preload("res://src/world/town_catalog.gd")
const TownMesh := preload("res://src/world/town_mesh.gd")
const CastleDress := preload("res://src/world/castle_dress.gd")
const ThroneHall := preload("res://src/world/throne_hall.gd")
const DOOR_ANGLE := 1.54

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
const SLATE := Color(0.26, 0.31, 0.41, Surface.TILES)
const GLASS := Color(0.16, 0.19, 0.24)
const PAVE_DECK := Color(0.60, 0.59, 0.58, Surface.STONE)
const COMMON := {"stone": STONE, "dark": STONE_DARK, "roof": SLATE, "banner": BANNER}
const BACK := Transform3D(Vector3(-1, 0, 0), Vector3(0, 1, 0), Vector3(0, 0, -1), Vector3.ZERO) ## demi-tour
const BANNER := Color(0.70, 0.13, 0.13)
const CHURCH_WALL := Color(0.92, 0.89, 0.80, Surface.STONE)
const CHURCH_TRIM := Color(0.99, 0.96, 0.86, Surface.STONE)
const CHURCH_GOLD := Color(0.95, 0.76, 0.25)

var data: IslandData
## Distances et ombres (display_settings.gd), à choisir avant build.
var display: Dictionary = DisplaySettings.PRESETS[DisplaySettings.DEFAULT]
## Prises de l'ambiance (heure, météo).
var sun: DirectionalLight3D
var environment: Environment
var glow_material: StandardMaterial3D ## flammes et lanternes
var water: WaterView                ## mer et rivières (reflets réglés par ambience.gd)
var sites: Array[SiteView] = []     ## lieux au modèle d'un seul tenant (allumés par ambience.gd)
var props: PropField               ## objets du décor au modèle choisi (prop_looks.gd)
var _furniture: PropField          ## meubles des maisons, de même : derrière leurs murs, une courte portée suffit
var _hearths := {}                 ## Vector2i -> places (Transform3D) des flammes des âtres
var _braziers: Array[Transform3D] = [] ## flammes des braseros du château
var bush_material: ShaderMaterial
var _bush_core: ShaderMaterial     ## le cœur plein, sous les feuilles
var grass_material: ShaderMaterial
var crop_material: ShaderMaterial
var fires := PackedVector3Array()     ## par maison : où poser sa lumière
var lit: Array[bool] = []             ## par maison : a-t-elle un âtre ?
var chests: Array[ChestView] = []     ## dans l'ordre de Chests.sites

var _solid: StandardMaterial3D
var _built: Material            ## murs et toits : pierres, planches, tuiles (ou _solid en léger)
var _leaves := {}               ## matières des arbres (decor.gd) : au vent (immobiles en léger), trouées devant la caméra
var _tufts: ShaderMaterial      ## touffes et fleurs du sol au vent ; null en léger
var _lawn: ShaderMaterial       ## herbe rase ; null en léger
var effects: ScreenEffects      ## ombre des creux et rayons ; null en léger
var _wind := -1.0
var _ground: ShaderMaterial     ## la matière du relief
var _details: GroundDetails     ## cailloux, touffes et fleurs près du joueur
var _bodies: Array[Array] = [] ## [parent, corps] à attacher à la fin de build
var _chunks := {}              ## Vector2i -> {body, node, walls (Vector2i -> MeshBuilder), glow}
var _fine := {}                ## Vector2i -> MeshBuilder : menu dessin des maisons
var _peak_trees: Array[Dictionary] = [] ## sapins sans collision des montagnes (cave_mesh.gd)
var _inner := {}               ## de même, pour les intérieurs
var _doors: Array[Node3D] = [] ## pivots des battants ; meta "open" = angle ouvert
var _door_shapes: Array[CollisionShape3D] = []
var _gates_open := false

## Calculs menés à la fois par _spread. Pas plus : sur 28 fils, le décor se construit deux fois
## plus lentement que sur 6 (tools/bench_load.gd).
static var lanes := 6


func build(island) -> void:
	data = island
	for child in get_children():
		remove_child(child)
		child.queue_free()
	_chunks.clear()
	_fine.clear()
	_inner.clear()
	_peak_trees.clear()
	_doors.clear()
	fires.clear()
	lit.clear()
	chests.clear()
	_door_shapes.clear()
	_gates_open = false
	_solid = _material()
	_tufts = null
	_lawn = null
	effects = null
	_wind = -1.0
	var built := ShaderMaterial.new()
	built.shader = BuiltShader
	Decor.dress(built, Surface.BUILT)
	Decor.dress(built, Decor.WALLS)
	_built = built
	if display.surface_detail:
		_tufts = ShaderMaterial.new()
		_tufts.shader = FoliageShader
		_tufts.set_shader_parameter("by_uv", true)
		_tufts.set_shader_parameter("speed", 2.1)
	if display.screen_effects:
		effects = ScreenEffects.new()
		add_child(effects)
	# Dans tous les affichages : la caméra qui passe dans un arbre voit la même chose.
	_leaves = Decor.leaves()
	for name: String in _leaves:
		_leaves[name].set_shader_parameter("amplitude", 0.0)
		if name != "roche":
			_leaves[name].set_shader_parameter("near_reach", Surface.CAMERA_CLEAR.reach)
			_leaves[name].set_shader_parameter("near_left", Surface.CAMERA_CLEAR.left)
	glow_material = _material()
	glow_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	props = PropField.new()
	props.name = "Decor"
	add_child(props)
	_furniture = PropField.new()
	_furniture.name = "Furniture"
	_furniture.side = INNER_CHUNK
	_furniture.merged = FURNITURE_NEAR
	_furniture.reach = display.interior_range
	_furniture.shadows = false
	add_child(_furniture)
	_hearths.clear()
	_braziers.clear()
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
	CountrysideView.build(self, data, _solid, props)
	props.finish()
	_furniture.finish()
	_build_flames()
	_flush_chunks()
	_flush_fine(_fine, FACADE_CHUNK, display.facade_range)
	_flush_fine(_inner, INNER_CHUNK, display.interior_range)
	var dressing := VillageDressing.new()
	dressing.name = "Sol_bourgs"
	add_child(dressing)
	dressing.setup(data, _solid, display.dressing_range)
	_build_sites()
	_details = GroundDetails.new()
	add_child(_details)
	_details.bare = AltarView.clearings(data)
	var marks := _ground_marks(data)
	if _tufts != null:
		_lawn = ShaderMaterial.new()
		_lawn.shader = BladesShader
		_lawn.render_priority = ScreenEffects.CREVICES.rank + 1
		_lawn.set_shader_parameter("reach", Style.LAWN.range)
		Decor.dress(_lawn, Decor.BLADES)
	_details.setup(data, _tufts if _tufts != null else _solid, func(i: int) -> Color:
			return _ground_color(data, marks, i, data.heights[i], _up(data, i)),
			display.surface_detail, _lawn)
	set_wind(Surface.wind_strength({}))
	# Les corps entrent dans la scène une fois remplis : ajouter les formes une à une
	# à un corps déjà en place refait sa collision à chaque fois (plus d'une seconde).
	for pair in _bodies:
		pair[0].add_child(pair[1])
	_bodies.clear()


## Les villages côtiers, au modèle d'un seul tenant.
func _build_sites() -> void:
	sites.clear()
	for v in data.villages:
		if v.has("coast"):
			var site := SiteView.new()
			add_child(site)
			site.setup(v.coast, CoastPlan.frame(v), display)
			sites.append(site)


## À chaque image : night de 0 à 1 (weather.gd), eye la caméra. Les lanternes des objets s'allument avec celles des lieux.
func light_sites(night: float, eye: Vector3, delta: float) -> void:
	SiteModel.set_night(night)
	for site in sites:
		site.update(night, eye, delta)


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
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC # dans tous les profils : même image
	if display.screen_effects:
		env.glow_enabled = true
		env.glow_intensity = Sky3D.GLOW.intensity
		env.glow_bloom = 0.0
		env.glow_hdr_threshold = Sky3D.GLOW.threshold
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
## L'alpha porte la sorte de sol (Style.KIND_*). relief : vrai pour le relief, dont le shader
## dessine lui-même les chemins, la roche des pentes et la neige.
static func _ground_color(island: IslandData, marks: PackedByteArray, i: int, h: float, up: float,
		relief := false, bare := false) -> Color:
	var p: Vector2 = island.cell_pos(i)
	var noise := Style.grain(p)
	var patch := sin(p.x * 0.031 + sin(p.y * 0.017) * 2.0) * sin(p.y * 0.027)
	var shore := Style.shore_at(p, noise)
	var c: Color
	var kind := Style.KIND_GRASS
	var lair: Variant = null if bare else island.rock_cells.get(i)
	if lair != null:
		var sort := Massif.ground_sort(island, lair, i, p, up)
		# Une paroi raide : la même roche que les autres falaises, dessinée par le shader.
		if sort == 2 or (sort == 1 and not (relief and up < Style.CLIFFS.rock_up.x)):
			c = (lair.spec.floor if sort == 2 else CaveMesh.ROCK as Color).darkened(0.12 * noise)
			return Color(c.r, c.g, c.b, Style.KIND_ROCK)
	if maxf(absf(p.x), absf(p.y)) < IslandData.CASTLE_HALF + 3.0 or TownPlan.on_causeway(p):
		c = TownCatalog.CITADEL.paving
		kind = Style.KIND_PAVING
	elif h < -0.3:
		c = Style.SAND_WET.lerp(SEABED, clampf(-h / 8.0, 0.0, 1.0))
		kind = Style.KIND_SAND
	elif not relief and island.road_dist[i] < Style.ROAD_HALF and island.river_dist[i] > 0.0:
		c = DIRT
		kind = Style.KIND_DIRT
	elif marks[i] == 255:
		c = SOIL
		kind = Style.KIND_DIRT
	elif island.river_dist[i] < 2.5 and not _in_town(island, p):
		c = BANK
		kind = Style.KIND_DIRT
	elif island.inland[i] < shore and h < Style.SHORE_HEIGHT:
		c = Style.SAND_WET.lerp(SAND, clampf(h / Style.WET_HEIGHT, 0.0, 1.0))
		kind = Style.KIND_SAND
	elif not relief and h > 100.0 + 14.0 * patch and up > 0.55:
		c = SNOW
		kind = Style.KIND_PAVING
	elif not relief and up < Style.ROCK_SLOPE:
		c = ROCK.darkened(0.08 * noise)
		kind = Style.KIND_ROCK
	elif not relief and h > 82.0 + 10.0 * patch:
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
		# Aux abords d'un repaire, le sol s'abîme peu à peu.
		var blight := Surroundings.ground(island, p)
		if blight[1] > 0.0:
			c = c.lerp(blight[0], blight[1])
			if blight[1] > 0.6:
				kind = Style.KIND_DIRT
		c = CountrysideView.ground(island, p, c)
	var k := 0.97 + noise * 0.05
	return Color(c.r * k, c.g * k, c.b * k, kind)


## Sur les pavés d'une haute ville ? Ses quais sont de pierre, pas de terre.
static func _in_town(island: IslandData, p: Vector2) -> bool:
	return island.villages.any(func(v: Dictionary) -> bool: return v.tier == 3 and Style.paved(v, p))


static func _ground_material() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = GroundShader
	Decor.dress(m, Decor.GROUND)
	for name: String in Style.CLIFFS:
		m.set_shader_parameter(name, Style.CLIFFS[name])
	m.set_shader_parameter("road_color", Style.DIRT)
	m.set_shader_parameter("road_half", Style.ROAD_HALF)
	m.set_shader_parameter("road_soft", Style.ROAD_SOFT)
	m.set_shader_parameter("road_jag", Vector2(Style.ROAD_JAG[0], Style.ROAD_JAG[1]))
	return m


## Un triangle du relief : à chaque coin sa couleur et la part de chaque matière, que le shader
## fond l'une dans l'autre d'un bord irrégulier.
static func _soil(mb: MeshBuilder, a: Vector3, b: Vector3, c: Vector3, ca: Color, cb: Color, cc: Color) -> void:
	mb.shaded_tri(a, b, c, Color(ca, 1.0), Color(cb, 1.0), Color(cc, 1.0))
	for tone: Color in [ca, cc, cb]:
		for kind: float in Style.LAYERS:
			mb.layers.append(255 if is_equal_approx(tone.a, kind) else 0)


## Composante verticale de la normale au point de grille i.
static func _up(island: IslandData, i: int) -> float:
	return _normal(island, i).y


static func _normal(island: IslandData, i: int) -> Vector3:
	var h := island.heights
	var dx := h[mini(i + 1, N * N - 1)] - h[maxi(i - 1, 0)]
	var dz := h[mini(i + N, N * N - 1)] - h[maxi(i - N, 0)]
	return Vector3(-dx, 2.0 * CELL, -dz).normalized()


# --- Relief -----------------------------------------------------------------

func _build_terrain() -> void:
	var marks := _ground_marks(data)
	var h := data.heights
	var tones := PackedColorArray()
	for row: PackedColorArray in _spread(N, func(iz: int) -> PackedColorArray:
			var line := PackedColorArray()
			line.resize(N)
			for i in range(iz * N, (iz + 1) * N):
				if h[i] >= -12.0:
					line[i - iz * N] = _ground_color(data, marks, i, h[i], _up(data, i), true)
			return line):
		tones.append_array(row)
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
	var built := _spread(chunks * chunks, func(k: int) -> MeshBuilder:
			@warning_ignore("integer_division")
			return _terrain_chunk(k % chunks, k / chunks, tones, covers, marks))
	for k in built.size():
		var mb: MeshBuilder = built[k]
		if mb.is_empty():
			continue
		var node := MeshInstance3D.new()
		node.mesh = mb.mesh(_ground)
		@warning_ignore("integer_division")
		node.position = _terrain_centre(k % chunks, k / chunks)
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


static func _terrain_centre(cx: int, cz: int) -> Vector3:
	return Vector3((cx + 0.5) * TERRAIN_CHUNK * CELL - HALF, 0, (cz + 0.5) * TERRAIN_CHUNK * CELL - HALF)


## Un morceau de relief. Plusieurs se calculent à la fois : ne fait que lire l'île.
func _terrain_chunk(cx: int, cz: int, tones: PackedColorArray, covers: Dictionary,
		marks: PackedByteArray) -> MeshBuilder:
	var h: PackedFloat32Array = data.heights
	var mb := MeshBuilder.new()
	var centre := _terrain_centre(cx, cz)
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
			# Même diagonale (10-01) que la collision de Jolt, sauf sur une arête à pic où l'on ne
			# marche pas : l'autre suit la crête, sans dents de scie.
			var corners: Array[int] = [i, i + 1, i + N, i + 1, i + N + 1, i + N]
			if _crested(h00, h10, h01, h11):
				_soil(mb, p00, p01, p11, tones[i], tones[i + N], tones[i + N + 1])
				_soil(mb, p00, p11, p10, tones[i], tones[i + N + 1], tones[i + 1])
				corners = [i, i + N + 1, i + N, i, i + 1, i + N + 1]
			else:
				_soil(mb, p00, p01, p10, tones[i], tones[i + N], tones[i + 1])
				_soil(mb, p10, p01, p11, tones[i + 1], tones[i + N], tones[i + N + 1])
			# Distance au chemin et pentes arrondies, dans l'ordre des sommets posés par tri().
			var from := mb.normals.size() - 6
			for j: int in corners:
				mb.uvs.append(Vector2(_road_at(j), 0.0))
				mb.normals[from] = _normal(data, j)
				from += 1
			if covers.has(i):
				_cover(mb, covers[i], i, marks, Vector3(x, 0.0, z))
	return mb


## Vrai si la case porte une crête aiguë dans le sens de sa diagonale 00-11.
static func _crested(h00: float, h10: float, h01: float, h11: float) -> bool:
	return (h00 + h11 - h10 - h01) * 0.5 > SHARP_CREST


## Résultats de work(0) à work(count - 1), calculés sur tous les cœurs à la fois.
## « work » ne fait que lire l'île et ne touche à aucun nœud.
static func _spread(count: int, work: Callable) -> Array:
	var out := []
	out.resize(count)
	var task := WorkerThreadPool.add_group_task(func(k: int) -> void: out[k] = work.call(k), count, lanes, true, "île")
	WorkerThreadPool.wait_for_group_task_completion(task)
	return out


## La montagne au-dessus d'une galerie, peinte comme le relief dont elle est la suite.
func _cover(mb: MeshBuilder, net: Dictionary, i: int, marks: PackedByteArray, at: Vector3) -> void:
	var points: Array[Vector3] = []
	var tones: Array[Color] = []
	for o: int in [0, 1, N, N + 1]:
		@warning_ignore("integer_division")
		var step := Vector3(o % N, 0.0, o / N) * CELL
		points.append(at + step + Vector3.UP * net.skin[CaveNet.slot(net, i + o)])
		var c := _ground_color(data, marks, i + o, points[-1].y, 1.0, true)
		if CaveNet.kind_at(net, i + o) in [CaveNet.FLOOR, CaveNet.NOOK]: # pas la couleur du sol, celle de la roche
			c = Color(CaveMesh.ROCK.r, CaveMesh.ROCK.g, CaveMesh.ROCK.b, Style.KIND_ROCK)
		tones.append(c)
	var crested := _crested(points[0].y, points[1].y, points[2].y, points[3].y)
	for t: Array in ([[0, 2, 3], [0, 3, 1]] if crested else [[0, 2, 1], [1, 2, 3]]):
		_soil(mb, points[t[0]], points[t[1]], points[t[2]], tones[t[0]], tones[t[1]], tones[t[2]])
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
	var key := Vector2i(floori(p.x / BLOCK_CHUNK), floori(p.z / BLOCK_CHUNK))
	if not _chunks.has(key):
		var holder := Node3D.new()
		holder.name = "Bloc_%d_%d" % [key.x, key.y]
		add_child(holder)
		_chunks[key] = {"body": _body(holder), "node": holder, "walls": {}, "glow": MeshBuilder.new()}
	var chunk: Dictionary = _chunks[key].duplicate()
	chunk.mb = _fine_chunk(chunk.walls, WALL_CHUNK, p)
	return chunk


func _flush_chunks() -> void:
	var walls: Array[Array] = [] # [bloc, MeshBuilder]
	for chunk: Dictionary in _chunks.values():
		for mb: MeshBuilder in chunk.walls.values():
			if not mb.is_empty():
				walls.append([chunk.node, mb])
	var lods := _spread(walls.size(), func(k: int) -> Dictionary: return walls[k][1].without_crumbs(WALL_CRUMBS))
	for k in walls.size():
		_place(walls[k][0], walls[k][1], _built, lods[k])
	for chunk: Dictionary in _chunks.values():
		var glow := _place(chunk.node, chunk.glow, glow_material)
		if glow != null:
			glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Pose un maillage donné en coordonnées de l'île, centré sur lui-même.
func _place(parent: Node3D, mb: MeshBuilder, material: Material, lods := {}) -> MeshInstance3D:
	if mb.is_empty():
		return null
	var centre := mb.verts[0]
	mb.verts = Transform3D(Basis.IDENTITY, -centre) * mb.verts
	var node := MeshInstance3D.new()
	node.mesh = mb.mesh(material, lods)
	node.position = centre
	parent.add_child(node)
	return node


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
		node.mesh = mb.mesh(_built)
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
	var homes := _spread(data.buildings.size(), _draw_home)
	for k in data.buildings.size():
		var b: Dictionary = data.buildings[k]
		var pos: Vector3 = b.pos
		var xf := Transform3D(Basis(Vector3.UP, b.rot), pos)
		var chunk := _chunk(pos)
		var mb: MeshBuilder = chunk.mb
		var body: StaticBody3D = chunk.body
		var s: Vector3 = b.size
		var depth := _foundation(xf, s.x * 0.5, s.z * 0.5)
		var look := _look(b)
		match b.kind:
			_ when BuildingPlan.enterable(b.kind): _home(chunk, xf, b, depth, homes[k])
			_ when BuildingPlan.is_prop(b.kind): _prop(chunk, xf, b)
			"well": _well(mb, body, xf, depth)
			"field": pass # les cultures : _build_crops
			"church": _church(mb, body, xf, s, depth)
			"belfry":
				TownMesh.belfry(mb, chunk.glow, xf, s, depth, look)
				_collide_box(body, xf, Vector3(-s.x * 0.5, -depth, -s.z * 0.5), s * Vector3(0.5, 1.0, 0.5))
			"terrace_wall", "terrace_rail":
				if b.kind == "terrace_wall":
					TownMesh.terrace_wall(mb, xf, s, look)
				else:
					TownMesh.terrace_rail(mb, xf, s, look)
				_collide_box(body, xf, Vector3(-s.x * 0.5, -depth, -s.z * 0.5), s * Vector3(0.5, 1.0, 0.5))
			"terrace_turret":
				TownMesh.terrace_turret(mb, chunk.glow, xf, s, look)
				_collide_box(body, xf, Vector3(-s.x * 0.5, -depth, -s.z * 0.5), s * Vector3(0.5, 1.0, 0.5))
			"castle_wall", "town_wall": _wall(mb, body, xf, s, depth, b.tint, look)
			"castle_tower": _castle_tower(mb, body, xf, s, depth, look)
			"town_tower": _town_tower(mb, body, xf, s, depth, look)
			"castle_gate": _gate(mb, body, xf, s, depth, look)
			"castle_keep": _keep(mb, body, xf, s, depth, look)
			"castle_donjon":
				TownMesh.donjon(mb, chunk.glow, xf, s, depth, look, TownCatalog.CITADEL)
				_collide_box(body, xf, Vector3(-s.x * 0.5, -depth, -s.z * 0.5), s * Vector3(0.5, 1.0, 0.5))
			"castle_brazier":
				_add_fitting(HomeFittings.brazier(b), xf)
				_collide_box(body, xf, Vector3(-s.x * 0.5, -depth, -s.z * 0.5), s * Vector3(0.5, 1.0, 0.5))
		var decks := DeckPlan.make(b)
		if not decks.is_empty():
			DeckMesh.build(mb, xf, decks, look.stone.lightened(0.04))
			for piece: Array in DeckMesh.solids(decks):
				_collide(body, piece[0], xf * (piece[1] as Transform3D))


	for village: Dictionary in data.villages:
		var style := TownCatalog.of(village)
		if not style.has("terraces") and not style.has("canal"):
			continue
		var look := TownMesh.look(style.walls)
		for stair: Dictionary in village.get("stairs", []):
			TownMesh.stairs(_chunk(stair.pos).mb, stair, look)
		if village.has("canal"):
			TownMesh.quays(_chunk(village.canal.pos).mb, village.canal, look)


## Les pierres, le toit et la bannière d'un ouvrage : ceux de sa ville, sinon la pierre commune.
func _look(b: Dictionary) -> Dictionary:
	if (b.kind as String).begins_with("castle_"):
		return TownMesh.look(TownCatalog.CITADEL.walls)
	if b.has("town") and data.villages[b.town].get("style", "") != "":
		return TownMesh.look(TownCatalog.of(data.villages[b.town]).walls)
	return COMMON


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
		var crust := MeshBuilder.new()
		rock.set_faces(CaveMesh.build(chunk.mb, crust, data, lair, spec, _peak_trees))
		_build_crust(crust, centre)
		var torches := CaveMesh.wall_torches(data, lair, spec)
		var fires := CaveMesh.fires(data, lair, spec)
		var room: Dictionary = LairRooms.ROOMS.get(lair.boss, {})
		if not room.is_empty(): # salle à thème : ne restent que les feux de la galerie
			var hall := float(spec.radius) + 2.0
			torches = torches.filter(func(t: Dictionary) -> bool:
					return Vector2(t.flame.x, t.flame.z).distance_to(lair.pos) > hall)
			for i in range(fires.size() - 1, -1, -1):
				if Vector2(fires[i].x, fires[i].z).distance_to(lair.pos) <= hall:
					fires.remove_at(i)
			var node := LairRoom.new()
			chunk.node.add_child(node)
			node.setup(lair, room, chunk.mb, chunk.glow)
		for torch: Dictionary in torches:
			CaveNetMesh.bracket(chunk.mb, torch)
		_add_torches(chunk, torches)
		_collide(chunk.body, rock, Transform3D.IDENTITY)
		for at: Vector3 in fires:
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


## Le dehors d'une montagne creuse, peint par le shader du sol : roche, mousse et neige s'y
## posent comme sur le relief autour.
func _build_crust(crust: MeshBuilder, centre: Vector3) -> void:
	crust.verts = Transform3D(Basis.IDENTITY, -centre) * crust.verts
	crust.smooth()
	for i in crust.verts.size():
		if crust.layers[i * 4 + 3] == 0: # pas de roche imposée : l'herbe d'altitude, puis la pente
			crust.colors[i] = Style.GRASS_HIGH
	crust.uvs.resize(crust.verts.size())
	crust.uvs.fill(Vector2(Style.ROAD_FAR, 0.0))
	var node := MeshInstance3D.new()
	node.mesh = crust.mesh(_ground)
	node.position = centre
	add_child(node)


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
	# Chaque face à part : fondue dans le bloc, elle dépasserait la limite de lumières par maillage.
	for front: MeshBuilder in parts.fronts:
		_place(chunk.node, front, _built, front.without_crumbs(WALL_CRUMBS))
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
	_add_torches(chunk, parts.torches)


func _add_torches(chunk: Dictionary, torches: Array) -> void:
	var node := CaveTorches.new()
	node.setup(torches)
	chunk.node.add_child(node)


## Le plan et le maillage d'une maison, null pour les autres bâtiments. Plusieurs à la fois.
func _draw_home(k: int) -> Variant:
	var b: Dictionary = data.buildings[k]
	if not BuildingPlan.enterable(b.kind):
		return null
	var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
	var out := {"plan": BuildingPlan.make(b), "walls": MeshBuilder.new(), "glow": MeshBuilder.new(),
			"detail": MeshBuilder.new(), "inner": MeshBuilder.new()}
	HomeMesh.build(out.walls, out.glow, xf, b, out.plan, _foundation(xf, b.size.x * 0.5, b.size.z * 0.5),
			out.detail, out.inner)
	return out


## Bâtiment où l'on entre : maillage d'après son plan, collisions des mêmes murs.
func _home(chunk: Dictionary, xf: Transform3D, b: Dictionary, depth: float, drawn: Dictionary) -> void:
	var plan: Dictionary = drawn.plan
	var body: StaticBody3D = chunk.body
	chunk.mb.append(drawn.walls)
	chunk.glow.append(drawn.glow)
	_fine_chunk(_fine, FACADE_CHUNK, b.pos).append(drawn.detail)
	_fine_chunk(_inner, INNER_CHUNK, b.pos).append(drawn.inner)
	for wing: Dictionary in plan.wings:
		var r: Rect2 = wing.rect
		_collide_box(body, xf, Vector3(r.position.x, -depth, r.position.y), Vector3(r.end.x, BuildingPlan.FLOOR, r.end.y))
	for box: AABB in plan.walls:
		_collide_box(body, xf, box.position, box.end)
	for item: Dictionary in plan.furniture:
		_collide_box(body, xf, item.box.position, item.box.end)
	# Coffres dans l'ordre de Chests.sites (l'étage a ses propres collisions, decks.gd).
	var open: bool = plan.get("open", false)
	var style := Styles.at(data, b.pos.x, b.pos.z)
	var reach := CHEST_SIGHT if open else minf(CHEST_SIGHT, display.interior_range)
	for item: Dictionary in plan.furniture + plan.above:
		if HomeFittings.drawn(item.kind): # à ciel ouvert, une caisse peut cacher un joueur : on la voit de partout
			for fitting: Array in HomeFittings.furniture(plan, item, style):
				_add_fitting(fitting, xf, props if open else _furniture)
		elif item.kind == "chest":
			var turned: bool = item.front.x != 0.0 # sa longueur est alors le long de z
			var size: Vector3 = item.box.size
			var chest := ChestView.make(style, Vector3(size.z, size.y, size.x) if turned else size, reach)
			chest.settle(xf, HomeMesh.chest_place(item), BuildingPlan.around(plan, item))
			chunk.node.add_child(chest)
			chests.append(chest)
	for fitting: Array in HomeFittings.outside(b, plan, style):
		_add_fitting(fitting, xf)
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
		for z: float in [0.0, -T]:
			for side: float in [-1.0, 1.0]:
				points.append(f * Vector3(side * float(gable.half), gable.base, z))
				for strip: Dictionary in gable.strips: # le haut suit le toit, même bombé
					points.append(f * Vector3(side * float(strip.near), RoofPlan.gable_top(gable, strip.near) - T, z))
		shape.points = points
		_collide(body, shape, xf)
	lit.append(plan.has("hearth"))
	var fire := Vector3(0, 1.2, 0) # sans âtre : la pluie reste dehors, sans lumière
	if plan.has("hearth"):
		fire = plan.hearth + Vector3(0, 0.35, 0) \
				+ [Vector3.ZERO, Vector3(0, 0, 0.6), Vector3(-0.7, 0, 0), Vector3(0.7, 0, 0)][plan.hearth_side]
	fires.append(xf * fire)


## Un meuble ou un ouvrage : [modèle, place dans le repère xf] (home_fittings.gd). Sa flamme, s'il en a une, brûle à
## toute heure.
func _add_fitting(fitting: Array, xf: Transform3D, field := props) -> void:
	var at: Transform3D = xf * (fitting[1] as Transform3D)
	field.add(fitting[0], at)
	for f: Array in PropModel.fires(fitting[0]).get("flames", []):
		var flame := Flames.place(at * Vector3(f[0], f[1], f[2]), float(f[3]) * at.basis.y.length())
		if field == props:
			_braziers.append(flame)
		else:
			_hearths.get_or_add(Vector2i(floori(at.origin.x / INNER_CHUNK), floori(at.origin.z / INNER_CHUNK)), []).append(flame)


func _build_flames() -> void:
	for places: Array in _hearths.values():
		_add_flames(places, display.interior_range + INNER_CHUNK)
	_add_flames(_braziers, BRAZIER_SEEN + IslandData.CASTLE_HALF)


## Un même groupe de flammes, vu jusqu'à cette distance de son milieu.
func _add_flames(places: Array, reach: float) -> void:
	if places.is_empty():
		return
	var middle := Vector3.ZERO
	for place: Transform3D in places:
		middle += place.origin / places.size()
	var near: Array[Transform3D] = []
	for place: Transform3D in places:
		near.append(Transform3D(place.basis, place.origin - middle))
	var flames := Flames.always(near)
	flames.position = middle
	flames.visibility_range_end = reach
	add_child(flames)


## Relève les couvercles des coffres ouverts (numéro -> true), rabaisse les autres.
func set_open_chests(open: Dictionary) -> void:
	for id in chests.size():
		chests[id].set_open(open.has(id))


## Décor d'un lieu : la collision est la boîte que connaît la simulation.
func _prop(chunk: Dictionary, xf: Transform3D, b: Dictionary) -> void:
	var box := BuildingPlan.prop_box(b)
	_collide_box(chunk.body, xf, box.position, box.end)
	var model := PropLooks.of(b.kind, Styles.at(data, b.pos.x, b.pos.z))
	if model != "":
		props.add(model, xf)
		return
	var look := _look(b)
	if is_same(look, COMMON):
		look = TownMesh.PLAIN
	HomeMesh.build_prop(chunk.mb, xf, PlaceCatalog.PROPS[b.kind].shape, b.size, b.tint, look)
	if b.has("span"): # porte de ville : l'arche au-dessus du passage
		HomeMesh.gate_arch(chunk.mb, xf, b.size, b.span, look)


## Le puits et son campanile (la cloche, qui se balance : bell_view.gd), sur un pied de pierre jusque sous la pente.
func _well(mb: MeshBuilder, body: StaticBody3D, xf: Transform3D, depth: float) -> void:
	props.add(PropLooks.of("well", Styles.at(data, xf.origin.x, xf.origin.z)), xf)
	mb.cone(xf, Vector3(0, -depth, 0), 1.1, 1.1, depth, 8, STONE)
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
			_church_window(mb, xf, side * hx, z)
	_collide_box(body, xf, Vector3(-hx, -depth, -hz), Vector3(hx, s.y, hz))


## Fenêtre en ogive d'un flanc (x), centrée en z : vitrail, meneau, pierres d'encadrement et
## pointe au-dessus. Sans relief de collision.
func _church_window(mb: MeshBuilder, xf: Transform3D, x: float, z: float) -> void:
	var out := signf(x)
	var at := xf * Transform3D(Basis.IDENTITY, Vector3(x, 0, z))
	var slab := func(z0: float, z1: float, y0: float, y1: float, depth: float, color: Color) -> void:
		mb.box(at, Vector3(minf(0.0, out * depth), y0, z0), Vector3(maxf(0.0, out * depth), y1, z1), color)
	slab.call(-0.5, 0.5, 1.8, 3.8, 0.05, GLASS)
	for k in 3: # la pointe, en trois marches
		var half := 0.38 - k * 0.14
		slab.call(-half, half, 3.8 + k * 0.2, 4.0 + k * 0.2, 0.05, GLASS)
		for s: float in [-1.0, 1.0]:
			slab.call(minf(s * half, s * (half + 0.2)), maxf(s * half, s * (half + 0.2)),
					3.8 + k * 0.2, 4.02 + k * 0.2, 0.16, CHURCH_TRIM)
	slab.call(-0.1, 0.1, 4.4, 4.62, 0.16, CHURCH_TRIM)
	for s: float in [-1.0, 1.0]:
		slab.call(minf(s * 0.5, s * 0.68), maxf(s * 0.5, s * 0.68), 1.8, 3.8, 0.16, CHURCH_TRIM)
	slab.call(-0.82, 0.82, 1.62, 1.82, 0.24, CHURCH_TRIM) # l'appui
	slab.call(-0.035, 0.035, 1.82, 4.3, 0.08, CHURCH_TRIM)
	slab.call(-0.5, 0.5, 2.95, 3.02, 0.08, CHURCH_TRIM)


## Créneaux le long de x, au bord z.
func _merlons(mb: MeshBuilder, xf: Transform3D, hx: float, z: float, y: float, color: Color, size := 1.0) -> void:
	var count := maxi(int(2.0 * hx / (size * 2.0)), 1)
	var step := 2.0 * hx / count
	for k in count:
		var x := -hx + (k + 0.5) * step
		mb.box(xf, Vector3(x - size * 0.5, y, z - 0.35), Vector3(x + size * 0.5, y + size * 1.1, z + 0.35), color)


func _wall(mb: MeshBuilder, body: StaticBody3D, xf: Transform3D, s: Vector3, depth: float, tint: float, look: Dictionary) -> void:
	var hx := s.x * 0.5
	var hz := s.z * 0.5
	var color := (look.stone as Color).darkened(tint * 0.1)
	mb.box(xf, Vector3(-hx, -depth, -hz), Vector3(hx, s.y, hz), color)
	mb.box(xf, Vector3(-hx, -depth, -hz - 0.25), Vector3(hx, 0.9, hz + 0.25), look.dark)
	mb.box(xf, Vector3(-hx, s.y - 0.35, -hz - 0.2), Vector3(hx, s.y - 0.05, hz + 0.2), look.dark)
	for k in int(s.x / 8.0):
		var x: float = -hx + (k + 0.5) * s.x / int(s.x / 8.0)
		if s.y > 8.0:
			for face: Transform3D in [xf, xf * BACK]:
				CastleDress.slit(mb, face, x if face == xf else -x, s.y * 0.45, hz, look.dark)
		else:
			mb.box(xf, Vector3(x - 0.15, s.y * 0.45, -hz - 0.04), Vector3(x + 0.15, s.y * 0.7, hz + 0.04), GLASS)
	var merlon := 1.2 if s.y > 8.0 else 0.75
	if s.y > 8.0: # les remparts des bourgs ont leur parapet dans DeckPlan
		for face: Transform3D in [xf, xf * BACK]:
			CastleDress.buttresses(mb, face, hx, hz, s.y, depth, color)
			CastleDress.corbels(mb, face, hx, hz, s.y - 0.35, look.dark)
		_merlons(mb, xf, hx, hz - 0.2, s.y, color, merlon)
	if s.z > 3.0:
		_merlons(mb, xf, hx, -hz + 0.2, s.y, color, merlon)
	_collide_box(body, xf, Vector3(-hx, -depth, -hz), Vector3(hx, s.y, hz))


func _crown(mb: MeshBuilder, xf: Transform3D, hx: float, hz: float, y: float, size: float, color := STONE) -> void:
	for side in 4:
		var turned := xf * Transform3D(Basis(Vector3.UP, side * PI * 0.5), Vector3.ZERO)
		_merlons(mb, turned, hx if side % 2 == 0 else hz, (hz if side % 2 == 0 else hx) - 0.35, y, color, size)


func _flag(mb: MeshBuilder, xf: Transform3D, base: Vector3, height: float) -> void:
	mb.box(xf, base + Vector3(-0.12, 0, -0.12), base + Vector3(0.12, height, 0.12), WOOD_DARK)
	mb.box(xf, base + Vector3(0.12, height - 1.6, -0.05), base + Vector3(2.8, height, 0.05), BANNER)


func _castle_tower(mb: MeshBuilder, body: StaticBody3D, xf: Transform3D, s: Vector3, depth: float, look: Dictionary) -> void:
	TownMesh.round_tower(mb, xf, Vector3.ZERO, s.x * 0.5, s.y, TownCatalog.CITADEL.towers.corner.roof, depth, look)
	_collide_round(body, xf, s.x * 0.5, s.y, depth)


func _collide_round(body: StaticBody3D, xf: Transform3D, radius: float, top: float, depth: float) -> void:
	var shape := CylinderShape3D.new()
	shape.radius = radius
	shape.height = top + depth
	_collide(body, shape, xf * Transform3D(Basis.IDENTITY, Vector3(0, (top - depth) * 0.5, 0)))


func _town_tower(mb: MeshBuilder, body: StaticBody3D, xf: Transform3D, s: Vector3, depth: float, look: Dictionary) -> void:
	var hx := s.x * 0.5
	var hz := s.z * 0.5
	const WALK: float = DeckPlan.WALL.height
	mb.box(xf, Vector3(-hx, -depth, -hz), Vector3(hx, WALK, hz), look.stone)
	mb.box(xf, Vector3(-hx - 0.3, WALK - 0.6, -hz - 0.3), Vector3(hx + 0.3, WALK - 0.02, hz + 0.3), look.dark)
	mb.box(xf, Vector3(-0.2, 2.0, hz - 0.1), Vector3(0.2, 3.2, hz + 0.08), GLASS)
	TownMesh.tower_roof(mb, xf, s, look)
	_collide_box(body, xf, Vector3(-hx, -depth, -hz), Vector3(hx, WALK, hz))


func _gate(mb: MeshBuilder, body: StaticBody3D, xf: Transform3D, s: Vector3, depth: float, look: Dictionary) -> void:
	var hx := s.x * 0.5
	var hz := s.z * 0.5
	const OPEN_X := 3.2
	const OPEN_H := 8.0
	for side: float in [-1.0, 1.0]:
		var lo := Vector3(minf(side * OPEN_X, side * hx), -depth, -hz)
		var hi := Vector3(maxf(side * OPEN_X, side * hx), s.y, hz)
		mb.box(xf, lo, hi, look.stone)
		_collide_box(body, xf, lo, hi)
		var tower: Dictionary = TownCatalog.CITADEL.towers.gate
		var at := Vector3(side * float(tower.x), 0, 0)
		TownMesh.round_tower(mb, xf, at, tower.radius, tower.top, tower.roof, depth, look)
		_collide_round(body, xf * Transform3D(Basis.IDENTITY, at), tower.radius, tower.top, depth)
		TownMesh.banner(mb, xf, at.x, 12.5, float(tower.radius) + 0.12, 1.9, 6.0, look.banner)
	mb.box(xf, Vector3(-OPEN_X, OPEN_H, -hz), Vector3(OPEN_X, s.y, hz), look.stone)
	_collide_box(body, xf, Vector3(-OPEN_X, OPEN_H, -hz), Vector3(OPEN_X, s.y, hz))
	# Encadrement de l'arche.
	for side: float in [-1.0, 1.0]:
		mb.box(xf, Vector3(side * OPEN_X - 0.45, 0, hz - 0.1), Vector3(side * OPEN_X + 0.45, OPEN_H, hz + 0.3), look.dark)
		# Corbeaux qui adoucissent les coins de l'arche.
		mb.hexa(xf, _ordered(side * OPEN_X, side * (OPEN_X - 0.05), 6.4, hz),
				_ordered(side * OPEN_X, side * (OPEN_X - 1.6), OPEN_H, hz), look.dark)
	mb.box(xf, Vector3(-OPEN_X - 0.45, OPEN_H, hz - 0.1), Vector3(OPEN_X + 0.45, OPEN_H + 0.8, hz + 0.3), look.dark)
	mb.box(xf, Vector3(-hx - 0.3, s.y - 0.8, -hz - 0.3), Vector3(hx + 0.3, s.y, hz + 0.3), look.dark)
	_crown(mb, xf, hx + 0.3, hz + 0.3, s.y, 1.1, look.stone)
	CastleDress.quoins(mb, xf, hx, hz, 2.0, s.y - 0.8, look.dark)
	CastleDress.corbels(mb, xf, hx, hz, s.y - 0.8, look.dark)
	CastleDress.grate(mb, xf, OPEN_X, OPEN_H, hz - 0.5)
	for side: float in [-1.0, 1.0]:
		CastleDress.lantern(mb, xf, side * 4.0, 4.6, hz)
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


## Le trône (throne_hall.gd, SEAT) : l'assise entre deux accoudoirs massifs, et le dossier derrière.
func _throne(mb: MeshBuilder, xf: Transform3D, box: AABB, look: Dictionary) -> void:
	const PLANK := 0.07 ## épaisseur du bois sur les accoudoirs
	var at := box.position
	var size := box.size
	var arm := (size.x - float(ThroneHall.SEAT.wide)) * 0.5
	var high := float(ThroneHall.SEAT.high)
	var arms := float(ThroneHall.SEAT.arms)
	var back := float(ThroneHall.SEAT.back)
	mb.box(xf, at + Vector3(arm, 0, back), at + Vector3(size.x - arm, high, size.z), look.dark)
	mb.box(xf, at, at + Vector3(size.x, size.y, back), look.dark)
	mb.box(xf, at + Vector3(arm, high, back), at + Vector3(size.x - arm, size.y - 0.3, back + 0.02), look.banner)
	for x: float in [0.0, size.x - arm]:
		mb.box(xf, at + Vector3(x, 0, back), at + Vector3(x + arm, arms - PLANK, size.z), look.dark)
		mb.box(xf, at + Vector3(x, arms - PLANK, back), at + Vector3(x + arm, arms, size.z), WOOD_DARK)


## La salle du trône (throne_hall.gd) : quatre murs à ciel ouvert, une porte sur +z qui
## s'ouvre avec celles du château, et une tour ronde à chaque coin, dehors.
func _keep(mb: MeshBuilder, body: StaticBody3D, xf: Transform3D, s: Vector3, depth: float, look: Dictionary) -> void:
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
		mb.box(xf, low, box.end, look.stone)
		_collide_box(body, xf, low, box.end)
	# Créneaux, dallage et couronnement sombre.
	for side in 4:
		var turned := xf * Transform3D(Basis(Vector3.UP, side * PI * 0.5), Vector3.ZERO)
		_merlons(mb, turned, OUTER, OUTER - 0.4, HIGH, look.stone, 1.2)
		_merlons(mb, turned, HALF, HALF + 0.4, HIGH, look.dark, 0.8)
		mb.box(turned, Vector3(-OUTER, HIGH - 0.45, HALF - 0.15), Vector3(OUTER, HIGH - 0.05, HALF), look.dark)
		CastleDress.corbels(mb, turned, OUTER, OUTER, HIGH, look.dark)
		for x: float in [-11.0, 11.0]:
			CastleDress.slit(mb, turned, x, 3.4, OUTER, look.dark)
		if side == 0:
			continue # le mur de la porte n'a pas de bannières intérieures
		for x in ThroneHall.BANNERS:
			mb.box(turned, Vector3(x - 1.0, 3.2, HALF - 0.12), Vector3(x + 1.0, 8.6, HALF - 0.02), look.banner)
	const TILE_SIDE := 3.0
	var count := roundi(HALF * 2.0 / TILE_SIDE)
	for ix in count:
		for iz in count:
			var x := -HALF + ix * TILE_SIDE
			var z := -HALF + iz * TILE_SIDE
			mb.quad(xf * Vector3(x, 0.012, z + TILE_SIDE), xf * Vector3(x + TILE_SIDE, 0.012, z + TILE_SIDE),
					xf * Vector3(x + TILE_SIDE, 0.012, z), xf * Vector3(x, 0.012, z),
					(look.stone as Color).darkened(0.28 if (ix + iz) % 2 == 0 else 0.4))
	_throne(mb, xf, throne, look)
	_collide_box(body, xf, throne.position, throne.end)
	var rack: Vector3 = PlaceCatalog.PROPS[ThroneHall.RACK].size
	for at in ThroneHall.racks():
		_collide_box(body, xf * at, Vector3(-rack.x * 0.5, 0, -rack.z * 0.5), Vector3(rack.x * 0.5, rack.y, rack.z * 0.5))
		props.add(PropLooks.of(ThroneHall.RACK, Styles.CASTLE), xf * at)
	# Braseros aux quatre coins : des repères pour s'orienter pendant le combat.
	for x: float in [-HALF + 0.9, HALF - 0.9]:
		for z: float in [-HALF + 0.9, HALF - 0.9]:
			mb.cone(xf, Vector3(x, 0, z), 0.25, 0.4, 1.3, 6, look.dark)
			mb.cone(xf, Vector3(x, 1.3, z), 0.35, 0.0, 0.7, 5, Color(1.0, 0.55, 0.12))
	for side: float in [-1.0, 1.0]:
		CastleDress.lantern(mb, xf, side * (DOOR + 1.1), 4.4, OUTER)
	# La porte : encadrement dehors, et deux battants qui s'ouvrent vers la cour.
	for side: float in [-1.0, 1.0]:
		mb.box(xf, Vector3(side * DOOR - 0.45, 0, OUTER - 0.1), Vector3(side * DOOR + 0.45, DOOR_H, OUTER + 0.35), look.dark)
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
	mb.box(xf, Vector3(-DOOR - 0.45, DOOR_H, OUTER - 0.1), Vector3(DOOR + 0.45, DOOR_H + 0.8, OUTER + 0.35), look.dark)
	_door_shapes.append(_collide_box(body, xf, ThroneHall.door().position, ThroneHall.door().end))
	for x: float in [-s.x * 0.5, s.x * 0.5]:
		for z: float in [-s.z * 0.5, s.z * 0.5]:
			const R := IslandData.TURRET_RADIUS
			var top := s.y + IslandData.TURRET_RISE
			TownMesh.round_tower(mb, xf, Vector3(x, 0, z), R, top, TownCatalog.CITADEL.keep_roof, depth, look)
			var shape := CylinderShape3D.new()
			shape.radius = R
			shape.height = top + depth
			_collide(body, shape, xf * Transform3D(Basis.IDENTITY, Vector3(x, (top - depth) * 0.5, z)))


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
		var deck: Color = Color(bridge.tone, Surface.STONE) if bridge.has("tone") else PAVE_DECK if bridge.get("stone", false) else WOOD
		var beam := STONE_DARK if bridge.get("stone", false) else WOOD_DARK
		mb.box(xf, Vector3(-half, -0.45, -W), Vector3(half, 0, W), deck)
		_collide_box(body, xf, Vector3(-half, -0.45, -W), Vector3(half, 0, W))
		for k in int(bridge.length / 1.6):
			var x := -half + 0.8 + k * 1.6
			mb.box(xf, Vector3(x - 0.06, 0, -W), Vector3(x + 0.06, 0.025, W), beam)
		for z: float in [-W + 0.12, W - 0.12]:
			mb.box(xf, Vector3(-half, 0.95, z - 0.1), Vector3(half, 1.15, z + 0.1), beam)
			var posts := maxi(int(bridge.length / 3.5), 2)
			for k in posts + 1:
				var x: float = -half + k * bridge.length / posts
				mb.box(xf, Vector3(x - 0.14, -0.4, z - 0.14), Vector3(x + 0.14, 1.15, z + 0.14), beam)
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
			# De la terre : un aplat prendrait le veinage du bois.
			mb.hexa(xf, bottom, top, Color(DIRT.darkened(0.1), Surface.RAW_ROCK))
			var shape := ConvexPolygonShape3D.new()
			shape.points = PackedVector3Array(bottom + top)
			_collide(body, shape, xf)


# --- Végétation et rochers --------------------------------------------------

## Formes simples et pleines : l'arbre au loin.
func _plain_tree(kind: String) -> ArrayMesh:
	var mb := MeshBuilder.new()
	var id := Transform3D.IDENTITY
	match kind:
		"oak":
			mb.cone(id, Vector3.ZERO, 0.5, 0.35, 2.4, 3, WOOD_DARK)
			mb.cone(id, Vector3(0, 2.2, 0), 2.7, 2.0, 2.5, 4, OAK_FAR)
			mb.cone(id, Vector3(0, 4.7, 0), 2.0, 0.0, 2.0, 4, OAK_FAR.lightened(0.08))
		"pine":
			mb.cone(id, Vector3(0, 1.4, 0), 2.3, 0.0, 6.5, 4, PINE_FAR)
			mb.cone(id, Vector3.ZERO, 0.30, 0.2, 2.0, 3, WOOD_DARK)
		"rock":
			mb.blob(Vector3(0, 0.45, 0), Vector3(1.55, 1.15, 1.25), Color(0.54, 0.51, 0.48), 0.2, 11)
	return mb.mesh(_solid)


## Les sapins semés sur les montagnes creuses s'ajoutent à ceux de l'île, sans collision :
## personne n'y monte.
func _build_vegetation() -> void:
	var root := Node3D.new()
	root.name = "Vegetation"
	add_child(root)
	var groups := {} # [kind, Vector2i] -> liste d'arbres
	for t: Dictionary in data.trees + _peak_trees:
		var key := [t.kind, Vector2i(floori(t.pos.x / PROP_CHUNK), floori(t.pos.z / PROP_CHUNK))]
		if not groups.has(key):
			groups[key] = []
		groups[key].append(t)
	var meshes := {} # sorte -> formes, de près à loin
	for kind: String in ["oak", "pine", "palm", "rock"]:
		meshes[kind] = [Decor.tree(kind, false, _leaves), Decor.tree(kind, true, _leaves),
				_plain_tree(kind) if kind != "palm" else Decor.tree(kind, true, _leaves)]
		meshes[kind].append(meshes[kind][1])
	# La campagne : deux formes par sorte, ombres comprises.
	for kind: String in CountrysideView.KINDS:
		var shapes := CountrysideView.meshes(kind, _leaves, _solid)
		meshes[kind] = [shapes[0], shapes[0], shapes[1], shapes[0]]
	# Bornes des trois formes ; palmiers et rochers n'en ont que deux. La quatrième ne
	# sert qu'aux ombres, jusqu'où on les calcule : les feuilles et le tronc du modèle allégé, de
	# même silhouette que le modèle de près et bien moins cher.
	var fine: bool = display.tree_near > 0.0
	var reach := [0.0, display.tree_near + PROP_CHUNK * 0.71 if fine else 0.0, display.tree_detail, 0.0]
	var shade_reach: float = display.shadow_range + PROP_CHUNK * 0.71
	var trunk_shapes := {}
	for key: Array in groups:
		var kind: String = key[0]
		var cell: Vector2i = key[1]
		var list: Array = groups[key]
		var centre := Vector3((cell.x + 0.5) * PROP_CHUNK, 0, (cell.y + 0.5) * PROP_CHUNK)
		for t: Dictionary in list:
			centre.y += t.pos.y / list.size()
		var two: bool = kind == "palm" or kind == "rock" or kind in CountrysideView.KINDS
		for level in 4:
			if (two and level in [1, 3]) or (not two and level == 0 and not fine):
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
			node.visibility_range_begin = reach[level] if level < 3 else 0.0
			node.visibility_range_end = shade_reach if level == 3 else reach[2 if two and level == 0 else level + 1]
			if level == 3:
				node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			elif level == 2 or not two:
				node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(node)
		for t: Dictionary in list:
			if t.get("bare", false):
				continue
			# Une forme par type et par taille arrondie : l'échelle est dans la forme.
			var size := snappedf(t.scale, 0.1)
			var id := [kind, size]
			if not trunk_shapes.has(id):
				var shape := CylinderShape3D.new()
				shape.radius = IslandData.trunk_radius(kind) * size
				shape.height = IslandData.TRUNKS[kind][1] * size
				trunk_shapes[id] = shape
			var shape: CylinderShape3D = trunk_shapes[id]
			var lift := 0.35 * size if kind == "rock" else shape.height * 0.5
			_collide(_chunk(t.pos).body, shape, Transform3D(Basis.IDENTITY, t.pos + Vector3(0, lift, 0)))


## Teinte d'un arbre : celle de son bosquet, parfois la sienne, plus une clarté propre.
static func _tree_tint(kind: String, t: Dictionary) -> Color:
	var tints: Array = TREE_TINTS.get(kind, [Color.WHITE])
	var grove := Vector2i((Vector2(t.pos.x, t.pos.z) / TREE_GROVE).floor())
	var pick := hash(grove)
	if fposmod(t.rot * 3.77, 1.0) < 0.3: # quelques isolés
		pick = int(t.rot * 1000.0)
	var tint: Color = tints[posmod(pick, tints.size())]
	var shade := 0.86 + 0.26 * fposmod(t.rot * 7.31, 1.0)
	return Color(tint.r * shade, tint.g * shade, tint.b * shade * 0.95)


func _build_bushes() -> void:
	bush_material = ShaderMaterial.new()
	bush_material.shader = BushLeavesShader
	Decor.dress(bush_material, Decor.BUSH)
	var core: ShaderMaterial = bush_material.duplicate()
	Decor.dress(core, Decor.BUSH_CORE)
	_bush_core = core
	var skins := {"feuilles": bush_material, "coeur": core}
	var root := Node3D.new()
	root.name = "Buissons"
	add_child(root)
	var groups := {}
	for bush in data.bushes:
		var key := Vector2i(floori(bush.pos.x / BUSH_CHUNK), floori(bush.pos.z / BUSH_CHUNK))
		if not groups.has(key):
			groups[key] = []
		groups[key].append(bush)
	var near := Decor.model("buisson", skins)
	var far := Decor.model("buisson_loin", skins)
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


## wet : de 0 (sec) à 1 (trempé), d'après la pluie passée.
func set_wet(wet: float) -> void:
	_ground.set_shader_parameter("wet", wet)
	if _lawn != null:
		_lawn.set_shader_parameter("wet", wet)


## wind : de 0 (calme) à 1 (grand vent), d'après la météo.
func set_wind(wind: float) -> void:
	if absf(wind - _wind) < 0.01:
		return
	_wind = wind
	for bush: ShaderMaterial in [bush_material, _bush_core]:
		bush.set_shader_parameter("sway_amount", Surface.sway("bush", wind))
	grass_material.set_shader_parameter("sway_amount", Surface.sway("grass", wind))
	crop_material.set_shader_parameter("sway_amount", Surface.sway("crops", wind))
	if _tufts != null:
		for name: String in _leaves:
			if not Decor.LEAVES[name].get("still", false):
				_leaves[name].set_shader_parameter("amplitude", Surface.sway("trees", wind))
		_tufts.set_shader_parameter("amplitude", Surface.sway("tufts", wind))
		_lawn.set_shader_parameter("wind", wind)


## Feuillages qui s'ouvrent autour du joueur, chez lui seulement.
func set_viewer(pos: Vector3) -> void:
	bush_material.set_shader_parameter("viewer", pos)
	_bush_core.set_shader_parameter("viewer", pos)
	grass_material.set_shader_parameter("viewer", pos)
	crop_material.set_shader_parameter("viewer", pos)
	for name: String in _leaves:
		_leaves[name].set_shader_parameter("viewer", pos)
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
				var lean := _lean(patch.pos, IslandData.GRASS_RADIUS * patch.scale)
				multi.set_instance_transform(k, Transform3D(lean * basis, patch.pos - centre))
			var node := MultiMeshInstance3D.new()
			node.multimesh = multi
			node.position = centre
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			node.visibility_range_begin = 0.0 if level == 0 else display.grass_detail
			node.visibility_range_end = display.grass_detail if level == 0 else reach
			add_child(node)


## Couche une touffe le long du sol sans pencher ses brins : chacun garde sa hauteur, et aucun
## ne reste en l'air du côté qui descend.
func _lean(at: Vector3, reach: float) -> Basis:
	var dx := (data.height_at(at.x + reach, at.z) - data.height_at(at.x - reach, at.z)) / (2.0 * reach)
	var dz := (data.height_at(at.x, at.z + reach) - data.height_at(at.x, at.z - reach)) / (2.0 * reach)
	return Basis(Vector3(1.0, dx, 0.0), Vector3.UP, Vector3(0.0, dz, 1.0))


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
	# Les cavernes se dessinent comme des montagnes ordinaires : ni roche à part ni décor.
	var massifs := MapRelief.raise(d, heights)
	for i: int in massifs:
		marks[i] = 0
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
				c = _ground_color(d, marks, i, h, normal.y, false, massifs.has(i))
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
		if b.get("lair", false) and _by_mountain(d, Vector2(b.pos.x, b.pos.z)):
			continue # le décor d'une caverne la trahirait
		var colors := {"well": GLASS,
				"field": Color(0.85, 0.72, 0.30), "town_wall": Color(0.32, 0.30, 0.30), "town_tower": Color(0.25, 0.22, 0.22),
				"castle_wall": Color(0.20, 0.20, 0.26), "castle_tower": Color(0.14, 0.14, 0.20),
				"castle_gate": Color(0.55, 0.12, 0.14), "castle_keep": Color(0.30, 0.31, 0.38),
				"castle_donjon": Color(0.14, 0.14, 0.20), "castle_brazier": Color(0.9, 0.5, 0.2),
				"church": Color(0.96, 0.95, 0.90), "belfry": Color(0.93, 0.76, 0.30), "terrace_wall": Color(0.40, 0.36, 0.32), "terrace_rail": Color(0.40, 0.36, 0.32),
				"terrace_turret": Color(0.32, 0.29, 0.27)}
		for kind: String in CoastPlan.Catalog.DECKS:
			colors[kind] = WOOD_DARK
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


static func _by_mountain(d: IslandData, p: Vector2) -> bool:
	return d.mountains.any(func(lair: Dictionary) -> bool:
		return p.distance_to(lair.pos) < float(lair.clear) + 8.0)


static func _map_rect(img: Image, centre: Vector2, rot: float, size: Vector2, color: Color) -> void:
	var reach := int(size.length() * 0.5 / CELL) + 1
	var cx := roundi((centre.x + HALF) / CELL)
	var cz := roundi((centre.y + HALF) / CELL)
	for z in range(maxi(cz - reach, 0), mini(cz + reach, N - 1) + 1):
		for x in range(maxi(cx - reach, 0), mini(cx + reach, N - 1) + 1):
			var local := (Vector2(x * CELL - HALF, z * CELL - HALF) - centre).rotated(rot)
			if absf(local.x) <= size.x * 0.5 and absf(local.y) <= size.y * 0.5:
				img.set_pixel(x, z, color)
