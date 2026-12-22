extends Node3D
## Affichage de la partie : combattants, butin, flèches, brume et arme du joueur.
## Ne lit que MatchClient.

const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const LootView := preload("res://src/view/loot_view.gd")
const MistView := preload("res://src/view/mist_view.gd")
const CombatAnim := preload("res://src/view/combat_anim.gd")
const Rules := preload("res://src/game/rules.gd")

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
var _anim := CombatAnim.new()
var _shield: MeshInstance3D
var _shield_level := 0
var _sparks: MeshInstance3D
var _spark_time := -1.0
var _spark_parry := false
var _predicted := 0.0 ## roulade déjà montrée sans attendre le serveur (secondes restantes)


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
	_sparks = MeshInstance3D.new()
	_sparks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_sparks.visible = false
	add_child(_sparks)
	_anim.back_z = 0.36 # le sac du joueur
	_anim.guard_x = -0.3 # sinon le corps le cache à la caméra
	client.fighter_blocked.connect(_on_blocked)
	client.fighter_rolled.connect(_on_rolled)
	if player.has_signal("action_requested"):
		player.action_requested.connect(_on_action)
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
		_update_player(delta)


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
		_anim.play_attack(weapon)
	elif _fighters.has(id):
		_fighters[id].play_attack(weapon)


func _on_blocked(id: int, _by: int, parry: bool, broken: bool) -> void:
	if id == _client.my_id:
		_anim.play_block()
		_spark_time = 0.0
		_spark_parry = parry
		_sparks.mesh = FighterView.spark_mesh(parry, broken)
	elif _fighters.has(id):
		_fighters[id].play_block(parry, broken)


## La roulade part tout de suite chez le joueur : son animation aussi. « v » est l'angle
## en degrés ; sans assez d'endurance, la demande ne sert qu'à signaler la fatigue.
func _on_action(action: String, value: int) -> void:
	if action == "roll" and _client.me.get("stamina", 0.0) >= Rules.ROLL_COST:
		_anim.play_roll(Vector3.FORWARD.rotated(Vector3.UP, deg_to_rad(value)))
		_predicted = Rules.ROLL_SECONDS + 0.3


func _on_rolled(id: int, dir: Vector3) -> void:
	if id == _client.my_id:
		if _predicted <= 0.0:
			_anim.play_roll(dir)
	elif _fighters.has(id):
		_fighters[id].play_roll(dir)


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
	_anim.stop()
	_reset_player()
	_player.visible = false
	_sparks.visible = false
	_swoosh.visible = false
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


# --- Combat du joueur -------------------------------------------------------

## L'arme est accrochée à la main du joueur et le bouclier à son avant-bras ; player.gd
## anime la marche, les poses de combat sont imposées ici.
func _update_player(delta: float) -> void:
	var anchor: Node3D = _player.hand_anchor() if _player.has_method("hand_anchor") else null
	if anchor == null:
		return
	if not is_instance_valid(_held):
		_held = MeshInstance3D.new()
		anchor.add_child(_held)
		_held_weapon = ""
	var me: Dictionary = _client.me
	if not me.alive:
		_held.visible = false
		if is_instance_valid(_shield):
			_shield.visible = false
		return
	var weapons: Array = me.weapons
	var weapon: String = weapons[clampi(me.slot, 0, weapons.size() - 1)]
	_anim.equip(weapon if weapon != "" else "fists")
	_anim.shield = me.get("shield", 0)
	_anim.guard = me.get("guard", false)
	_anim.stagger = float(me.get("stagger", 0.0)) > 0.0
	_anim.aiming = _player.get("aiming") == true
	_anim.elevation = float(_player.get("aim_pitch")) if _anim.aiming else 0.0
	_predicted = maxf(_predicted - delta, 0.0)
	_anim.advance(delta)
	if _anim.shown != _held_weapon:
		_held_weapon = _anim.shown
		_held.mesh = LootView.weapon_mesh(_held_weapon)
	_held.visible = true

	var arm := anchor.get_parent() as Node3D
	var shield_hold: Node3D = _player.shield_anchor() if _player.has_method("shield_anchor") else null
	var other := shield_hold.get_parent() as Node3D if shield_hold != null else null
	# Au repos, l'arme est dressée : sinon le corps la cache à la caméra.
	var held := Vector2(arm.rotation.x, 0.0)
	if _anim.shown != "fists":
		held = CombatAnim.carry(_anim.shown, arm.rotation.x)
	var pose := _anim.pose(other.rotation.x if other != null else 0.0, held.x, held.y)
	arm.rotation = pose.ra
	if other != null:
		other.rotation = pose.la
	_held.basis = CombatAnim.hand_basis(pose, arm.basis, _anim.shown)
	_update_shield(shield_hold, pose)
	_update_body(pose)

	var trail := _anim.swoosh()
	_swoosh.visible = trail.visible
	if trail.visible:
		_swoosh.global_position = _player.global_position + Vector3.UP * 1.2
		_swoosh.rotation.y = _player_yaw() + float(trail.yaw)
	_update_sparks(delta)


func _player_yaw() -> float:
	var heading: Variant = _player.get("heading")
	return 0.0 if heading == null else float(heading)


func _update_shield(hold: Node3D, pose: Dictionary) -> void:
	if hold == null:
		return
	if not is_instance_valid(_shield):
		_shield = MeshInstance3D.new()
		hold.add_child(_shield)
		_shield_level = 0
	if _anim.shield != _shield_level and _anim.shield > 0:
		_shield.mesh = LootView.shield_mesh(_anim.shield)
	_shield_level = _anim.shield
	_shield.visible = _shield_level > 0
	var parent := (hold.get_parent() as Node3D).transform * hold.transform
	_shield.transform = parent.affine_inverse() * (pose.shield as Transform3D)


## Buste penché et roulade. L'orientation (rotation.y) reste à player.gd.
func _update_body(pose: Dictionary) -> void:
	var body: Node3D = _player.body() if _player.has_method("body") else null
	if body == null:
		return
	if _anim.rolling():
		body.transform = _anim.roll_transform(_player_yaw())
		for part in body.get_children():
			# Les jambes pivotent aux hanches : on les replie.
			if part is Node3D and not part is MeshInstance3D and absf(part.position.y - 0.82) < 0.05:
				part.rotation.x = pose.legs
		return
	_reset_player()
	body.rotation.x = pose.lean


## Remet le modèle debout, sans toucher à son orientation au-delà de celle du joueur.
func _reset_player() -> void:
	var body: Node3D = _player.body() if _player.has_method("body") else null
	if body == null:
		return
	if not body.position.is_zero_approx() or absf(body.rotation.z) > 0.001 \
			or not is_zero_approx(body.rotation.x):
		body.position = Vector3.ZERO
		body.rotation = Vector3(0, _player_yaw(), 0)


func _update_sparks(delta: float) -> void:
	if _spark_time < 0.0:
		_sparks.visible = false
		return
	_spark_time += delta
	var k := _spark_time / (0.32 if _spark_parry else 0.22)
	var yaw := _player_yaw()
	_sparks.visible = k < 1.0
	_sparks.global_position = _player.global_position + Vector3.UP * 1.3 \
			+ Vector3.FORWARD.rotated(Vector3.UP, yaw) * 0.66
	_sparks.rotation.y = yaw
	_sparks.scale = Vector3.ONE * lerpf(0.5, 1.25, sqrt(minf(k, 1.0)))
	if k >= 1.0:
		_spark_time = -1.0
