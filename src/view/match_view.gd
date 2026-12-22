extends Node3D
## Affichage de la partie : combattants, butin, flèches, brume et arme du joueur.
## Ne lit que MatchClient.

const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const LootView := preload("res://src/view/loot_view.gd")
const MistView := preload("res://src/view/mist_view.gd")

const GRACE := 0.25        ## avant de retirer un disparu : le message de mort peut suivre
const STUCK_SECONDS := 4.0 ## flèche plantée
const MAX_FLIGHT := 2.5
const PLAYER_TUNIC := Color(0.55, 0.16, 0.13)

var mist: MistView

var _data: IslandData
var _client: MatchClient
var _player: Node3D
var _fighters := {}  ## id -> FighterView
var _missing := {}   ## id -> secondes d'absence
var _dead := {}      ## id -> true
var _loot := {}      ## id -> LootView
var _arrows := {}    ## numéro -> {node, dir, speed, age, end, left, gone}
var _held: MeshInstance3D
var _held_weapon := ""
var _swoosh: MeshInstance3D
var _attack := -1.0
var _attack_weapon := "fists"


func setup(data: IslandData, client: MatchClient, player: Node3D) -> void:
	_data = data
	_client = client
	_player = player
	mist = MistView.new()
	add_child(mist)
	mist.setup(client)
	_swoosh = MeshInstance3D.new()
	_swoosh.mesh = FighterView.swoosh_mesh()
	_swoosh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_swoosh.visible = false
	add_child(_swoosh)
	client.fighter_attacked.connect(_on_attacked)
	client.fighter_hurt.connect(_on_hurt)
	client.fighter_died.connect(_on_died)
	client.arrow_fired.connect(_on_arrow_fired)
	client.arrow_ended.connect(_on_arrow_ended)


func _process(delta: float) -> void:
	if _client == null:
		return
	_sync_fighters(delta)
	_sync_loot()
	_move_arrows(delta)
	if is_instance_valid(_player) and _player.is_inside_tree():
		mist.set_viewer(_player.global_position)
		_update_held(delta)


func _sync_fighters(delta: float) -> void:
	for id in _client.fighters:
		if _dead.has(id) or id == _client.my_id:
			continue
		var info: Dictionary = _client.fighters[id]
		_missing.erase(id)
		if _fighters.has(id):
			_fighters[id].apply(info)
		else:
			var view := FighterView.new()
			view.delay = _client.view_delay
			add_child(view)
			view.setup(info)
			_fighters[id] = view
	for id in _fighters.keys():
		if _client.fighters.has(id):
			continue
		_missing[id] = float(_missing.get(id, 0.0)) + delta
		if _missing[id] >= GRACE:
			_fighters[id].queue_free()
			_fighters.erase(id)
			_missing.erase(id)


func _sync_loot() -> void:
	for id in _client.loot:
		if not _loot.has(id):
			var view := LootView.new()
			add_child(view)
			view.setup(_client.loot[id])
			_loot[id] = view
		else:
			_loot[id].position = _client.loot[id].pos
	for id in _loot.keys():
		if not _client.loot.has(id):
			_loot[id].queue_free()
			_loot.erase(id)


func _on_attacked(id: int, weapon: String) -> void:
	if id == _client.my_id:
		_attack = 0.0
		_attack_weapon = weapon
	elif _fighters.has(id):
		_fighters[id].play_attack(weapon)


func _on_hurt(id: int, _by: int, _amount: float) -> void:
	if _fighters.has(id):
		_fighters[id].play_hurt()


func _on_died(id: int, _by: int, _cause: String, _rank: int) -> void:
	if _dead.has(id):
		return
	_dead[id] = true
	_missing.erase(id)
	if id == _client.my_id:
		_fall_player()
	elif _fighters.has(id):
		_fighters[id].play_death() # la vue se supprime seule
		_fighters.erase(id)


## Le joueur mort disparaît au profit d'un corps qui tombe, à ses couleurs.
func _fall_player() -> void:
	if not is_instance_valid(_player) or not _player.is_inside_tree():
		return
	var heading: Variant = _player.get("heading")
	var corpse := FighterView.new()
	add_child(corpse)
	corpse.setup({"id": _client.my_id, "pos": _player.global_position,
			"heading": 0.0 if heading == null else heading, "armor": _client.me.armor,
			"tunic": PLAYER_TUNIC})
	corpse.play_death()
	_player.visible = false
	if _held != null:
		_held.visible = false


