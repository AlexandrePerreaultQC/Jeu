extends Node3D
## Le lieu du Dragon de brume : les trois statues, la stèle et son ordre, la porte de glace, le
## verglas du sentier, le nid et l'œuf. Pièces : tools/blender/sommet.py. Ne lit que
## IslandData.dragon et MatchClient (dragon, dragon_news) ; la porte barre aussi le passage du
## joueur tant qu'elle est close.
##
## Interface : setup(data, client).

const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Catalog := preload("res://src/world/dragon_catalog.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const DragonQuest := preload("res://src/game/dragon_quest.gd")
const Body := preload("res://src/view/body_parts.gd")
const MistPuffs := preload("res://src/view/mist_puffs.gd")

const PICTURE := "sommet"
const STATUE_SIZE := 1.6
## Tablettes de la stèle (sommet.py), de gauche à droite pour qui la lit.
const SHELVES := [Vector3(1.02, 0.97, -0.34), Vector3(0, 0.97, -0.34), Vector3(-1.02, 0.97, -0.34)]
const FIGURE_SIZE := 0.2          ## les bêtes posées sur la stèle
const CRYSTAL_HEIGHT := 3.4       ## le cristal d'un écho juste, au-dessus de sa statue
const CRYSTAL_SPIN := 1.6
const SHAKE_SECONDS := 0.5        ## une statue ou l'œuf frappé tremble
## Assise : un objet large se pose au plus bas du sol sous lui (rayon « reach » de chaque
## sorte, en mètres pour une taille de 1), un peu enfoncé, pour que rien ne flotte en pente.
const SEAT := {"statue": 0.95, "stele": 1.9, "gate": 2.3, "sink": 0.12, "sink_max": 1.2, "samples": 10}
const GATE_INSET := 0.72          ## elles restent en deçà du bord du sentier (part de sa largeur)
const GATE_SHARDS := 4            ## buissons de glace en travers du sentier
const GATE_HEIGHT := 8.0          ## hauteur de ce qui barre le passage
const GATE_SINK := 9.0            ## la porte s'enfonce d'autant en s'ouvrant
const GATE_SECONDS := 2.8
const ICE := Color(0.42, 0.72, 0.92, 0.9)
const ICE_LIFT := 0.16            ## le verglas, juste au-dessus du sol
const ICE_RINGS := 6
const ICE_SIDES := 18
## La tourmente qui couronne le sommet pendant le combat : on la voit de toute l'île.
const STORM := {"ring": {"radius": 34.0, "inner": 16.0, "height": 22.0}, "lift": 14.0, "amount": 80, "size": 20.0,
		"seconds": 7.0, "speed": [1.0, 3.5], "spread": 0.4, "spin": 0.3, "color": Color(0.42, 0.50, 0.66, 0.5)}

var _data: IslandData
var _client: MatchClient
var _site := {}
var _statues: Array[MeshInstance3D] = []
var _crystals: Array[MeshInstance3D] = []
var _figures: Array[MeshInstance3D] = []
var _gate: Node3D
var _wall: StaticBody3D
var _egg: MeshInstance3D
var _shell: MeshInstance3D
var _storm: MistPuffs
var _lit: Array[int] = []         ## statues dont l'écho a répondu juste, dans l'ordre
var _shake := {}                  ## nœud -> secondes de tremblement restantes
var _open := false
var _time := 0.0


func setup(data: IslandData, client: MatchClient) -> void:
	_data = data
	_client = client
	_site = data.dragon
	if _site.is_empty():
		set_process(false)
		return
	_build_court()
	_build_gate()
	_build_ice()
	_build_nest()
	client.dragon_news.connect(_on_news)


func _piece(name: String, at: Vector3, turn := 0.0, size := 1.0, parent: Node3D = self) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = Body.piece(name)
	node.material_override = Body.own_paint({}, PICTURE)
	node.position = at
	node.rotation.y = turn
	node.scale = Vector3.ONE * size
	parent.add_child(node)
	return node


func _on_ground(p: Vector2) -> Vector3:
	return Vector3(p.x, _data.height_at(p.x, p.y), p.y)


## Comme _on_ground, mais assis au plus bas du sol dans ce rayon (voir SEAT).
func _seated(p: Vector2, reach: float) -> Vector3:
	var at := _on_ground(p)
	var low := at.y
	for k: int in SEAT.samples:
		for part: float in [0.5, 1.0]:
			var q := p + Vector2.from_angle(TAU * k / SEAT.samples) * reach * part
			low = minf(low, _data.height_at(q.x, q.y))
	at.y = maxf(low, at.y - float(SEAT.sink_max)) - float(SEAT.sink)
	return at


## Cap d'un objet dont l'avant (-z) regarde de « from » vers « to ».
static func _facing(from: Vector2, to: Vector2) -> float:
	var d := to - from
	return atan2(-d.x, -d.y)


func _build_court() -> void:
	var gate: Vector2 = _site.gate
	for k in Catalog.ECHOES.size():
		var at: Vector2 = _site.statues[k]
		var statue := _piece("statue_" + Catalog.ECHOES[k], _seated(at, SEAT.statue * STATUE_SIZE), _facing(at, gate), STATUE_SIZE)
		_statues.append(statue)
		var crystal := _piece("cristal_echo", Vector3(0, CRYSTAL_HEIGHT / STATUE_SIZE, 0), 0.0, 1.6, statue)
		crystal.visible = false
		_crystals.append(crystal)
	var stele := _piece("stele", _seated(_site.stele, SEAT.stele), _facing(_site.stele, _site.court))
	for shelf: Vector3 in SHELVES:
		var figure := _piece("statue_" + Catalog.ECHOES[0], shelf, 0.0, FIGURE_SIZE, stele)
		figure.visible = false
		_figures.append(figure)


func _build_gate() -> void:
	_gate = Node3D.new()
	add_child(_gate)
	var s: float = float(_site.foot) - DragonPlan.GATE_BACK - DragonPlan.GATE_DEPTH * 0.5
	var dir := DragonPlan.downhill(_site, s)
	var turn := atan2(-dir.x, -dir.y)
	var width := Catalog.RAMP_HALF * 2.0
	for k in GATE_SHARDS:
		var across := ((k + 0.5) / GATE_SHARDS - 0.5) * width * GATE_INSET
		var size := 1.0 + 0.12 * (k % 2)
		_piece("porte_givre", _seated(DragonPlan.point(_site, s, across), SEAT.gate * size), turn + k * 2.1, size, _gate)
	_wall = StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(width + 8.0, GATE_HEIGHT * 2.0, DragonPlan.GATE_DEPTH * 0.5)
	shape.shape = box
	_wall.add_child(shape)
	_wall.position = _on_ground(_site.gate)
	_wall.rotation.y = turn
	add_child(_wall)


## Une plaque de verglas : un disque luisant qui épouse le sol.
func _build_ice() -> void:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = ICE
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.roughness = 0.08
	mat.metallic = 0.35
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_material(mat)
	for patch: Dictionary in _site.ice:
		var centre: Vector2 = patch.pos
		var ring := func(i: int, j: int) -> Vector3:
			# Bord irrégulier : la glace a coulé.
			var a := TAU * j / ICE_SIDES
			var r: float = float(patch.radius) * i / ICE_RINGS * (1.0 + (0.08 * sin(a * 5.0 + centre.x) if i == ICE_RINGS else 0.0))
			return _on_ground(centre + Vector2.from_angle(a) * r) + Vector3.UP * ICE_LIFT
		for i in ICE_RINGS:
			for j in ICE_SIDES:
				for corner: Array in [[i, j], [i + 1, j + 1], [i + 1, j], [i, j], [i, j + 1], [i + 1, j + 1]]:
					st.set_normal(Vector3.UP)
					st.add_vertex(ring.call(corner[0], corner[1]))
	var node := MeshInstance3D.new()
	node.mesh = st.commit()
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)


