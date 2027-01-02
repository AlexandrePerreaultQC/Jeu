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
const BuildingPlan := preload("res://src/world/building_plan.gd")
const DeckPlan := preload("res://src/world/deck_plan.gd")
const RoofPlan := preload("res://src/world/roof_plan.gd")
const DeckMesh := preload("res://src/world/deck_mesh.gd")
const CoastPlan := preload("res://src/world/coast_plan.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const SiteModel := preload("res://src/view/site_model.gd")
const SiteView := preload("res://src/view/site_view.gd")
const Styles := preload("res://src/world/island_styles.gd")
const PropField := preload("res://src/view/prop_field.gd")
const PropModel := preload("res://src/view/prop_model.gd")
const PropLooks := preload("res://src/view/prop_looks.gd")
const TownWorks := preload("res://src/view/town_works.gd")
const CastleWorks := preload("res://src/view/castle_works.gd")
const HomeFittings := preload("res://src/view/home_fittings.gd")
const Flames := preload("res://src/view/flames.gd")
const ChestView := preload("res://src/view/chest_view.gd")
const FacadeMesh := preload("res://src/world/facade_mesh.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const BridgeCatalog := preload("res://src/world/bridge_catalog.gd")
const HomeMesh := preload("res://src/world/home_mesh.gd")
## D'aussi loin vers le soleil, une montagne fait encore de l'ombre près de l'œil (m) ; moins, et une ligne entre
## l'ombre et le soleil suit le joueur à son pied.
const SHADOW_FROM := 260.0
const CHEST_SIGHT := 160.0 ## au-delà, un coffre n'est pas dessiné (à ciel ouvert ; dedans, il part avec les meubles)
const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")
const WaterView := preload("res://src/view/water_view.gd")
const WaterSettings := preload("res://src/view/water_settings.gd")
const GroundShader := preload("res://shaders/ground.gdshader")
const GroundLightShader := preload("res://shaders/ground_light.gdshader")
const Style := preload("res://src/world/ground_style.gd")
const Surroundings := preload("res://src/world/lair_surroundings.gd")
const GroundDetails := preload("res://src/view/ground_details.gd")
const AltarView := preload("res://src/view/powers/altar_view.gd")
const VillageDressing := preload("res://src/view/village_dressing.gd")
const Surface := preload("res://src/view/surface_settings.gd")
const BuiltShader := preload("res://shaders/built.gdshader")
const Scorch := preload("res://src/view/scorch.gd")
const BladesShader := preload("res://shaders/blades.gdshader")
const Decor := preload("res://src/view/decor.gd")
const CountrysideView := preload("res://src/view/countryside_view.gd")
const NatureLooks := preload("res://src/view/nature_looks.gd")
const NatureModel := preload("res://src/view/nature_model.gd")
const NatureView := preload("res://src/view/nature_view.gd")
const ScreenEffects := preload("res://src/view/screen_effects.gd")
const Sky3D := preload("res://src/view/sky_settings.gd")

const N := IslandData.N
const CELL := IslandData.CELL
const HALF := IslandData.HALF

const CAVE_SEEN := 150.0      ## m : l'intérieur d'une grotte n'est pas dessiné de plus loin
const SHARP_CREST := 2.5       ## crête plus haute que ses flancs (m) : la diagonale de la case se retourne
const TERRAIN_CHUNK := 64      ## cases par morceau de relief (256 m)
const BLOCK_CHUNK := 256.0     ## côté des blocs de bâtiments : leurs corps, portes et feux
const WALL_CHUNK := 64.0       ## côté des morceaux de murs : on ne dessine que ceux qu'on regarde
## Tailles (m) des petits morceaux de murs que l'on cesse de dessiner quand ils tiennent dans
## un point de l'écran (MeshBuilder.mesh).
const WALL_CRUMBS: Array[float] = [0.3, 0.8]
const FACADE_CHUNK := 48.0     ## morceaux du menu dessin des maisons
const INNER_CHUNK := 24.0      ## morceaux des intérieurs : petits, leur portée est courte
const FURNITURE_NEAR := 26.0   ## plus loin (m), les meubles d'un même carré ne font qu'une maille
const FURNITURE_SHARE := 0.5   ## … ou à cette part de « interior_range », si c'est plus loin
const CASTLE_NEAR := 160.0     ## de même pour le château
const FLUSH := 0.03            ## une fondation s'arrête à ce peu sous le sol
const BRAZIER_SEEN := 240.0    ## portée (m) des flammes du dehors : braseros du château, feux de camp
const FIRE_CHUNK := 128.0      ## morceaux de ces flammes
const TownPlan := preload("res://src/world/town_plan.gd")
const TownCatalog := preload("res://src/world/town_catalog.gd")
const TownMesh := preload("res://src/world/town_mesh.gd")
const LairMesh := preload("res://src/world/lair_mesh.gd")
const Themes := preload("res://src/world/lair_themes.gd")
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
const WOOD_DARK := Color(0.29, 0.18, 0.10)
const SLATE := Color(0.26, 0.31, 0.41, Surface.TILES)
const GLASS := Color(0.16, 0.19, 0.24)
const COMMON := {"stone": STONE, "dark": STONE_DARK, "roof": SLATE, "banner": BANNER}
const BANNER := Color(0.70, 0.13, 0.13)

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
var _castle_props: PropField       ## le château, qu'on détaille de bien plus loin
var _furniture: PropField          ## meubles des maisons, de même : derrière leurs murs, une courte portée suffit
var _hearths := {}                 ## Vector2i -> places (Transform3D) des flammes des âtres
var _braziers := {}                ## Vector2i -> places des flammes du dehors
var nature: NatureView             ## arbres, rochers, buissons, hautes herbes et cultures
var fires := PackedVector3Array()     ## par maison : où poser sa lumière
var lit: Array[bool] = []             ## par maison : a-t-elle un âtre ?
var chests: Array[ChestView] = []     ## dans l'ordre de Chests.sites

var _solid: StandardMaterial3D
var _built: Material            ## murs et toits : pierres, planches, tuiles (ou _solid en léger)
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
var _tell := Callable()

## Calculs menés à la fois par _spread. Pas plus : sur 28 fils, le décor se construit deux fois
## plus lentement que sur 6 (tools/bench_load.gd).
static var lanes := 6


## Part du décor faite après chaque étape, selon leur durée (tools/bench_load.gd).
const BUILD_STEPS := {"_build_sky": 0.0, "_build_terrain": 0.14, "_build_water": 0.24, "_build_buildings": 0.30,
		"_build_lair_roofs": 0.34, "_build_lair_scenes": 0.34, "_build_bridges": 0.34, "_build_vegetation": 0.40,
		"_finish_chunks": 0.93, "_build_dressing": 0.94, "_build_sites": 0.99, "_build_details": 1.0}


## stop : y mettre quelque chose, d'un autre fil, abandonne le décor en route (view_maker.gd).
## tell : reçoit en chemin la part faite, de 0 à 1.
func build(island, stop := [], tell := Callable()) -> void:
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
	_lawn = null
	effects = null
	_wind = -1.0
	var built := ShaderMaterial.new()
	built.shader = BuiltShader
	Decor.dress(built, Surface.BUILT)
	Decor.dress(built, Decor.WALLS)
	_built = built
	if display.screen_effects:
		effects = ScreenEffects.new()
		add_child(effects)
	glow_material = _material()
	glow_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	PropModel.detail = display.model_detail
	props = PropField.new()
	props.name = "props"
	props.merged = display.model_range
	add_child(props)
	_castle_props = PropField.new()
	_castle_props.name = "castle"
	_castle_props.merged = maxf(CASTLE_NEAR, display.model_range)
	add_child(_castle_props)
	_furniture = PropField.new()
	_furniture.name = "furniture"
	_furniture.side = INNER_CHUNK
	_furniture.merged = maxf(FURNITURE_NEAR, display.interior_range * FURNITURE_SHARE)
	_furniture.reach = display.interior_range
	_furniture.shadows = false
	add_child(_furniture)
	_hearths.clear()
	_braziers.clear()
	_tell = tell
	for step: String in BUILD_STEPS:
		if not stop.is_empty():
			break
		call(step)
		_reached(BUILD_STEPS[step])
	_tell = Callable()
	if stop.is_empty():
		set_wind(Surface.wind_strength({}))
	# Les corps entrent dans la scène une fois remplis : ajouter les formes une à une
	# à un corps déjà en place refait sa collision à chaque fois (plus d'une seconde).
	for pair in _bodies:
		pair[0].add_child(pair[1])
	_bodies.clear()


## Part du décor faite, pour qui attend derrière l'écran de chargement.
func _reached(share: float) -> void:
	if _tell.is_valid():
		_tell.call(share)


func _finish_chunks() -> void:
	CountrysideView.build(self, data, _solid, props)
	# Le plus long : il dit où il en est entre l'étape d'avant et la sienne.
	var from: float = BUILD_STEPS._build_vegetation
	props.finish(func(part: float) -> void: _reached(lerpf(from, BUILD_STEPS._finish_chunks, part)))
	_castle_props.finish()
	_furniture.finish()
	_build_flames()
	_flush_chunks()
	_flush_fine(_fine, FACADE_CHUNK, display.facade_range)
	_flush_fine(_inner, INNER_CHUNK, display.interior_range)


func _build_dressing() -> void:
	var dressing := VillageDressing.new()
	dressing.name = "Sol_bourgs"
	add_child(dressing)
	dressing.setup(data, _solid, display.dressing_range)


func _build_details() -> void:
	_details = GroundDetails.new()
	add_child(_details)
	_details.bare = AltarView.clearings(data)
	var marks := _ground_marks(data)
	if display.surface_detail:
		_lawn = ShaderMaterial.new()
		_lawn.shader = BladesShader
		Scorch.watch(_lawn)
		_lawn.render_priority = ScreenEffects.CREVICES.rank + 1
		_lawn.set_shader_parameter("reach", Style.LAWN.range)
		Decor.dress(_lawn, Decor.BLADES)
	_details.setup(data, func(i: int) -> Color:
			return _ground_color(data, marks, i, data.heights[i], _up(data, i)),
			display.surface_detail, _lawn)


## Les villages côtiers, au modèle d'un seul tenant.
func _build_sites() -> void:
	sites.clear()
	for v in data.villages:
		if v.has("coast"):
			_build_site(v.coast, CoastPlan.frame(v))
	if not data.dragon.is_empty(): # ce qui y change : view/dragon_site_view.gd
		_build_site(data.dragon.layout, DragonPlan.frame(data.dragon))


func _build_site(place: String, xf: Transform3D) -> void:
	var site := SiteView.new()
	add_child(site)
	site.setup(place, xf, display)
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
	sun.directional_shadow_pancake_size = SHADOW_FROM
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
	env.fog_sun_scatter = Sky3D.LEAST_SCATTER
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
	var h := data.drawn_heights()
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
			return _terrain_chunk(k % chunks, k / chunks, h, tones, covers, marks))
	for k in built.size():
		var mb: MeshBuilder = built[k]
		if mb.is_empty():
			continue
		var node := MeshInstance3D.new()
		node.mesh = mb.mesh(_ground)
		@warning_ignore("integer_division")
		node.position = _terrain_centre(k % chunks, k / chunks)
		root.add_child(node)
	var body := _body(root)
	body.add_child(_ground_shape(data.solid_heights(), N, CELL, Transform3D.IDENTITY))
	if data.peak != null:
		body.add_child(_ground_shape(data.peak.solid_heights(), data.peak.side(), data.peak.step, data.peak.centre()))


## Un carré de sol de « side » points de côté, tous les « step » mètres, autour de « at » ; NAN : un trou.
static func _ground_shape(heights: PackedFloat32Array, side: int, step: float, at: Transform3D) -> CollisionShape3D:
	var shape := HeightMapShape3D.new()
	shape.map_width = side
	shape.map_depth = side
	for i in heights.size():
		heights[i] /= step
	shape.map_data = heights
	var collision := CollisionShape3D.new()
	collision.shape = shape
	collision.transform = at.scaled_local(Vector3.ONE * step)
	return collision


static func _terrain_centre(cx: int, cz: int) -> Vector3:
	return Vector3((cx + 0.5) * TERRAIN_CHUNK * CELL - HALF, 0, (cz + 0.5) * TERRAIN_CHUNK * CELL - HALF)


## Un morceau de relief. Plusieurs se calculent à la fois : ne fait que lire l'île.
func _terrain_chunk(cx: int, cz: int, h: PackedFloat32Array, tones: PackedColorArray, covers: Dictionary,
		marks: PackedByteArray) -> MeshBuilder:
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
			_ when TownWorks.has(b): _town_work(chunk, xf, b, look)
			_ when CastleWorks.has(b): _castle(chunk, xf, b, depth, look)
			_ when BuildingPlan.is_prop(b.kind): _prop(chunk, xf, b)
			"well": _well(mb, body, xf, depth)
			"field": pass # les cultures : _build_crops
			"terrace_wall", "terrace_rail":
				if b.kind == "terrace_wall":
					TownMesh.terrace_wall(mb, xf, s, look)
				else:
					TownMesh.terrace_rail(mb, xf, s, look)
				_collide_box(body, xf, Vector3(-s.x * 0.5, -depth, -s.z * 0.5), s * Vector3(0.5, 1.0, 0.5))
			"terrace_turret":
				TownMesh.terrace_turret(mb, chunk.glow, xf, s, look)
				_collide_box(body, xf, Vector3(-s.x * 0.5, -depth, -s.z * 0.5), s * Vector3(0.5, 1.0, 0.5))
			"castle_brazier":
				_add_fitting(HomeFittings.brazier(b), xf)
				_collide_box(body, xf, Vector3(-s.x * 0.5, -depth, -s.z * 0.5), s * Vector3(0.5, 1.0, 0.5))
		var decks := DeckPlan.make(b)
		if not decks.is_empty():
			DeckMesh.build(mb, xf, decks, look.stone.lightened(0.04), PropLooks.house(b) != "" or TownWorks.has(b))
			for ramp: Dictionary in decks.ramps:
				if ramp.draw == "crate":
					for crate: Array in HomeFittings.pile(ramp, Styles.at(data, b.pos.x, b.pos.z)):
						props.add(crate[0], xf * (crate[1] as Transform3D))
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
		var fires := Themes.fires(data, lair)
		var room: Dictionary = LairRooms.ROOMS.get(lair.boss, {})
		if not room.is_empty(): # salle à thème : ne restent que les torches de la galerie
			var hall := float(spec.radius) + 2.0
			torches = torches.filter(func(t: Dictionary) -> bool:
					return Vector2(t.flame.x, t.flame.z).distance_to(lair.pos) > hall)
			var node := LairRoom.new()
			chunk.node.add_child(node)
			node.setup(lair, room, chunk.mb, chunk.glow)
		for torch: Dictionary in torches:
			CaveNetMesh.bracket(chunk.mb, torch)
		_add_torches(chunk, torches)
		_collide(chunk.body, rock, Transform3D.IDENTITY)
		for at: Vector3 in fires:
			_add_fitting([Themes.fire(lair), Transform3D.IDENTITY], Transform3D(Basis.IDENTITY, at))
			var light := OmniLight3D.new()
			light.light_color = CaveMesh.FIRE_LIGHT
			light.omni_range = CaveMesh.FIRE_RANGE
			light.light_energy = CaveMesh.FIRE_ENERGY
			light.light_specular = 0.0
			light.position = at + Vector3.UP * 2.0
			light.distance_fade_enabled = true
			light.distance_fade_begin = CaveMesh.FIRE_SEEN
			chunk.node.add_child(light)


## Les ouvrages dressés dans les repaires (lair_themes.gd) ; leurs blocs pleins sont des bâtiments comme les autres. À
## ciel ouvert, les vasques s'allument le soir (light_plan.gd).
func _build_lair_scenes() -> void:
	for lair: Dictionary in data.lairs:
		for piece: Array in Themes.scene(lair):
			_add_fitting([piece[0], Transform3D.IDENTITY], piece[1])
		if not lair.spec.has("fires"):
			for at in Themes.ring_fires(lair):
				props.add(Themes.fire(lair), Transform3D(Basis.IDENTITY, at))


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
	for piece: Array in CaveNetMesh.works(data, cave):
		_add_fitting([piece[0], Transform3D.IDENTITY], piece[1])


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
	var depth := _foundation(xf, b.size.x * 0.5, b.size.z * 0.5)
	if PropLooks.house(b) != "":
		HomeMesh.around_model(out.walls, xf, out.plan, depth)
	else:
		HomeMesh.build(out.walls, out.glow, xf, b, out.plan, depth, out.detail, out.inner)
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
	if PropLooks.house(b) != "" and open:
		_add_fitting([PropLooks.house(b), Transform3D.IDENTITY], xf) # et ses feux de camp
	elif PropLooks.house(b) != "":
		props.add(PropLooks.house(b), xf)
	var reach := CHEST_SIGHT if open else minf(CHEST_SIGHT, display.interior_range)
	for item: Dictionary in HomeFittings.items(plan):
		if PropLooks.holds(b, item.kind):
			continue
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
					for off: float in [strip.near, minf(strip.far, gable.half)]:
						points.append(f * Vector3(side * off, maxf(gable.base, RoofPlan.gable_top(gable, off) - T), z))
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
		if field != _furniture:
			_braziers.get_or_add(_square(at.origin, FIRE_CHUNK), []).append(flame)
		else:
			_hearths.get_or_add(_square(at.origin, INNER_CHUNK), []).append(flame)


## Le carré de cette largeur où tombe ce point.
static func _square(at: Vector3, wide: float) -> Vector2i:
	return Vector2i(floori(at.x / wide), floori(at.z / wide))


func _build_flames() -> void:
	for places: Array in _hearths.values():
		_add_flames(places, display.interior_range + INNER_CHUNK)
	for places: Array in _braziers.values():
		_add_flames(places, BRAZIER_SEEN + FIRE_CHUNK)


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
	var themed := Themes.prop(b)
	if not themed.is_empty():
		props.add(themed[0], xf.scaled_local(themed[1]))
		return
	var look := _look(b)
	if is_same(look, COMMON):
		look = TownMesh.PLAIN
	LairMesh.build(chunk.mb, xf, PlaceCatalog.PROPS[b.kind].shape, b.size, b.tint, look.get("rock", LairMesh.ROCK))


## Un ouvrage de ville : ses modèles, leurs feux, et sa maçonnerie qui descend sous le sol.
func _town_work(chunk: Dictionary, xf: Transform3D, b: Dictionary, look: Dictionary) -> void:
	for piece in TownWorks.pieces(b):
		_add_fitting(piece, xf)
	var half := Vector3(b.size.x * 0.5, 0, b.size.z * 0.5)
	_collide_box(chunk.body, xf, -half - Vector3(0, TownWorks.DEEP, 0), half + Vector3(0, TownWorks.solid_height(b), 0))
	if b.kind != "gate_leaf":
		chunk.mb.box(xf, -half - Vector3(0, TownWorks.DEEP, 0), half, look.stone)


## Un ouvrage du château : ses modèles, ses battants sur leurs gonds, ses masses pleines et sa fondation.
func _castle(chunk: Dictionary, xf: Transform3D, b: Dictionary, depth: float, look: Dictionary) -> void:
	for piece in CastleWorks.pieces(b):
		_add_fitting(piece, xf, _castle_props)
	for leaf in CastleWorks.leaves(b):
		var pivot := Node3D.new()
		pivot.name = "castle_leaf"
		pivot.transform = xf * (leaf[1] as Transform3D)
		pivot.set_meta("open", pivot.rotation.y + float(leaf[2]))
		add_child(pivot)
		PropModel.build(pivot, leaf[0])
		_doors.append(pivot)
	var body: StaticBody3D = chunk.body
	var boxes: Array[AABB] = []
	match b.kind:
		"castle_wall", "castle_donjon":
			boxes.append(AABB(Vector3(-b.size.x * 0.5, 0, -b.size.z * 0.5), b.size))
		"castle_gate":
			boxes = CastleWorks.gate_boxes(b.size)
			var door := CastleWorks.gate_door(b.size)
			_door_shapes.append(_collide_box(body, xf, door.position - Vector3(0, depth, 0), door.end))
		"castle_keep":
			boxes = ThroneHall.walls()
			_door_shapes.append(_collide_box(body, xf, ThroneHall.door().position, ThroneHall.door().end))
			var rack: Vector3 = PlaceCatalog.PROPS[ThroneHall.RACK].size
			for at in ThroneHall.racks():
				_collide_box(body, xf * at, Vector3(-rack.x * 0.5, 0, -rack.z * 0.5), Vector3(rack.x * 0.5, rack.y, rack.z * 0.5))
				props.add(PropLooks.of(ThroneHall.RACK, Styles.CASTLE), xf * at)
			# Braseros aux quatre coins : des repères pour s'orienter pendant le combat.
			var corner := ThroneHall.HALF - 0.9
			for x: float in [-corner, corner]:
				for z: float in [-corner, corner]:
					_add_fitting([PropLooks.of("brazier", Styles.CASTLE), Transform3D(Basis.IDENTITY, Vector3(x, 0, z))], xf)
	for box in boxes:
		var low := box.position
		if low.y == 0.0: # un linteau ne descend pas en fondation
			low.y = -depth
			chunk.mb.box(xf, low, Vector3(box.end.x, -FLUSH, box.end.z), look.stone)
		_collide_box(body, xf, low, box.end)
	for tower in CastleWorks.round_towers(b):
		_collide_round(body, xf * Transform3D(Basis.IDENTITY, tower[0]), tower[1], tower[2], depth)


## Le puits et son campanile (la cloche, qui se balance : bell_view.gd), sur un pied de pierre jusque sous la pente.
func _well(mb: MeshBuilder, body: StaticBody3D, xf: Transform3D, depth: float) -> void:
	props.add(PropLooks.of("well", Styles.at(data, xf.origin.x, xf.origin.z)), xf)
	mb.cone(xf, Vector3(0, -depth, 0), 1.1, 1.1, depth, 8, STONE)
	var shape := CylinderShape3D.new()
	shape.radius = 1.2
	shape.height = depth + 0.9
	_collide(body, shape, xf * Transform3D(Basis.IDENTITY, Vector3(0, (0.9 - depth) * 0.5, 0)))


func _collide_round(body: StaticBody3D, xf: Transform3D, radius: float, top: float, depth: float) -> void:
	var shape := CylinderShape3D.new()
	shape.radius = radius
	shape.height = top + depth
	_collide(body, shape, xf * Transform3D(Basis.IDENTITY, Vector3(0, (top - depth) * 0.5, 0)))


# --- Ponts ------------------------------------------------------------------

## Un morceau droit entre deux points (x, y) d'un tablier, de « low » à « high » au-dessus d'eux.
func _collide_strip(body: StaticBody3D, xf: Transform3D, ends: Array[Vector2], low: float, high: float, z0: float, z1: float) -> void:
	var points := PackedVector3Array()
	for end in ends:
		for y: float in [low, high]:
			for z: float in [z0, z1]:
				points.append(Vector3(end.x, end.y + y, z))
	var shape := ConvexPolygonShape3D.new()
	shape.points = points
	_collide(body, shape, xf)


func _build_bridges() -> void:
	for bridge in data.bridges:
		var pos: Vector3 = bridge.pos
		var xf := Transform3D(Basis(Vector3.UP, bridge.rot), pos)
		var chunk := _chunk(pos)
		var mb: MeshBuilder = chunk.mb
		var body: StaticBody3D = chunk.body
		var half: float = bridge.length * 0.5
		const W := IslandData.BRIDGE_HALF_WIDTH
		var model := BridgeCatalog.model(bridge)
		_add_fitting([model[0], Transform3D.IDENTITY.scaled(Vector3(model[1], 1.0, 1.0))], xf)
		# Le tablier et ses garde-corps suivent sa courbe, par morceaux droits.
		var steps := 1 if bridge.rise == 0.0 else BridgeCatalog.STEPS
		for k in steps:
			var ends: Array[Vector2] = []
			for i: int in [k, k + 1]:
				var share := 2.0 * i / steps - 1.0
				ends.append(Vector2(share * half, BridgeCatalog.arch(bridge.rise, share)))
			_collide_strip(body, xf, ends, -BridgeCatalog.DEPTH, 0.0, -W, W)
			for z: float in [-W + 0.12, W - 0.12]:
				_collide_strip(body, xf, ends, 0.0, BridgeCatalog.RAIL, z - 0.12, z + 0.12)
		# Là où le lit est plus creux que ses piles, leur pied continue.
		for x: float in [-half * WaterSettings.PIER_AT, half * WaterSettings.PIER_AT]:
			var p := xf * Vector3(x, 0, 0)
			var low := data.height_at(p.x, p.z) - pos.y - 0.6
			if low < BridgeCatalog.FOOT:
				mb.box(xf, Vector3(x - WaterSettings.PIER_HALF, low, -W + 0.2),
						Vector3(x + WaterSettings.PIER_HALF, BridgeCatalog.FOOT, W - 0.2), STONE_DARK)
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

## Tout ce qui pousse, les rochers et les pierres (nature_view.gd), et ce qui arrête un corps au pied des arbres. Les sapins semés sur
## les montagnes creuses s'ajoutent à ceux de l'île, sans collision : personne n'y monte.
func _build_vegetation() -> void:
	nature = NatureView.new()
	nature.name = "Vegetation"
	add_child(nature)
	var plants := NatureLooks.of_trees(data, data.trees)
	plants.append_array(NatureLooks.of_trees(data, _peak_trees))
	plants.append_array(NatureLooks.of_bushes(data))
	plants.append_array(NatureLooks.of_grass(data))
	plants.append_array(NatureLooks.of_crops(data))
	nature.plant(plants, display)
	var trunk_shapes := {}
	for t in data.trees:
		# Une forme par type et par taille arrondie : l'échelle est dans la forme.
		var size := snappedf(t.scale, 0.1)
		var id := [t.kind, size]
		if not trunk_shapes.has(id):
			var shape := CylinderShape3D.new()
			shape.radius = IslandData.trunk_radius(t.kind) * size
			shape.height = IslandData.TRUNKS[t.kind][1] * size
			trunk_shapes[id] = shape
		var shape: CylinderShape3D = trunk_shapes[id]
		var lift := 0.35 * size if t.kind == "rock" else shape.height * 0.5
		_collide(_chunk(t.pos).body, shape, Transform3D(Basis.IDENTITY, t.pos + Vector3(0, lift, 0)))


## night : de 0 (jour) à 1 (nuit).
func set_night(night: float) -> void:
	NatureModel.set_night(night)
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
	NatureModel.set_wind(wind)
	if _lawn != null:
		_lawn.set_shader_parameter("wind", wind)


## Feuillages qui s'ouvrent autour du joueur, chez lui seulement.
func set_viewer(pos: Vector3) -> void:
	NatureModel.set_viewer(pos)
	_details.update(pos)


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