# --- Flèches ----------------------------------------------------------------

func _on_arrow_fired(arrow: int, by: int, from: Vector3, dir: Vector3, speed: float, weapon: String) -> void:
	_on_attacked(by, weapon)
	_free_arrow(arrow)
	var node := MeshInstance3D.new()
	node.mesh = LootView.arrow_mesh(weapon)
	node.visibility_range_end = 200.0
	add_child(node)
	var d := dir.normalized()
	var up := Vector3.UP if absf(d.y) < 0.99 else Vector3.RIGHT
	node.transform = Transform3D(Basis.looking_at(d, up), from)
	_arrows[arrow] = {"node": node, "dir": d, "speed": speed, "age": 0.0, "end": null,
			"left": INF, "stuck": -1.0}


func _on_arrow_ended(arrow: int, pos: Vector3) -> void:
	if not _arrows.has(arrow):
		return
	var a: Dictionary = _arrows[arrow]
	a.end = pos
	# Distance restante jusqu'au point d'arrivée, dans le sens du vol.
	a.left = maxf((pos - (a.node as Node3D).position).dot(a.dir), 0.0)


func _move_arrows(delta: float) -> void:
	for id in _arrows.keys():
		var a: Dictionary = _arrows[id]
		var node: Node3D = a.node
		if a.stuck >= 0.0:
			a.stuck += delta
			if a.stuck >= STUCK_SECONDS:
				_free_arrow(id)
			continue
		a.age += delta
		var step: float = a.speed * delta
		if a.end != null and step >= float(a.left):
			node.position = a.end
			a.stuck = 0.0
			continue
		node.position += (a.dir as Vector3) * step
		a.left -= step
		if a.age > MAX_FLIGHT:
			_free_arrow(id)


func _free_arrow(id: int) -> void:
	if _arrows.has(id):
		_arrows[id].node.queue_free()
		_arrows.erase(id)


# --- Arme du joueur ---------------------------------------------------------

## L'arme est accrochée à la main du joueur ; player.gd anime la marche, le coup est animé ici.
func _update_held(delta: float) -> void:
	var anchor: Node3D = _player.hand_anchor() if _player.has_method("hand_anchor") else null
	if anchor == null:
		return
	if not is_instance_valid(_held):
		_held = MeshInstance3D.new()
		anchor.add_child(_held)
		_held_weapon = ""
	var me: Dictionary = _client.me
	var weapons: Array = me.weapons
	var weapon: String = weapons[clampi(me.slot, 0, weapons.size() - 1)]
	if _attack >= 0.0:
		weapon = _attack_weapon if _attack_weapon != "fists" else ""
	if weapon != _held_weapon:
		_held_weapon = weapon
		_held.mesh = LootView.weapon_mesh(weapon)
	_held.visible = me.alive
	# Au repos, l'arme est dressée : sinon le corps la cache à la caméra.
	_held.rotation = Vector3(1.57 if weapon == "bow" else (0.0 if weapon == "crossbow" else 1.15), 0, 0)
	_held.position = Vector3.ZERO
	_swoosh.visible = false
	if _attack < 0.0:
		return
	_attack += delta
	var k := _attack / 0.4
	if k >= 1.0 or not me.alive:
		_attack = -1.0
		return
	# Passé après la physique, on impose la pose du bras le temps du coup.
	var arm := anchor.get_parent() as Node3D
	match _attack_weapon:
		"bow", "crossbow":
			arm.rotation.x = 1.57
			_held.rotation.x = 0.0
		"spear":
			arm.rotation.x = 1.57
			_held.rotation.x = -1.57
			_held.position.y = -sin(k * PI) * 0.5
		"fists":
			arm.rotation.x = sin(minf(k * 1.6, 1.0) * PI) * 1.7
		_:
			arm.rotation.x = FighterView.chop_angle(k)
			_held.rotation.x = 0.0
	if _attack_weapon not in ["bow", "crossbow", "spear"] and k > 0.15 and k < 0.75:
		var heading: Variant = _player.get("heading")
		_swoosh.visible = true
		_swoosh.global_position = _player.global_position + Vector3.UP * 1.2
		_swoosh.rotation.y = (0.0 if heading == null else float(heading)) \
				+ lerpf(-0.6, 0.6, clampf((k - 0.15) / 0.6, 0.0, 1.0))
