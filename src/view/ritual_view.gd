extends Node3D
## La résurrection à l'église : un cercle se trace au sol, des étincelles montent en spirale
## vers une colonne de lumière qui s'élève et s'avive avec le rituel, et l'allié revient dans un
## éclat. Partie et vidéo d'intro.

const ReviveRules := preload("res://src/game/revive_rules.gd")
const Footing := preload("res://src/view/footing.gd")
const Beam := preload("res://shaders/ritual_beam.gdshader")
const Circle := preload("res://shaders/ritual_circle.gdshader")
const Motes := preload("res://shaders/ritual_motes.gdshader")

const HEIGHT := 300.0          ## sommet de la colonne à la fin du rituel (m)
const HEIGHT_AT_START := 0.3   ## … et au début, en part de ce sommet
const TINT := Color(1.0, 0.93, 0.74)      ## or pâle
const CORE := Color(1.0, 0.99, 0.95)
## Couches de la colonne : rayon (m), couleur, force, finesse du cœur, part des filets.
const LAYERS := [
	[0.55, CORE, 0.75, 1.6, 0.25],
	[1.3, TINT, 0.4, 2.2, 0.8],
	[2.6, TINT, 0.14, 2.6, 0.6],
]
const CIRCLE_HALF := 9.0       ## demi-côté du dessin au sol (m) : l'onde y tient
const CIRCLE_UP := 0.07
const MOTES := 90
const RISE_SECONDS := 1.6      ## la colonne monte
const FADE_SECONDS := 0.8      ## rituel interrompu : tout s'éteint
const BURST_SECONDS := 1.4     ## l'éclat du retour…
const AFTER_SECONDS := 3.2     ## … puis la lumière s'éteint doucement sur le revenu
const FLASH := 0.6
const WAVE_REACH := 8.0
const DONE_LEFT := 0.6         ## rituel disparu si près de la fin : il a réussi
const SAME_PLACE := 1.0
const LIGHT := {"energy": 2.2, "range": 14.0, "up": 2.5, "flash": 5.0}
const FADE_AT_START := 0.12    ## force au début du rituel, 1 à la fin
const SHINE_SECONDS := 1.6     ## le revenu brille encore

const CIRCLE_ROUND := 2.45     ## rayon du cercle : là se mesure la pente du sol, qu'il suit (Footing.ground)
const CIRCLE_STEEP := 0.35     ## … au plus, en part de la distance ; un relief d'une autre hauteur que l'officiant ne compte pas

## Un lieu : {root, pos, left, age, over (secondes depuis la fin, -1 : en cours), done, mats, light, beams}.
var _rites: Array[Dictionary] = []
var _glows: Array[Dictionary] = [] ## revenus qui brillent : {body, material, left}


## rituals : {pos, left} (instantané du serveur).
func sync(rituals: Array) -> void:
	for rite in _rites:
		if rite.over < 0.0 and not rituals.any(func(r: Dictionary) -> bool: return _same(rite, r)):
			rite.over = 0.0
			rite.done = rite.left <= DONE_LEFT
	for r: Dictionary in rituals:
		var known := _rites.filter(func(rite: Dictionary) -> bool: return rite.over < 0.0 and _same(rite, r))
		if known.is_empty():
			known.append(_begin(r.pos))
		known[0].left = r.get("left", ReviveRules.SECONDS)


## Tout disparaît d'un coup (changement de plan).
func clear() -> void:
	for rite in _rites:
		rite.root.queue_free()
	_rites.clear()
	_glows.clear()


func _same(rite: Dictionary, r: Dictionary) -> bool:
	return (rite.pos as Vector3).distance_to(r.pos) < SAME_PLACE


func _process(delta: float) -> void:
	advance(delta)


func advance(delta: float) -> void:
	for glow: Dictionary in _glows.duplicate():
		glow.left -= delta
		var alive := is_instance_valid(glow.body)
		if alive and glow.left > 0.0:
			var k: float = glow.left / SHINE_SECONDS
			glow.material.albedo_color = Color(CORE, k * k)
			continue
		_glows.erase(glow)
		if alive:
			_overlay(glow.body, glow.material, null)
	for rite: Dictionary in _rites.duplicate():
		rite.age += delta
		if rite.over >= 0.0:
			rite.over += delta
			if rite.over >= (AFTER_SECONDS if rite.done else FADE_SECONDS):
				rite.root.queue_free()
				_rites.erase(rite)
				continue
		_paint(rite)