func _build_nest() -> void:
	var at: Vector3 = _site.egg
	_piece("nid", at)
	_egg = _piece("oeuf", at)
	_shell = _piece("oeuf_brise", at)
	_shell.visible = false
	var crown := Node3D.new()
	crown.position = at + Vector3.UP * float(STORM.lift)
	add_child(crown)
	_storm = MistPuffs.new()
	crown.add_child(_storm)
	_storm.setup(STORM)


func _on_news(what: String, info: Dictionary) -> void:
	match what:
		"echo":
			_shake[_statues[info.k]] = SHAKE_SECONDS
			if info.ok:
				if not info.k in _lit:
					_lit.append(info.k)
			else:
				_lit.clear()
		"egg":
			_shake[_egg] = SHAKE_SECONDS


func _process(delta: float) -> void:
	_time += delta
	var mark: Dictionary = _client.dragon
	# {} : trop loin pour rien percevoir de l'énigme ; une porte vue ouverte le reste.
	var state: int = mark.get("s", DragonQuest.SEALED)
	# Qui lit la stèle connaît l'ordre : les échos déjà donnés s'en déduisent, même pour qui arrive.
	var order: Array = mark.get("order", [])
	if state >= DragonQuest.OPEN or _open:
		_lit.assign(range(_statues.size()))
	elif int(mark.get("lit", 0)) == 0:
		_lit.clear()
	elif not order.is_empty():
		_lit.assign(order.slice(0, int(mark.lit)))
	for k in _statues.size():
		_crystals[k].visible = k in _lit
		_crystals[k].rotation.y = _time * CRYSTAL_SPIN
		_crystals[k].position.y = (CRYSTAL_HEIGHT + 0.12 * sin(_time * 2.0 + k)) / STATUE_SIZE
	for i in _figures.size():
		_figures[i].visible = not order.is_empty()
		if not order.is_empty():
			_figures[i].mesh = _statues[order[i]].mesh
	if state >= DragonQuest.OPEN and not _open:
		_open_gate()
	_storm.emitting = state == DragonQuest.AWAKE
	_egg.visible = state < DragonQuest.AWAKE
	_shell.visible = not _egg.visible
	for node: MeshInstance3D in _shake.keys():
		_shake[node] -= delta
		var left: float = _shake[node]
		node.rotation.z = sin(left * 50.0) * 0.06 * maxf(left, 0.0) / SHAKE_SECONDS
		if left <= 0.0:
			_shake.erase(node)


## La glace se fend et s'enfonce ; plus rien ne barre le sentier.
func _open_gate() -> void:
	_open = true
	_wall.queue_free()
	var sink := create_tween()
	sink.tween_property(_gate, "position:y", -GATE_SINK, GATE_SECONDS).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	sink.tween_callback(_gate.queue_free)
