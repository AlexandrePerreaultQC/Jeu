extends Node3D
## La météorite chez le joueur : la boule de feu qui descend du ciel, sa cible qui rougit au
## sol, l'impact, puis le cratère (137.1, « le cœur de braise »). Apparence seule : lit MatchClient.meteor.
## Modèles : assets/decor/objets/meteorite.res, meteorite_feu.res et cratere.res (tools/concepts/ia/divers/divers_du_jeu.py).
## Le cratère épouse le relief : ses sommets y sont posés un à un, sur un autre cœur, pendant la chute.

const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const BodyLights := preload("res://src/view/body_lights.gd")
const Decor := preload("res://src/view/decor.gd")
const GroundPatch := preload("res://src/view/ground_patch.gd")
const PropModel := preload("res://src/view/prop_model.gd")
const SiteGlows := preload("res://src/view/site_glows.gd")
const SiteModel := preload("res://src/view/site_model.gd")
const FlameCard := preload("res://src/view/flame_card.gd")
const MantleShader := preload("res://shaders/meteor_mantle.gdshader")
const Scorch := preload("res://src/view/scorch.gd")
const ScorchShader := preload("res://shaders/meteor_scorch.gdshader")

# --- Réglages (mètres et secondes) ---
const COME_FROM := Vector3(-400.0, 800.0, -260.0) ## d'où elle arrive, depuis le point visé
const CATCH_UP := 0.15        ## part de l'écart avec le serveur rattrapée à chacune de ses nouvelles
const RESYNC := 0.5           ## écart (s) au-delà duquel on suit le serveur d'un coup
const SIZE := 10.0            ## rayon de la roche
const TRAIL := 18             ## flammes de la traînée
const TRAIL_STEP := 15.0     ## traînée longue : elle va vite
const TRAIL_WIDE := 30.0      ## largeur d'une flamme près de la roche, et à la queue
const TRAIL_THIN := 8.0
const TRAIL_LONG := 46.0      ## longueur d'une flamme, dans le sens de la traînée
const BEAM_HEIGHT := 260.0    ## colonne de lueur au point visé, vue de très loin
const FLASH_SECONDS := 1.6
const WAVE_REACH := 32.0      ## l'onde de poussière s'étend jusque-là
const SPIN := 1.4             ## la roche tourne autour de la ligne de sa chute (radians par seconde) : ses lames restent derrière
const HALO := {"radius": 34.0, "color": "ff6a28"} ## lueur sans bord autour de la roche
const AIM_LIFT := 0.16

const MODEL_RADIUS := 7.0     ## rayon d'impact pour lequel le cratère est fait : un autre l'agrandit
const CRATER_LIFT := 0.03     ## hauteurs au-dessus du relief (m), de bas en haut : la suie, la terre soulevée, la lave au fond
const SCORCH_LIFT := 0.05
const LAVA_LIFT := 0.09
const SOOT_RADIUS := 12.0      ## tache de suie, puis ses rayons (m)
const RAYS_RADIUS := 15.5
const SCORCH_REACH := 18.5    ## la suie s'arrête avant (meteor_scorch.gdshader)
const LAVA := {"family": "divers", "paint": "lave", "radius": 5.4, "waves": [[5.0, 0.06, 0.0], [8.0, 0.05, 1.0]], "scale": 1.47}
const NO_GRASS := 12.4        ## l'herbe rase et les petites choses du sol ont brûlé jusque-là (shaders/scorched.gdshaderinc)
const GLOW := {"at": Vector3(0.0, 1.6, 0.0), "color": Color("ff6a28"), "energy": 1.7, "range": 12.0, "flicker": true} ## la lave éclaire autour d'elle
const GLOW_REACH := 90.0
const SMOKES := 3
const NO_TASK := -1
const EMBER := Color(1.0, 0.45, 0.06)
const HOT := Color(1.0, 0.82, 0.30)
const AIM := Color(1.0, 0.18, 0.05, 0.30)