func _paint(rite: Dictionary) -> void:
	var done: float = 1.0 - clampf(rite.left / ReviveRules.SECONDS, 0.0, 1.0)
	var power := smoothstep(0.0, RISE_SECONDS, rite.age) * lerpf(FADE_AT_START, 1.0, done)
	var flash := 0.0
	var wave := -1.0
	var burst := -1.0
	if rite.over >= 0.0:
		var k: float = rite.over / (AFTER_SECONDS if rite.done else FADE_SECONDS)
		if rite.done:
			var early := clampf(1.0 - rite.over / BURST_SECONDS, 0.0, 1.0)
			flash = FLASH * pow(early, 3.0)
			wave = WAVE_REACH * (1.0 - early * early)
			burst = rite.over
		power *= 1.0 - smoothstep(0.0, 1.0, k)
	for part: Array in rite.mats:
		var material: ShaderMaterial = part[0]
		material.set_shader_parameter("clock", rite.age)
		material.set_shader_parameter("power", float(part[1]) * (power + flash))
	var circle: ShaderMaterial = rite.circle
	circle.set_shader_parameter("drawn", clampf(rite.age / RISE_SECONDS, 0.0, 1.0))
	circle.set_shader_parameter("wave", wave)
	rite.motes.set_shader_parameter("burst", burst)
	rite.light.light_energy = LIGHT.energy * power + LIGHT.flash * flash / FLASH
	var tall := lerpf(HEIGHT_AT_START, 1.0, done)
	for beam: Node3D in rite.beams: # la colonne monte dans le ciel
		beam.scale.y = tall
		beam.position.y = HEIGHT * 0.5 * tall


## Le repère du sol sous le cercle : d'aplomb s'il n'est pas connu.
static func _lean(pos: Vector3) -> Basis:
	if not Footing.ground.is_valid() or absf(Footing.ground.call(pos.x, pos.z) - pos.y) > CIRCLE_STEEP:
		return Basis.IDENTITY
	var height := func(x: float, z: float) -> float: return Footing.ground.call(pos.x + x * CIRCLE_ROUND, pos.z + z * CIRCLE_ROUND)
	var slope := Vector2(height.call(1.0, 0.0) - height.call(-1.0, 0.0), height.call(0.0, 1.0) - height.call(0.0, -1.0)) / (2.0 * CIRCLE_ROUND)
	slope = slope.limit_length(CIRCLE_STEEP)
	return Basis(Quaternion(Vector3.UP, Vector3(-slope.x, 1.0, -slope.y).normalized()))


func _begin(pos: Vector3) -> Dictionary:
	var root := Node3D.new()
	add_child(root)
	root.position = pos
	var mats := []
	var beams: Array[Node3D] = []
	for layer: Array in LAYERS:
		var mesh := CylinderMesh.new()
		mesh.top_radius = layer[0]
		mesh.bottom_radius = layer[0]
		mesh.height = HEIGHT
		mesh.radial_segments = 32
		mesh.rings = 0
		mesh.cap_top = false
		mesh.cap_bottom = false
		var material := _material(Beam, layer[1])
		material.set_shader_parameter("height", HEIGHT)
		material.set_shader_parameter("edge", layer[3])
		material.set_shader_parameter("streaks", layer[4])
		beams.append(_show(root, mesh, material))
		mats.append([material, layer[2]])
	var plane := PlaneMesh.new()
	plane.size = Vector2.ONE * CIRCLE_HALF * 2.0
	var circle := _material(Circle, TINT)
	circle.set_shader_parameter("half_size", CIRCLE_HALF)
	circle.set_shader_parameter("reach", WAVE_REACH)
	var lean := _lean(pos)
	_show(root, plane, circle).transform = Transform3D(lean, lean.y * CIRCLE_UP)
	mats.append([circle, 1.0])
	var motes := _material(Motes, TINT)
	motes.set_shader_parameter("burst_seconds", BURST_SECONDS)
	_add_motes(root, motes)
	mats.append([motes, 1.0])
	var light := OmniLight3D.new()
	light.light_color = TINT
	light.omni_range = LIGHT.range
	light.position.y = LIGHT.up
	root.add_child(light)
	var rite := {"root": root, "pos": pos, "left": ReviveRules.SECONDS, "age": 0.0, "over": -1.0,
			"done": false, "mats": mats, "circle": circle, "motes": motes, "light": light, "beams": beams}
	_rites.append(rite)
	_paint(rite)
	return rite


func _material(shader: Shader, tint: Color) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = shader
	material.set_shader_parameter("tint", tint)
	return material


func _show(root: Node3D, mesh: Mesh, material: Material) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(node)
	return node


func _add_motes(root: Node3D, material: ShaderMaterial) -> void:
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_custom_data = true
	many.mesh = quad
	many.instance_count = MOTES
	for k in MOTES: # suite régulière, bien mêlée : pas de hasard
		many.set_instance_transform(k, Transform3D())
		many.set_instance_custom_data(k, Color(fposmod(k * 0.618, 1.0), fposmod(k * 0.755, 1.0),
				fposmod(k * 0.57, 1.0), fposmod(k * 0.83, 1.0)))
	var node := MultiMeshInstance3D.new()
	node.multimesh = many
	node.material_override = material
	node.custom_aabb = AABB(Vector3(-7, -1, -7), Vector3(14, 12, 14))
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(node)


## Le revenu sort de la lumière : son corps, d'abord blanc, reprend ses couleurs.
func shine(body: Node3D) -> void:
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	material.albedo_color = CORE
	_overlay(body, null, material)
	_glows.append({"body": body, "material": material, "left": SHINE_SECONDS})


## Remplace un voile par un autre sur tout le corps, sans toucher à ceux des autres.
static func _overlay(body: Node3D, old: Material, new: Material) -> void:
	for part: GeometryInstance3D in body.find_children("*", "GeometryInstance3D", true, false):
		if part.material_overlay == old:
			part.material_overlay = new
