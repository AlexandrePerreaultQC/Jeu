extends Node3D
## Ce qu'on voit des pouvoirs : les autels et leur lueur, l'aura de qui porte un pouvoir,
## la traînée du Dash et du Sprint, la boule de feu et son explosion.

const IslandData := preload("res://src/world/island_data.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const AltarPlan := preload("res://src/world/altar_plan.gd")
const PowerRules := preload("res://src/powers/power_rules.gd")
const MatchClient := preload("res://src/net/match_client.gd")

const NEAR := 260.0        ## au-delà, un autel n'est plus dessiné que par sa colonne de lueur
const BEAM_HEIGHT := 14.0
const TRAIL_EVERY := 0.05  ## secondes entre deux images rémanentes
const TRAIL_LIFE := 0.28
const BLAST_LIFE := 0.45

var _client: MatchClient
var _player: Node3D
var _altars: Array[Dictionary] = []  ## {node, orb, light, beam, pos}
var _auras := {}    ## id -> {node, orb, cast, key}
var _balls := {}    ## numéro -> {node, dir}
var _fades: Array[Dictionary] = [] ## {node, left, life, grow}
var _dashing := {}  ## id -> secondes restantes
var _trail_wait := {}
var _clock := 0.0
var _materials := {}


func setup(data: IslandData, client: MatchClient, player: Node3D) -> void:
	_client = client
	_player = player
	if MatchSettings.value(data.settings, "powers") != 0:
		for altar in AltarPlan.make(data):
			_altars.append(_build_altar(altar))
	client.fighter_dashed.connect(_on_dashed)
	client.fireball_fired.connect(_on_fireball)
	client.fireball_ended.connect(_on_blast)
	player.action_requested.connect(_on_action)


## Mon Dash part sans attendre le serveur : sa traînée aussi.
func _on_action(action: String, _value: int) -> void:
	if action == "roll" and _client.me.get("power", "") == "dash" \
			and _client.me.get("stamina", 0.0) >= PowerRules.POWERS.dash.cost:
		_dashing[_client.my_id] = PowerRules.POWERS.dash.seconds


func _on_dashed(id: int) -> void:
	if id != _client.my_id:
		_dashing[id] = PowerRules.POWERS.dash.seconds


func _on_fireball(shot: int, from: Vector3, dir: Vector3) -> void:
	var node := _ball(0.45, PowerRules.POWERS.fire.color, 3.0)
	var light := OmniLight3D.new()
	light.light_color = PowerRules.POWERS.fire.color
	light.omni_range = 9.0
	light.light_energy = 2.5
	node.add_child(light)
	node.position = from
	add_child(node)
	_balls[shot] = {"node": node, "dir": dir, "left": PowerRules.POWERS.fire.range / PowerRules.POWERS.fire.speed + 0.5}


func _on_blast(shot: int, pos: Vector3) -> void:
	if _balls.has(shot):
		_balls[shot].node.queue_free()
		_balls.erase(shot)
	var node := _ball(1.0, Color(1.0, 0.55, 0.15, 0.7), 2.0)
	node.position = pos
	node.scale = Vector3.ONE * 0.4
	add_child(node)
	_fades.append({"node": node, "left": BLAST_LIFE, "life": BLAST_LIFE,
			"grow": float(PowerRules.POWERS.fire.radius)})


func _process(delta: float) -> void:
	if _client == null or not is_instance_valid(_player) or not _player.is_inside_tree():
		return
	_clock += delta
	_show_altars()
	var seen := {}
	if _client.me.get("alive", false):
		seen[_client.my_id] = true
		_show_fighter(_client.my_id, _player.global_position, _client.me.get("power", ""),
				_client.me.get("sprint_left", 0.0) > 0.0, _client.me.get("cast_left", 0.0) > 0.0,
				_client.me.get("channel", -1.0) >= 0.0, delta)
	for id: int in _client.fighters:
		if id == _client.my_id:
			continue
		var info: Dictionary = _client.fighters[id]
		seen[id] = true
		_show_fighter(id, info.pos, info.get("power", ""), info.get("sprint", false),
				info.get("cast", false), info.get("channel", false), delta)
	for id: int in _auras.keys():
		if not seen.has(id):
			_auras[id].node.queue_free()
			_auras.erase(id)
	for shot: int in _balls.keys():
		var ball: Dictionary = _balls[shot]
		ball.node.position += ball.dir * float(PowerRules.POWERS.fire.speed) * delta
		ball.left -= delta
		if ball.left <= 0.0: # la fin ne nous a pas été dite
			ball.node.queue_free()
			_balls.erase(shot)
	var kept: Array[Dictionary] = []
	for fade in _fades:
		fade.left -= delta
		if fade.left <= 0.0:
			fade.node.queue_free()
			continue
		var share: float = fade.left / fade.life
		fade.node.transparency = 1.0 - share
		if fade.grow > 0.0:
			fade.node.scale = Vector3.ONE * lerpf(fade.grow, 0.4, share)
		kept.append(fade)
	_fades = kept


func _show_altars() -> void:
	var mask: int = _client.me.get("altars", 0)
	var from := _player.global_position
	for k in _altars.size():
		var altar: Dictionary = _altars[k]
		var awake := mask & (1 << k) == 0
		var near: bool = from.distance_to(altar.pos) < NEAR
		altar.node.visible = near
		altar.beam.visible = awake
		altar.orb.visible = awake
		altar.light.visible = awake and near
		altar.orb.position.y = 2.1 + sin(_clock * 2.0 + k) * 0.18
		altar.orb.rotate_y(0.02)


func _show_fighter(id: int, pos: Vector3, key: String, sprint: bool, cast: bool, channel: bool,
		delta: float) -> void:
	var dash: float = _dashing.get(id, 0.0)
	if dash > 0.0:
		_dashing[id] = dash - delta
	if dash > 0.0 or sprint:
		_trail_wait[id] = float(_trail_wait.get(id, 0.0)) - delta
		if _trail_wait[id] <= 0.0:
			_trail_wait[id] = TRAIL_EVERY
			_ghost(pos, PowerRules.POWERS["dash" if dash > 0.0 else "sprint"].color)
	if key == "" and not channel:
		if _auras.has(id):
			_auras[id].node.queue_free()
			_auras.erase(id)
		return
	if not _auras.has(id):
		var root := Node3D.new()
		var orb := _ball(0.09, Color.WHITE, 2.5)
		var charge := _ball(0.22, PowerRules.POWERS.fire.color, 3.0)
		var ring := MeshInstance3D.new()
		var torus := TorusMesh.new()
		torus.inner_radius = 0.6
		torus.outer_radius = 0.68
		ring.mesh = torus
		ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(orb)
		root.add_child(charge)
		root.add_child(ring)
		add_child(root)
		_auras[id] = {"node": root, "orb": orb, "cast": charge, "ring": ring, "key": "?"}
	var aura: Dictionary = _auras[id]
	aura.node.position = pos
	if aura.key != key:
		aura.key = key
		var color: Color = PowerRules.POWERS[key].color if key != "" else Color(0.85, 0.95, 1.0)
		aura.orb.material_override = _material(color, 2.5)
		aura.ring.material_override = _material(color, 1.5)
	var a := _clock * 3.0 + id
	aura.orb.visible = key != ""
	aura.orb.position = Vector3(cos(a) * 0.55, 1.35 + sin(a * 1.7) * 0.12, sin(a) * 0.55)
	aura.cast.visible = cast
	aura.cast.position = Vector3(0, 2.15, 0)
	aura.cast.scale = Vector3.ONE * (1.0 + sin(_clock * 22.0) * 0.18)
	aura.ring.visible = channel
	aura.ring.position.y = 0.2 + fmod(_clock * 1.2, 1.6)


func _ghost(pos: Vector3, color: Color) -> void:
	var node := MeshInstance3D.new()
	var mesh := CapsuleMesh.new()
	mesh.radius = 0.26
	mesh.height = 1.5
	node.mesh = mesh
	node.material_override = _material(Color(color, 0.35), 1.0)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.position = pos + Vector3.UP * 0.85
	add_child(node)
	_fades.append({"node": node, "left": TRAIL_LIFE, "life": TRAIL_LIFE, "grow": 0.0})


## Cercle de pierres levées, dalle gravée, orbe et colonne de lueur à la couleur du pouvoir.
func _build_altar(altar: Dictionary) -> Dictionary:
	var color: Color = PowerRules.POWERS[altar.power].color
	var root := Node3D.new()
	root.position = altar.pos
	var stone := StandardMaterial3D.new()
	stone.albedo_color = Color(0.36, 0.38, 0.42)
	stone.roughness = 1.0
	var slab := CylinderMesh.new()
	slab.top_radius = 1.5
	slab.bottom_radius = 1.8
	slab.height = 0.5
	slab.radial_segments = 8
	_piece(root, slab, stone, Vector3(0, 0.02, 0))
	for k in 5:
		var menhir := CylinderMesh.new()
		menhir.top_radius = 0.14
		menhir.bottom_radius = 0.32
		menhir.height = 1.5 + 0.35 * (k % 3)
		menhir.radial_segments = 5
		var a := k * TAU / 5.0
		var node := _piece(root, menhir, stone, Vector3(cos(a) * 2.2, menhir.height * 0.5 - 0.15, sin(a) * 2.2))
		node.rotation = Vector3(sin(a) * 0.08, a, -cos(a) * 0.08)
		var rune := BoxMesh.new()
		rune.size = Vector3(0.1, 0.45, 0.1)
		_piece(root, rune, _material(color, 1.6), Vector3(cos(a) * 1.92, 0.85, sin(a) * 1.92))
	var orb := _ball(0.38, color, 2.6)
	orb.position.y = 2.1
	root.add_child(orb)
	var light := OmniLight3D.new()
	light.light_color = color
	light.omni_range = 10.0
	light.light_energy = 1.6
	light.position.y = 2.1
	light.distance_fade_enabled = true
	light.distance_fade_begin = 70.0
	root.add_child(light)
	add_child(root)
	var shaft := CylinderMesh.new()
	shaft.top_radius = 0.05
	shaft.bottom_radius = 0.35
	shaft.height = BEAM_HEIGHT
	shaft.radial_segments = 8
	shaft.cap_top = false
	shaft.cap_bottom = false
	var beam := _piece(self, shaft, _material(Color(color, 0.22), 1.2),
			altar.pos + Vector3.UP * BEAM_HEIGHT * 0.5)
	return {"node": root, "orb": orb, "light": light, "beam": beam, "pos": altar.pos}


func _piece(parent: Node3D, mesh: Mesh, material: Material, at: Vector3) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	node.position = at
	parent.add_child(node)
	return node


func _ball(radius: float, color: Color, energy: float) -> MeshInstance3D:
	var mesh := SphereMesh.new()
	mesh.radius = radius
	mesh.height = radius * 2.0
	mesh.radial_segments = 12
	mesh.rings = 6
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = _material(color, energy)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node


func _material(color: Color, energy: float) -> StandardMaterial3D:
	var key := "%s %.1f" % [color.to_html(), energy]
	if not _materials.has(key):
		var material := StandardMaterial3D.new()
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.albedo_color = Color(color.r * minf(energy, 1.4), color.g * minf(energy, 1.4),
				color.b * minf(energy, 1.4), color.a)
		if color.a < 1.0:
			material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			material.cull_mode = BaseMaterial3D.CULL_DISABLED
		_materials[key] = material
	return _materials[key]