var _data: IslandData
var _client: MatchClient
var _spot := Vector3.INF
var _radius := 1.0
var _ball: Node3D
var _flames: Array[MeshInstance3D] = []
var _aim: MeshInstance3D
var _beam: MeshInstance3D
var _crater: Node3D
var _burst: Node3D
var _light: OmniLight3D
var _since_impact := 0.0
var _left := 0.0             ## secondes de chute affichées : comptées à chaque image
var _heard := 0.0            ## dernier compte reçu du serveur
var _clock := 0.0
var _task := NO_TASK         ## le cratère qui se calcule
var _made := {}              ## son résultat : {crater, scorch}, des tableaux de maille autour de _spot
var _lights := BodyLights.new()

static var _shape: Array     ## les pièces du cratère, à plat


## Déplie d'avance les modèles (warmup.gd).
static func prepare() -> void:
	PropModel.prepare(["meteorite", "meteorite_feu"] as Array[String])
	if _shape.is_empty():
		_shape = PropModel.loose("cratere")


func setup(data: IslandData, client: MatchClient) -> void:
	_data = data
	_client = client
	_burn(0.0)


func _exit_tree() -> void:
	_settle()
	_burn(0.0)


## Vrai tant que la roche est dans le ciel (tests et images).
func falling() -> bool:
	return _ball != null


func cratered() -> bool:
	return _crater != null


func _process(delta: float) -> void:
	_clock += delta
	var mark: Dictionary = _client.meteor if _client != null else {}
	if mark.is_empty():
		if _spot != Vector3.INF:
			_reset()
		return
	if _spot != mark.pos:
		_reset()
		_spot = mark.pos
		_radius = mark.radius
	var left: float = mark.left
	if left > 0.0:
		_show_fall(_glide(left, delta) / float(mark.fall), delta)
	elif _crater == null:
		# Vue tomber : éclat et onde ; arrivé après coup : le cratère seul.
		var seen := _ball != null
		_clear_fall()
		_build_crater()
		if seen:
			_build_burst()
	if _burst != null:
		_animate_burst(delta)
	if _crater != null:
		_lights.update(delta)


## Le serveur ne donne le compte que quelques fois par seconde : entre deux nouvelles, on
## le fait courir à chaque image, et l'écart se rattrape en douceur.
func _glide(left: float, delta: float) -> float:
	if _ball == null or absf(left - _left) > RESYNC:
		_left = left
	else:
		_left -= delta
		if left != _heard:
			_left = lerpf(_left, left, CATCH_UP)
	_heard = left
	_left = maxf(_left, 0.0)
	return _left


func _reset() -> void:
	_clear_fall()
	_settle()
	_made = {}
	_burn(0.0)
	for node: Node in [_crater, _burst]:
		if node != null:
			node.queue_free()
	_crater = null
	_burst = null
	_spot = Vector3.INF


func _clear_fall() -> void:
	for node: Node in [_ball, _aim, _beam]:
		if node != null:
			node.queue_free()
	_ball = null
	_aim = null
	_beam = null
	_flames.clear()


static func _glowing(color: Color) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.disable_fog = true # elle se voit de toute l'île, brouillard compris
	mat.albedo_color = color
	if color.a < 1.0:
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mat


static func _blob(size: Vector3, color: Color, material: Material) -> MeshInstance3D:
	var mb := MeshBuilder.new()
	mb.blob(Vector3.ZERO, size, color)
	var node := MeshInstance3D.new()
	node.mesh = mb.mesh(material)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node


func _show_fall(share: float, delta: float) -> void:
	if _ball == null:
		_build_fall()
	_ball.position = _spot + COME_FROM * clampf(share, 0.0, 1.0)
	var back := COME_FROM.normalized()
	_ball.get_child(0).rotate(back, delta * SPIN)
	for k in _flames.size():
		var flame := _flames[k]
		var far := float(k) / TRAIL
		var wave := Vector3(sin(_clock * 9.0 + k * 1.7), cos(_clock * 7.0 + k * 2.3), sin(_clock * 8.0 + k)) \
				* (0.4 + k * 0.17)
		# Son pied vers la roche, sa pointe vers le ciel d'où elle vient.
		var wide := lerpf(TRAIL_WIDE, TRAIL_THIN, far) * (1.0 + 0.14 * sin(_clock * 13.0 + k))
		var side := back.cross(Vector3.FORWARD).normalized()
		flame.transform = Transform3D(
				Basis(side * wide, back * TRAIL_LONG, side.cross(back) * wide),
				back * (SIZE * 0.2 + k * TRAIL_STEP) + wave)
	# La cible bat de plus en plus vite.
	var mat: StandardMaterial3D = _aim.mesh.surface_get_material(0)
	mat.albedo_color.a = AIM.a * (0.7 + 0.5 * absf(sin(_clock * lerpf(9.0, 3.0, share))))


