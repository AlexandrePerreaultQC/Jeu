extends Node3D
## Quand on se bat tout près, les volets des maisons de village se rabattent à demi. Affichage
## seul. Les battants ne font qu'avancer un peu sur la fenêtre : ni les flèches ni la vue des
## bots ne les connaissent, ils ne doivent donc cacher personne.

const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const FacadeMesh := preload("res://src/world/facade_mesh.gd")
const LootView := preload("res://src/view/loot_view.gd")

const NEAR := 30.0        ## un combat à cette distance ferme les volets (m)
const HOLD := 25.0        ## secondes sans coups avant de rouvrir
const LEAF := 0.12        ## part de la fenêtre que couvre chaque battant
const SEEN := 110.0
const WOOD := Color(0.36, 0.23, 0.12)

var shut := {}            ## numéro de maison -> secondes restantes

var _data: IslandData
var _client: MatchClient
var _player: Node3D
var _nodes := {}          ## numéro de maison -> MeshInstance3D
var _houses := {}         ## case -> numéros de maisons de village


func setup(data: IslandData, client: MatchClient, player: Node3D) -> void:
	_data = data
	_client = client
	_player = player
	for k in data.buildings.size():
		var b: Dictionary = data.buildings[k]
		if b.has("village") and BuildingPlan.enterable(b.kind):
			_houses.get_or_add(_key(b.pos.x, b.pos.z), []).append(k)
	client.fighter_attacked.connect(func(id: int, _weapon: String) -> void: _on_fighter(id))
	client.fighter_hurt.connect(func(id: int, _by: int, _amount: float) -> void: _on_fighter(id))
	client.arrow_fired.connect(func(_arrow: int, _by: int, from: Vector3, _dir: Vector3,
			_speed: float, _weapon: String) -> void: fight_at(from))
	client.bell_rung.connect(fight_at)


static func _key(x: float, z: float) -> Vector2i:
	return Vector2i(floori(x / NEAR), floori(z / NEAR))


func _on_fighter(id: int) -> void:
	if id == _client.my_id:
		if is_instance_valid(_player) and _player.is_inside_tree():
			fight_at(_player.global_position)
	elif _client.fighters.has(id):
		fight_at(_client.fighters[id].pos)


## Des coups ici : les maisons proches se barricadent un moment.
func fight_at(pos: Vector3) -> void:
	var key := _key(pos.x, pos.z)
	for dx in range(-1, 2):
		for dz in range(-1, 2):
			for k: int in _houses.get(key + Vector2i(dx, dz), []):
				var at: Vector3 = _data.buildings[k].pos
				if Vector2(at.x - pos.x, at.z - pos.z).length() > NEAR:
					continue
				shut[k] = HOLD
				if not _nodes.has(k):
					_nodes[k] = _build(_data.buildings[k])
				_nodes[k].visible = true


func _build(b: Dictionary) -> MeshInstance3D:
	var mb := MeshBuilder.new()
	var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
	var plan := BuildingPlan.make(b)
	for face: Dictionary in plan.faces:
		var f := FacadeMesh.frame(xf, face)
		var turn: float = FacadeMesh.TURN[face.side]
		var mid: float = (face.from + face.to) * 0.5
		for w: Dictionary in face.windows:
			var x: float = (w.at - mid) * turn
			var r: float = w.w * 0.5
			var leaf: float = w.w * LEAF
			for s: float in [-1.0, 1.0]:
				var a := x + s * r
				var z := x + s * (r - leaf)
				mb.box(f, Vector3(minf(a, z), w.lo, 0.08), Vector3(maxf(a, z), w.hi, 0.12), WOOD)
				for y: float in [w.lo + 0.15, w.hi - 0.15]:
					mb.box(f, Vector3(minf(a, z), y - 0.04, 0.12), Vector3(maxf(a, z), y + 0.04, 0.14),
							WOOD.darkened(0.35))
	var node := MeshInstance3D.new()
	if not mb.verts.is_empty():
		node.mesh = mb.mesh(LootView.material())
	node.visibility_range_end = SEEN
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
	return node


func _process(delta: float) -> void:
	for k: int in shut.keys():
		shut[k] -= delta
		if shut[k] <= 0.0:
			shut.erase(k)
			_nodes[k].visible = false
