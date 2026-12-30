extends Node3D
## La résurrection à l'église (139.1, « les veilleurs de fer ») : un cercle de fer et trois anneaux portés l'un par l'autre
## sortent de terre autour de l'officiant, douze flammes s'allument une à une selon l'avancement, des étincelles montent en
## spirale vers une colonne de lumière, et l'allié revient dans un éclat. Partie et vidéo d'intro.
## Modèles : assets/decor/objets/rituel_….res (tools/concepts/ia/divers/divers_du_jeu.py).

const ReviveRules := preload("res://src/game/revive_rules.gd")
const Footing := preload("res://src/view/footing.gd")
const PropModel := preload("res://src/view/prop_model.gd")
const SiteGlows := preload("res://src/view/site_glows.gd")
const Beam := preload("res://shaders/ritual_beam.gdshader")
const Circle := preload("res://shaders/ritual_circle.gdshader")
const Motes := preload("res://shaders/ritual_motes.gdshader")

const HEIGHT := 160.0
const TINT := Color(0.66, 0.82, 1.0)       ## la lumière des âmes
const CORE := Color(0.95, 0.98, 1.0)
## Couches de la colonne : rayon (m), couleur, force, finesse du cœur, part des filets.
const LAYERS := [
	[0.42, CORE, 0.50, 1.6, 0.25],
	[1.15, TINT, 0.26, 2.2, 0.8],
	[2.45, TINT, 0.10, 2.6, 0.6],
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
const FADE_AT_START := 0.45    ## force au début du rituel, 1 à la fin
const SHINE_SECONDS := 1.6     ## le revenu brille encore

const CIRCLE_MODEL := "rituel_cercle"
const CIRCLE_ROUND := 2.45     ## son rayon : là se mesure la pente du sol, qu'il suit (Footing.ground)
const CIRCLE_STEEP := 0.35     ## … au plus, en part de la distance ; un relief d'une autre hauteur que l'officiant ne compte pas
const CIRCLE_DEEP := 0.4       ## sous terre avant de sortir (m)
const RINGS_UP := 1.80         ## le milieu des anneaux : le bas du plus grand reste sous terre, il ne traverse pas l'officiant
const RINGS_DEEP := 4.4
const SINK_FROM := 1.1         ## rituel réussi : secondes avant que tout rentre sous terre
## Les anneaux, chacun porté par le précédent : son axe, son cap (degrés), ce qu'il tourne (degrés par seconde) ou de combien il
## se balance (degrés, secondes). Les deux derniers se balancent seulement : un tour entier les ferait passer dans l'officiant.
const RINGS: Array[Dictionary] = [
	{"model": "rituel_anneau_1", "axis": Vector3.UP, "at": 24.0, "turn": 13.0, "sway": 0.0, "period": 1.0},
	{"model": "rituel_anneau_2", "axis": Vector3.RIGHT, "at": 55.0, "turn": 0.0, "sway": 20.0, "period": 11.0},
	{"model": "rituel_anneau_3", "axis": Vector3.UP, "at": 180.0, "turn": 0.0, "sway": 50.0, "period": 15.0}]
## Les flammes, à leur place dans le cercle : chacune s'allume quand sa part du rituel est faite.
const FLAMES := {"model": "rituel_flamme", "count": 12, "radius": 2.30, "up": 0.152, "seconds": 0.7, "sizes": [1.0, 0.90, 1.08, 0.95],
		"halo": [0.27, "8fc4ff", 0.62], "waver": 0.10}
## Les trois âmes dépensées, qui tournent autour de l'officiant (hauteurs en mètres, tour en degrés par seconde).
const SOULS := {"model": "rituel_ame", "radius": 0.92, "up": [1.50, 1.72, 1.36], "turn": 24.0, "bob": 0.05, "gone": 0.7, "halo": [0.0, "9fd0ff", 0.50]}

## Un lieu : {root, pos, left, age, over (secondes depuis la fin, -1 : en cours), done, mats, light, iron (_forge)}.
var _rites: Array[Dictionary] = []
var _glows: Array[Dictionary] = [] ## revenus qui brillent : {body, material, left}


## Déplie d'avance les modèles (warmup.gd).
static func prepare() -> void:
	var names: Array[String] = [CIRCLE_MODEL, FLAMES.model, SOULS.model]
	for ring in RINGS:
		names.append(ring.model)
	PropModel.prepare(names)


## Combien de flammes brûlent quand cette part du rituel est faite (0 à 1).
static func lit(done: float) -> int:
	return clampi(ceili(done * int(FLAMES.count)), 0, FLAMES.count)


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
	_move(rite, done)


## Le fer sort de terre, tourne, et y retourne ; les flammes et les âmes suivent.
func _move(rite: Dictionary, done: float) -> void:
	var iron: Dictionary = rite.iron
	var delta: float = rite.age - iron.age
	iron.age = rite.age
	var risen := smoothstep(0.0, RISE_SECONDS, rite.age)
	if rite.over >= 0.0:
		risen *= 1.0 - (smoothstep(SINK_FROM, AFTER_SECONDS, rite.over) if rite.done else smoothstep(0.0, FADE_SECONDS, rite.over))
	iron.circle.position = iron.lean.y * (risen - 1.0) * CIRCLE_DEEP
	iron.sphere.position.y = RINGS_UP + (risen - 1.0) * RINGS_DEEP
	for k in RINGS.size():
		var ring := RINGS[k]
		var degrees: float = ring.at + ring.turn * rite.age + ring.sway * sin(rite.age * TAU / ring.period)
		iron.rings[k].basis = Basis(ring.axis, deg_to_rad(degrees))
	var burning: int = FLAMES.count if rite.over >= 0.0 and rite.done else lit(done)
	for k: int in FLAMES.count:
		iron.fires[k] = move_toward(iron.fires[k], 1.0 if k < burning else 0.0, maxf(delta, 0.0) / FLAMES.seconds)
		var tall: float = 1.0 + FLAMES.waver * sin(rite.age * 9.0 + k * 1.9) * sin(rite.age * 3.7 + k)
		var size: float = smoothstep(0.0, 1.0, iron.fires[k]) * FLAMES.sizes[k % FLAMES.sizes.size()] * risen
		var turn := -TAU * k / float(FLAMES.count) # dans le sens des aiguilles d'une montre, vu du ciel
		var at: Vector3 = iron.circle.transform * (Vector3(sin(turn), 0.0, cos(turn)) * float(FLAMES.radius) + Vector3.UP * float(FLAMES.up))
		_put(iron.flames, k, at, turn * 5.0, Vector3(1.0, tall, 1.0) * size)
		_put(iron.flame_halos, k, at + Vector3.UP * float(FLAMES.halo[0]), 0.0, Vector3.ONE * float(FLAMES.halo[2]) * size)
	var there := risen
	if rite.over >= 0.0:
		there *= 1.0 - smoothstep(0.0, SOULS.gone, rite.over)
	for k: int in SOULS.up.size():
		var turn: float = TAU * k / SOULS.up.size() + 0.62 + deg_to_rad(SOULS.turn) * rite.age
		var at: Vector3 = Vector3(sin(turn) * SOULS.radius, SOULS.up[k] + SOULS.bob * sin(rite.age * 1.7 + k * 2.1), cos(turn) * SOULS.radius)
		_put(iron.souls, k, at, turn, Vector3.ONE * there)
		_put(iron.soul_halos, k, at, 0.0, Vector3.ONE * float(SOULS.halo[2]) * there)


## Le repère du sol sous le cercle : d'aplomb s'il n'est pas connu.
static func _lean(pos: Vector3) -> Basis:
	if not Footing.ground.is_valid() or absf(Footing.ground.call(pos.x, pos.z) - pos.y) > CIRCLE_STEEP:
		return Basis.IDENTITY
	var height := func(x: float, z: float) -> float: return Footing.ground.call(pos.x + x * CIRCLE_ROUND, pos.z + z * CIRCLE_ROUND)
	var slope := Vector2(height.call(1.0, 0.0) - height.call(-1.0, 0.0), height.call(0.0, 1.0) - height.call(0.0, -1.0)) / (2.0 * CIRCLE_ROUND)
	slope = slope.limit_length(CIRCLE_STEEP)
	return Basis(Quaternion(Vector3.UP, Vector3(-slope.x, 1.0, -slope.y).normalized()))


static func _put(rows: Array[MultiMeshInstance3D], k: int, at: Vector3, turn: float, size: Vector3) -> void:
	for row in rows:
		row.multimesh.set_instance_transform(k, Transform3D(Basis(Vector3.UP, turn).scaled_local(size.max(Vector3.ONE * 0.001)), at))


## Le cercle, les anneaux, les flammes et les âmes : {age, circle, sphere, rings, fires (de 0 à 1), lean, flames, flame_halos, souls, soul_halos}.
static func _forge(root: Node3D, lean: Basis) -> Dictionary:
	prepare()
	var circle := Node3D.new()
	circle.basis = lean
	root.add_child(circle)
	PropModel.build(circle, CIRCLE_MODEL)
	var sphere := Node3D.new()
	root.add_child(sphere)
	var rings: Array[Node3D] = []
	for ring in RINGS:
		var node := Node3D.new()
		(rings[-1] if not rings.is_empty() else sphere).add_child(node)
		PropModel.build(node, ring.model)
		rings.append(node)
	var fires := PackedFloat32Array()
	fires.resize(FLAMES.count)
	var out := {"age": 0.0, "circle": circle, "sphere": sphere, "rings": rings, "fires": fires, "lean": lean}
	for set_up: Array in [["flames", FLAMES, FLAMES.count], ["souls", SOULS, SOULS.up.size()]]:
		var places: Array[Transform3D] = []
		var halos := []
		for k: int in set_up[2]:
			places.append(Transform3D())
			halos.append([0.0, 0.0, 0.0, set_up[1].halo[1], set_up[1].halo[2]])
		out[set_up[0]] = PropModel.build_row(root, set_up[1].model, places)
		out[String(set_up[0]).trim_suffix("s") + "_halos"] = SiteGlows.halos(root, halos)
		for row: MultiMeshInstance3D in out[set_up[0]] + out[String(set_up[0]).trim_suffix("s") + "_halos"]:
			row.custom_aabb = AABB(Vector3(-3, -1, -3), Vector3(6, 4, 6))
			row.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return out


func _begin(pos: Vector3) -> Dictionary:
	var root := Node3D.new()
	add_child(root)
	root.position = pos
	var mats := []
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
		_show(root, mesh, material).position.y = HEIGHT * 0.5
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
			"done": false, "mats": mats, "circle": circle, "motes": motes, "light": light, "iron": _forge(root, lean)}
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