static func _mantle() -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = MantleShader
	material.set_shader_parameter("flames", Decor.picture("meteorite_manteau"))
	return material


static func _soot() -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = ScorchShader
	material.set_shader_parameter("rays", Decor.picture("meteorite_brulure"))
	material.set_shader_parameter("noise_map", Decor.picture("bruit"))
	return material


## Ses matières à elle, montrées une fois derrière l'écran de chargement (warmup.gd) : sinon la roche, dès
## qu'elle entre dans l'image, puis la fumée du cratère figent la première partie.
static func sample(parent: Node3D, at: Vector3) -> void:
	var nodes: Array[GeometryInstance3D] = []
	for material: Material in [_mantle(), _soot(), SiteModel.paints(LAVA.family).ciel, _glowing(AIM)]:
		var node := MeshInstance3D.new()
		node.mesh = QuadMesh.new()
		node.material_override = material
		nodes.append(node)
	var flame := MeshInstance3D.new()
	flame.mesh = FlameCard.mesh(FlameCard.paint(HOT, EMBER, {}))
	nodes.append(flame)
	var grains := MultiMesh.new() # ce que CPUParticles3D dessine
	grains.transform_format = MultiMesh.TRANSFORM_3D
	grains.use_colors = true
	grains.use_custom_data = true
	grains.mesh = _smoke_mesh()
	grains.instance_count = 1
	grains.set_instance_transform(0, Transform3D.IDENTITY)
	grains.set_instance_color(0, Color.WHITE)
	var smoke := MultiMeshInstance3D.new()
	smoke.multimesh = grains
	nodes.append(smoke)
	for node in nodes:
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(node)
		node.global_position = at


func _build_fall() -> void:
	prepare()
	_task = WorkerThreadPool.add_task(_compute.bind(_data, _spot, _radius, _shape, _lava_layer()), false, "impact")
	_ball = Node3D.new()
	var rock := Node3D.new()
	_ball.add_child(rock)
	for piece in PropModel.build(rock, "meteorite"):
		piece.material_override = SiteModel.paints(LAVA.family).ciel # elle se voit de toute l'île, brouillard compris
		piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for piece in PropModel.build(_ball, "meteorite_feu"):
		piece.material_override = _mantle()
		piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	SiteGlows.halos(_ball, [[0.0, 0.0, 0.0, HALO.color, HALO.radius]])
	for k in TRAIL:
		var far := float(k) / TRAIL
		var flame := MeshInstance3D.new()
		flame.mesh = FlameCard.mesh(FlameCard.paint(HOT.lerp(EMBER, far), EMBER.lerp(Color(0.55, 0.12, 0.05), far),
				{"seed": k * 0.37, "cover": lerpf(1.0, 0.45, far), "smoke": 1.0 if far > 0.4 else 0.0}))
		flame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		flame.extra_cull_margin = TRAIL_LONG
		_flames.append(flame)
		_ball.add_child(flame)
	add_child(_ball)
	_ball.position = _spot + COME_FROM
	_aim = _patch(GroundPatch.lay(_data, _spot, GroundPatch.blob(_radius), AIM_LIFT), _glowing(AIM))
	add_child(_aim)
	var column := CylinderMesh.new()
	column.top_radius = 0.4
	column.bottom_radius = 2.2
	column.height = BEAM_HEIGHT
	column.cap_top = false
	column.cap_bottom = false
	column.material = _glowing(Color(1.0, 0.4, 0.08, 0.13))
	_beam = MeshInstance3D.new()
	_beam.mesh = column
	_beam.position = _spot + Vector3.UP * BEAM_HEIGHT * 0.5
	_beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_beam)


## Une maille posée autour du point d'impact.
func _patch(arrays: Array, material: Material) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = GroundPatch.mesh(arrays)
	node.mesh.surface_set_material(0, material)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.position = _spot
	return node


## Jusqu'à quelle distance de l'impact l'herbe a brûlé (m).
func _burn(radius: float) -> void:
	Scorch.burn(Vector4(_spot.x, _spot.z, radius, 0.0) if radius > 0.0 else Vector4.ZERO)


func _settle() -> void:
	if _task != NO_TASK:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = NO_TASK


static func _lava_layer() -> int:
	return SiteModel.layer(LAVA.family, LAVA.paint)


## Sur un autre cœur : le cratère, chaque sommet à la hauteur du relief sous lui, et la suie.
func _compute(data: IslandData, spot: Vector3, radius: float, shape: Array, lava: int) -> void:
	var big := radius / MODEL_RADIUS
	var turn := Basis(Vector3.UP, fposmod(float(hash(Vector2(spot.x, spot.z))), TAU)) # deux cratères ne se ressemblent pas
	var crater := []
	for piece: Dictionary in shape:
		var laid := _drape(data, spot, piece.parts.arrays, turn.scaled(Vector3.ONE * big))
		if crater.is_empty():
			crater = laid
		else:
			_join(crater, laid)
	_join(crater, _lava(data, spot, big, lava))
	_made = {"crater": crater, "scorch": GroundPatch.lay(data, spot, GroundPatch.blob(SCORCH_REACH * big), SCORCH_LIFT)}


static func _drape(data: IslandData, spot: Vector3, flat: Array, turn: Basis) -> Array:
	const STEP := 0.25 # m : de quoi mesurer la pente
	var out := flat.duplicate()
	var points: PackedVector3Array = flat[Mesh.ARRAY_VERTEX].duplicate()
	var normals: PackedVector3Array = flat[Mesh.ARRAY_NORMAL].duplicate()
	for k in points.size():
		var p := turn * points[k]
		var n := (turn * normals[k]).normalized()
		var x := spot.x + p.x
		var z := spot.z + p.z
		var ground := data.surface_at(x, z)
		var slope := Vector2(data.surface_at(x + STEP, z) - ground, data.surface_at(x, z + STEP) - ground) / STEP
		points[k] = Vector3(p.x, p.y + ground - spot.y + CRATER_LIFT, p.z)
		normals[k] = Vector3(n.x - slope.x * n.y, n.y, n.z - slope.y * n.y).normalized()
	out[Mesh.ARRAY_VERTEX] = points
	out[Mesh.ARRAY_NORMAL] = normals
	return out


## La lave au fond, dans la matière du cratère (site_common.gdshaderinc : ton et parts de la teinte, couche dans l'alpha).
static func _lava(data: IslandData, spot: Vector3, big: float, layer: int) -> Array:
	var out := GroundPatch.lay(data, spot, GroundPatch.blob(LAVA.radius * big, LAVA.waves), LAVA_LIFT)
	var colors := PackedColorArray()
	var spots: PackedVector2Array = out[Mesh.ARRAY_TEX_UV]
	var away := PackedVector2Array()
	for k in spots.size():
		spots[k] *= float(LAVA.scale) / big
		colors.append(Color(1.0, 1.0 / 3.0, 1.0 / 3.0, layer / 255.0))
		away.append(Vector2(1.0, 0.0))
	out[Mesh.ARRAY_TEX_UV] = spots
	out[Mesh.ARRAY_COLOR] = colors
	out[Mesh.ARRAY_TEX_UV2] = away
	return out


static func _join(into: Array, more: Array) -> void:
	var base: int = into[Mesh.ARRAY_VERTEX].size()
	for key: int in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_TEX_UV2, Mesh.ARRAY_COLOR]:
		var all: Variant = into[key].duplicate()
		all.append_array(more[key])
		into[key] = all
	var index: PackedInt32Array = into[Mesh.ARRAY_INDEX].duplicate()
	for i: int in more[Mesh.ARRAY_INDEX]:
		index.append(base + i)
	into[Mesh.ARRAY_INDEX] = index


## Le cratère : dalles d'obsidienne sur la lave, terre cuite soulevée, éclats semés autour, suie, fumée ; l'herbe a brûlé.
func _build_crater() -> void:
	prepare()
	if _made.is_empty() and _task == NO_TASK: # arrivé après coup
		_compute(_data, _spot, _radius, _shape, _lava_layer())
	_settle()
	_crater = Node3D.new()
	add_child(_crater)
	var big := _radius / MODEL_RADIUS
	var soot := _soot()
	soot.set_shader_parameter("soot_radius", SOOT_RADIUS * big)
	soot.set_shader_parameter("rays_radius", RAYS_RADIUS * big)
	_crater.add_child(_patch(_made.scorch, soot))
	var earth := _patch(_made.crater, SiteModel.paints(LAVA.family).plein)
	earth.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	_crater.add_child(earth)
	_made = {}
	_burn(NO_GRASS * big)
	var glow := Node3D.new()
	glow.position = _spot
	_crater.add_child(glow)
	_lights = BodyLights.new()
	_lights.start(true, GLOW_REACH)
	_lights.add(glow, GLOW)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(Vector2(_spot.x, _spot.z))
	for k in SMOKES:
		_crater.add_child(_smoke(Vector3(rng.randf_range(-3.0, 3.0), 0.0, rng.randf_range(-3.0, 3.0))))


func _smoke(off: Vector3) -> CPUParticles3D:
	var smoke := CPUParticles3D.new()
	smoke.position = _spot + off
	smoke.amount = 36
	smoke.lifetime = 4.5
	smoke.preprocess = 4.0
	smoke.direction = Vector3.UP
	smoke.spread = 12.0
	smoke.gravity = Vector3(0.25, 0.3, 0.1)
	smoke.initial_velocity_min = 0.7
	smoke.initial_velocity_max = 1.4
	smoke.scale_amount_min = 0.3
	smoke.scale_amount_max = 1.0
	var grow := Curve.new()
	grow.add_point(Vector2(0.0, 0.3))
	grow.add_point(Vector2(0.6, 1.0))
	grow.add_point(Vector2(1.0, 0.1))
	smoke.scale_amount_curve = grow
	smoke.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	smoke.emission_sphere_radius = 0.9
	smoke.mesh = _smoke_mesh()
	smoke.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return smoke


static func _smoke_mesh() -> Mesh:
	var mb := MeshBuilder.new()
	mb.blob(Vector3.ZERO, Vector3.ONE * 0.5, Color.WHITE)
	return mb.mesh(_glowing(Color(0.14, 0.12, 0.12, 0.17)))


func _build_burst() -> void:
	_since_impact = 0.0
	_burst = Node3D.new()
	_burst.position = _spot
	add_child(_burst)
	_burst.add_child(_blob(Vector3.ONE, Color.WHITE, _glowing(Color(1.0, 0.78, 0.35, 0.8))))
	var wave := Node3D.new()
	_burst.add_child(wave)
	var dust := _glowing(Color(0.45, 0.37, 0.30, 0.6))
	for k in 44:
		var puff := _blob(Vector3(1.2, 0.8, 1.2) * (1.0 + 0.6 * absf(sin(k * 2.7))), Color.WHITE, dust)
		puff.position = Vector3(cos(k * TAU / 44.0), 0.0, sin(k * TAU / 44.0))
		wave.add_child(puff)
	_light = OmniLight3D.new()
	_light.light_color = Color(1.0, 0.6, 0.25)
	_light.omni_range = 60.0
	_light.position.y = 6.0
	_burst.add_child(_light)


func _animate_burst(delta: float) -> void:
	_since_impact += delta
	var k := _since_impact / FLASH_SECONDS
	if k >= 1.0:
		_burst.queue_free()
		_burst = null
		return
	var out := 1.0 - (1.0 - k) * (1.0 - k)
	var flash: MeshInstance3D = _burst.get_child(0)
	flash.scale = Vector3.ONE * lerpf(2.0, _radius * 1.7, out)
	var flash_mat: StandardMaterial3D = flash.mesh.surface_get_material(0)
	flash_mat.albedo_color.a = 0.8 * maxf(1.0 - k * 2.2, 0.0)
	var wave: Node3D = _burst.get_child(1)
	var reach := lerpf(3.0, WAVE_REACH, out)
	for i in wave.get_child_count():
		var puff: MeshInstance3D = wave.get_child(i)
		var p := Vector2.from_angle(i * TAU / wave.get_child_count()) * reach * (1.0 + 0.3 * sin(i * 4.3))
		puff.position = Vector3(p.x, _data.height_at(_spot.x + p.x, _spot.z + p.y) - _spot.y + 0.8, p.y)
		puff.scale = Vector3.ONE * lerpf(0.8, 2.2, out) * (1.0 - k)
	_light.light_energy = 8.0 * (1.0 - k)
