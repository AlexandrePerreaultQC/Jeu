extends SceneTree
## Images 1600x900 de l'affichage d'une partie, avec un client rempli à la main.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --fixed-fps 30 --path . \
##     -s tools/capture_match.gd -- --seed=1 --out=captures [--only=combat,butin]
## (--fixed-fps rend les animations identiques d'une machine à l'autre)

const Player := preload("res://src/player/player.gd")
const Rules := preload("res://src/game/rules.gd")
const Hud := preload("res://src/ui/hud.gd")
const SIZE := Vector2i(1600, 900)
const FAR_SHOT := 30.0 ## distance de la cible des visées lointaines

var _viewport: SubViewport
var _camera: Camera3D
var _out := "captures"
var _seed := 1
var _only := PackedStringArray()
var _states := PackedStringArray() ## états des gros plans (--states=repos,course), tous sinon

var _data
var _map: Image
var _player: Node3D
var _client
var _view: Node3D
var _hud: CanvasLayer
var _spot := Vector3.ZERO   ## lieu de la scène : bord d'un village
var _forward := Vector3.FORWARD


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			_seed = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--states="):
			_states = arg.get_slice("=", 1).split(",")
		elif arg.begins_with("--only="):
			_only = arg.get_slice("=", 1).split(",")
	DirAccess.make_dir_recursive_absolute(_out)
	var generator: GDScript = load("res://src/world/island_generator.gd")
	var island_view: GDScript = load("res://src/world/island_view.gd")
	_data = generator.generate(_seed)
	_map = island_view.map_image(_data)
	_viewport = SubViewport.new()
	_viewport.size = SIZE
	_viewport.msaa_3d = Viewport.MSAA_2X
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(_viewport)
	var island: Node3D = island_view.new()
	_viewport.add_child(island)
	island.build(_data)
	_camera = Camera3D.new()
	_camera.fov = 70.0
	_camera.far = 4000.0
	_viewport.add_child(_camera)
	_find_spot()

	if "mains" in _only:
		await _hands()
	await _combat()
	await _windup()
	await _guard("garde", 0)
	await _guard("garde_epee", 1)
	await _parry()
	await _stagger()
	await _roll()
	await _back()
	await _backs()
	await _drawn()
	await _tired()
	await _loot()
	await _announce()
	await _aiming("visee", "bow", 6.0)
	await _aiming("visee_arbalete", "crossbow", 22.0)
	# Loin : il faut un terrain dégagé jusqu'à la cible et au-delà.
	var near := [_spot, _forward]
	_find_open(FAR_SHOT + 10.0)
	await _aiming("visee_loin", "bow", FAR_SHOT)
	await _aiming("visee_bandee", "bow", FAR_SHOT, Rules.DRAW_FULL)
	_spot = near[0]
	_forward = near[1]
	await _wall()
	await _inside()
	await _minimap()
	await _end(true)
	await _end(false)
	quit()


## Un terrain dégagé à côté d'un village de niveau 2, face au village.
func _find_spot() -> void:
	for v in _data.villages:
		if v.tier != 2:
			continue
		for step in 32:
			var angle := step * TAU / 32.0
			var out := Vector3(cos(angle), 0, sin(angle))
			var p: Vector3 = Vector3(v.pos.x, 0, v.pos.y) + out * (v.radius + 8.0)
			if not _clear(p, -out):
				continue
			p.y = _data.height_at(p.x, p.z)
			_spot = p
			_forward = -out
			return
	_spot = _data.spawns[0]
	_forward = Vector3(-_spot.x, 0, -_spot.z).normalized()


func _clear(p: Vector3, forward: Vector3) -> bool:
	for k in range(-6, 13):
		var q := p + forward * k
		if _data.blocked[_data.index_at(q.x, q.z)] != 0 \
				or absf(_data.height_at(q.x, q.z) - _data.height_at(p.x, p.z)) > 2.0:
			return false
	for t in _data.trees:
		if Vector2(t.pos.x - p.x, t.pos.z - p.z).length() < 11.0:
			return false
	return true


## Un terrain plat, sans arbre ni mur sur « length » mètres : près d'un départ, face
## à l'intérieur des terres ou dans une autre direction.
func _find_open(length: float) -> void:
	for start: Vector3 in _data.spawns:
		for step in 16:
			var forward := Vector3(-start.x, 0, -start.z).normalized().rotated(Vector3.UP, step * TAU / 16.0)
			var p := start + forward * 8.0
			p.y = _data.height_at(p.x, p.z)
			if _open(p, forward, length):
				_spot = p
				_forward = forward
				return
	push_warning("aucun terrain dégagé : lieu inchangé")


func _open(p: Vector3, forward: Vector3, length: float) -> bool:
	for k in range(-6, int(length) + 1):
		var q := p + forward * k
		var up: float = _data.height_at(q.x, q.z) - p.y
		if _data.blocked[_data.index_at(q.x, q.z)] == 1 or up < -1.0 or up > 0.6 \
				or _data.height_at(q.x, q.z) < 0.5:
			return false
	for t in _data.trees:
		var to := Vector2(t.pos.x - p.x, t.pos.z - p.z)
		var ahead := to.dot(Vector2(forward.x, forward.z))
		if ahead > -8.0 and ahead < length and absf(to.dot(Vector2(-forward.z, forward.x))) < 6.0:
			return false
	return true


func _at(ahead: float, side: float) -> Vector3:
	var p := _spot + _forward * ahead + _forward.cross(Vector3.UP) * side
	p.y = _data.height_at(p.x, p.z)
	return p


func _heading(dir: Vector3) -> float:
	return atan2(-dir.x, -dir.z)


func _start(pos: Vector3, facing: Vector3, own_camera := false) -> void:
	_player = Player.new()
	_player.local_control = own_camera
	_player.data = _data
	_viewport.add_child(_player)
	_player.set_physics_process(false)
	_player.place(pos, pos + facing * 10.0)
	_client = load("res://src/net/match_client.gd").new()
	_client.data = _data
	_client.my_id = 1
	_client.time = 312.0
	_client.alive = 34
	_client.mist = {"radius": 900.0, "next_radius": 800.0, "left": 48.0, "shrinking": true, "damage": 1.0}
	_client.me = fake_me()
	_view = load("res://src/view/match_view.gd").new()
	_viewport.add_child(_view)
	_view.setup(_data, _client, _player)
	_hud = load("res://src/ui/hud.gd").new()
	_viewport.add_child(_hud)
	_hud.setup(_data, _player, _map, _client)
	# Caméra placée comme celle du joueur.
	var yaw := Transform3D(Basis(Vector3.UP, _heading(facing)), pos + Vector3.UP * 1.7)
	var pitch := Transform3D(Basis(Vector3.RIGHT, -0.25), Vector3.ZERO)
	_camera.transform = yaw * pitch * Transform3D(Basis.IDENTITY, Vector3(0, 0, 5.0))
	_camera.make_current()
	if own_camera:
		_player._camera.make_current()


## Mon état, avec toutes les clés que le serveur envoie (vérifié par tests/net_test.gd).
static func fake_me() -> Dictionary:
	return {"hp": 63.0, "armor": 1, "boots": 0, "weapons": ["sword", "bow"], "slot": 0, "arrows": 17,
			"bandages": 2, "supplies": {"bandage": 2, "food": 1, "potion": 1}, "heal_left": 0.0,
			"heal_item": "", "cooldown": 0.0, "draw": -1.0, "charge": -1.0, "kills": 2, "rank": 0,
			"alive": true, "shield": 0, "stamina": 100.0, "winded": false, "windup": 0.0,
			"recover": 0.0, "stagger": 0.0, "roll_left": 0.0, "guard": false, "guard_lock": false,
			"stowed_cooldown": 0.0, "hidden": false, "crouched": false, "wanted": false,
			"wanted_left": 0.0, "mount": "", "mount_hp": 0.0, "mount_near": "", "chest_near": {},
			"trade": {}, "crown": false,
			"souls": 0, "church": "", "ritual": -1.0, "chill": 0.0}


func _stop() -> void:
	for node: Node in [_hud, _view, _player]:
		_viewport.remove_child(node)
		node.queue_free()


func _fighter(id: int, pos: Vector3, facing: Vector3, weapon: String, armor: int, speed := 0.0) -> void:
	_client.fighters[id] = {"id": id, "pos": pos, "heading": _heading(facing), "speed": speed,
			"weapon": weapon, "armor": armor, "human": false}


func _item(id: int, kind: String, item: String, amount: int, pos: Vector3) -> void:
	_client.loot[id] = {"id": id, "kind": kind, "item": item, "amount": amount, "pos": pos}


func _combat() -> void:
	if not _wanted("combat"):
		return
	_start(_spot, _forward)
	var back := -_forward
	var side := _forward.cross(Vector3.UP)
	_fighter(2, _at(2.6, -0.4), back, "axe", 2)
	_fighter(3, _at(5.0, 2.8), -side, "spear", 0, 4.2)
	_fighter(4, _at(6.0, -3.5), side, "bow", 1)
	_fighter(5, _at(11.0, 0.5), back, "sword", 3)
	_fighter(6, _at(8.0, 4.5), back, "dagger", 0)
	_fighter(7, _at(17.0, -5.0), back, "crossbow", 2)
	_fighter(8, _at(4.0, -2.2), side, "fists", 0)
	await _frames(20)
	_view.mist.set_viewer(_player.global_position)
	_client.fighter_died.emit(8, 1, "sword", 35)
	_client.fighters.erase(8)
	await _frames(14)
	_client.fighter_attacked.emit(1, "sword")
	_client.fighter_attacked.emit(2, "axe")
	_client.fighter_attacked.emit(3, "spear")
	_client.arrow_fired.emit(1, 4, _at(6.0, -3.5) + Vector3.UP * 1.4, side, 4.0, "bow")
	_client.fighter_hurt.emit(2, 1, 28.0)
	await _frames(6)
	await _save("combat")
	_stop()


func _state(id: int, shield: int, guard := false, stagger := false) -> void:
	_client.fighters[id].shield = shield
	_client.fighters[id].guard = guard
	_client.fighters[id].stagger = stagger


## Élans : hache près, de face et de côté, puis à 10 m ; lance et poings tirés en arrière.
func _windup() -> void:
	if not _wanted("elan"):
		return
	_start(_spot, _forward)
	_client.me.weapons = ["axe", "bow"]
	var back := -_forward
	var side := _forward.cross(Vector3.UP)
	_fighter(2, _at(3.0, -1.6), back, "axe", 1)
	_fighter(3, _at(3.2, 1.7), -side, "axe", 0)
	_fighter(4, _at(10.0, -2.0), back, "axe", 2)
	_fighter(5, _at(5.5, 3.6), -side, "spear", 0)
	_fighter(6, _at(6.0, -4.0), side, "fists", 0)
	await _frames(12)
	for id in [1, 2, 3, 4]:
		_client.fighter_attacked.emit(id, "axe")
	await _frames(2)
	_client.fighter_attacked.emit(5, "spear")
	_client.fighter_attacked.emit(6, "fists")
	await _frames(4)
	await _save("elan")
	_stop()


## Gardes au bouclier (bois, fer) puis arme en travers ; lv 0 : le joueur garde au bouclier.
func _guard(shot: String, bare: int) -> void:
	if not _wanted(shot):
		return
	_start(_spot, _forward)
	var back := -_forward
	var side := _forward.cross(Vector3.UP)
	_client.me.shield = 0 if bare == 1 else 2
	_client.me.guard = true
	_fighter(2, _at(3.0, -1.7), back, "sword", 1)
	_fighter(3, _at(3.0, 1.7), back, "sword" if bare == 1 else "axe", 0)
	_fighter(4, _at(4.5, 3.6), -side, "sword" if bare == 1 else "dagger", 2)
	_fighter(5, _at(8.0, 0.0), back, "spear" if bare == 1 else "sword", 0)
	_state(2, 0 if bare == 1 else 1, true)
	_state(3, 0 if bare == 1 else 2, true)
	_state(4, 0 if bare == 1 else 2, true)
	_state(5, 0 if bare == 1 else 1, true)
	await _frames(20)
	await _save(shot)
	_stop()


func _parry() -> void:
	if not _wanted("parade"):
		return
	_start(_spot, _forward)
	var back := -_forward
	_client.me.shield = 2
	_client.me.guard = true
	_fighter(2, _at(1.9, -0.3), back, "sword", 1)
	_fighter(3, _at(5.0, 2.6), back, "sword", 0)
	_fighter(4, _at(3.2, 3.2), -_forward.cross(Vector3.UP), "axe", 0)
	_state(3, 1, true)
	await _frames(12)
	_client.fighter_attacked.emit(2, "sword")
	_client.fighter_attacked.emit(4, "axe")
	await _frames(8)
	_client.fighter_blocked.emit(1, 2, true, false)
	_client.fighter_blocked.emit(3, 4, false, false)
	await _frames(3)
	await _save("parade")
	_stop()


func _stagger() -> void:
	if not _wanted("vacillement"):
		return
	_start(_spot, _forward)
	var back := -_forward
	var side := _forward.cross(Vector3.UP)
	_client.me.shield = 1
	_fighter(2, _at(2.6, -1.2), back, "sword", 1)
	_fighter(3, _at(3.6, 2.0), -side, "axe", 0)
	_fighter(4, _at(8.0, 0.5), back, "spear", 2)
	for id in [2, 3, 4]:
		_state(id, 1 if id == 2 else 0, false, true)
	await _frames(12)
	_client.fighter_blocked.emit(2, 1, false, true)
	await _frames(3)
	await _save("vacillement")
	_stop()


func _roll() -> void:
	if not _wanted("roulade"):
		return
	_start(_spot, _forward)
	var back := -_forward
	var side := _forward.cross(Vector3.UP)
	_client.me.shield = 1
	_fighter(2, _at(3.0, -2.2), back, "sword", 1)
	_fighter(3, _at(4.5, 1.6), back, "axe", 0)
	_fighter(4, _at(7.0, -0.8), back, "dagger", 0)
	await _frames(12)
	_client.fighter_rolled.emit(3, side)
	_client.fighter_rolled.emit(4, side)
	await _frames(3)
	_client.fighter_rolled.emit(2, back)
	_client.fighter_rolled.emit(1, _forward)
	await _frames(4)
	await _save("roulade")
	_stop()


## Visée : la vraie caméra du joueur, réticule sur la tête d'un combattant. Arc
## bandé (draw >= 0) : c'est le repère de chute de la distance qu'on pose sur lui.
func _aiming(shot: String, weapon: String, distance: float, draw := -1.0) -> void:
	if not _wanted(shot):
		return
	_start(_spot, _forward)
	_stop()
	# Le joueur a ici son clavier et sa caméra ; sa physique reste figée.
	_start(_spot, _forward, true)
	_client.me.merge({"weapons": [weapon, ""], "stagger": 0.0, "roll_left": 0.0, "windup": 0.0,
			"recover": 0.0, "stamina": 100.0, "shield": 0, "cooldown": 0.0, "draw": draw}, true)
	var target := _at(distance, 0.0)
	_fighter(2, target, -_forward, "sword", 1)
	await _frames(12)
	_player.combat = _client.me.duplicate()
	_player.wants_block = true
	for i in 12:
		_player._update_aim(1.0 / 30.0)
		# Tourne la caméra jusqu'à poser le réticule sur la tête.
		var cam: Camera3D = _player._camera
		var to := target + Vector3.UP * 1.65 - cam.global_position
		var now := -cam.global_basis.z
		var below := 0.0 # angle du repère sous le réticule
		if draw >= 0.0:
			var focal := SIZE.y * 0.5 / tan(deg_to_rad(cam.fov) * 0.5)
			below = atan(Hud.mark_pixels(distance, Rules.shot(weapon, Rules.draw_power(draw)).speed,
					focal, Hud.camera_setback(cam, _player.global_position)) / focal)
		_player._yaw.rotation.y += atan2(-to.x, -to.z) - atan2(-now.x, -now.z)
		_player._pitch.rotation.x += asin(to.normalized().y) + below - asin(now.y)
		await process_frame
		_player.targets = PackedVector3Array([target])
		_player._animate(1.0 / 30.0)
	_client.fighter_hurt.emit(2, 1, 52.0)
	_client.headshot.emit(2, 1)
	await _frames(3)
	await _save(shot)
	_stop()


## Bouclier au dos avec une arme à deux mains.
func _back() -> void:
	if not _wanted("dos"):
		return
	_start(_spot, _forward)
	var side := _forward.cross(Vector3.UP)
	_client.me.weapons = ["sword", "bow"]
	_client.me.slot = 1
	_client.me.shield = 2
	_client.me.stowed_cooldown = 0.6
	_fighter(2, _at(2.5, -1.8), _forward, "bow", 0)
	_fighter(3, _at(3.0, 2.0), side, "crossbow", 1)
	_fighter(4, _at(5.0, 0.6), _forward, "spear", 0)
	_fighter(5, _at(3.5, -3.6), -_forward, "sword", 0)
	_state(2, 1)
	_state(3, 2)
	_state(4, 2)
	_state(5, 2)
	for case: Array in [[2, "sword"], [3, "axe"], [4, "bow"], [5, "crossbow"]]:
		_client.fighters[case[0]].stowed = case[1]
	await _frames(20)
	await _save("dos")
	_stop()


## Gros plan des dos : joueur et autres, avec et sans bouclier.
func _backs() -> void:
	if not _wanted("dos_pres"):
		return
	_start(_spot, _forward)
	var side := _forward.cross(Vector3.UP)
	_client.me.weapons = ["sword", "bow"]
	_client.me.slot = 1
	_client.me.shield = 2
	var cases := [["bow", "sword", 1], ["sword", "bow", 1], ["sword", "spear", 0],
			["crossbow", "axe", 2], ["axe", "crossbow", 0]]
	for i in cases.size():
		var x: float = -2.6 + i * 1.3
		_fighter(2 + i, _at(1.6, x if absf(x) > 0.5 else x + 0.9), _forward, cases[i][0], i % 2)
		_state(2 + i, cases[i][2])
		_client.fighters[2 + i].stowed = cases[i][1]
	await _frames(20)
	_camera.transform = Transform3D(Basis.looking_at(_forward + Vector3.DOWN * 0.25),
			_spot - _forward * 1.9 + Vector3.UP * 2.3)
	await _frames(3)
	await _save("dos_pres")
	_stop()


## Arc bandé : joueur vu de sa caméra en visée, tireurs de profil, flèches en vol.
func _drawn() -> void:
	if not _wanted("arc"):
		return
	_start(_spot, _forward)
	var side := _forward.cross(Vector3.UP)
	_client.me.weapons = ["bow", "sword"]
	_client.me.shield = 1
	_client.me.draw = 1.0
	_fighter(2, _at(2.5, -1.8), side, "bow", 0)
	_fighter(3, _at(2.5, 1.8), -side, "bow", 1)
	_client.fighters[2].draw = 1.0
	_client.fighters[3].draw = 0.0
	await _frames(16)
	_client.arrow_fired.emit(9, 9, _at(8.0, -7.0) + Vector3.UP * 1.4,
			(side + Vector3.UP * 0.35).normalized(), 14.0, "bow")
	await _frames(24)
	await _save("arc")
	_stop()


func _tired() -> void:
	if not _wanted("endurance"):
		return
	_start(_spot, _forward)
	_client.me.stamina = 12.0
	_client.me.shield = 1
	_client.me.stowed_cooldown = 1.8
	_fighter(2, _at(2.4, 0.3), -_forward, "axe", 1)
	_item(1, "shield", "", 2, _at(0.9, 0.9))
	_item(2, "shield", "", 1, _at(2.2, -2.0))
	await _frames(12)
	_client.too_tired.emit()
	await _frames(5)
	await _save("endurance")
	_stop()


func _loot() -> void:
	if not _wanted("butin"):
		return
	_start(_spot, _forward)
	_item(1, "weapon", "dagger", 0, _at(5.5, -4.2))
	_item(2, "weapon", "axe", 0, _at(6.0, -2.8))
	_item(3, "weapon", "sword", 0, _at(1.8, 0.4))
	_item(4, "weapon", "spear", 0, _at(6.0, -1.3))
	_item(5, "weapon", "bow", 12, _at(6.0, 0.2))
	_item(6, "weapon", "crossbow", 12, _at(6.0, 1.7))
	_item(7, "armor", "", 1, _at(3.8, -2.6))
	_item(8, "armor", "", 2, _at(3.8, -1.3))
	_item(9, "armor", "", 3, _at(3.8, 1.6))
	_item(10, "bandage", "", 1, _at(3.8, 2.9))
	_item(11, "arrows", "", 10, _at(6.0, 3.2))
	_item(12, "food", "", 1, _at(2.6, -1.1))
	_item(13, "potion", "", 1, _at(2.6, 1.3))
	_client.me.heal_left = 2.4
	_client.me.heal_item = "potion"
	await _frames(12)
	await _save("butin")
	_stop()


## Sac plein devant un bandage, et annonce de l'ouverture du château.
func _announce() -> void:
	if not _wanted("annonce"):
		return
	_start(_spot, _forward)
	_client.alive = 10
	_client.time = 700.0
	_client.me.supplies = {"bandage": 3, "food": 2, "potion": 1}
	_item(1, "bandage", "", 1, _at(1.2, 0.2))
	await _frames(6)
	_client.gates_open = true
	_client.gates_opened.emit()
	await _frames(20)
	await _save("annonce")
	_stop()


func _wall() -> void:
	if not _wanted("mur"):
		return
	_start(_spot, _forward)
	# Le bord passe à 70 m devant le joueur, qui est dans la zone sûre côté centre.
	var radius := Vector2(_spot.x, _spot.z).length() + 70.0
	var facing := Vector3(_spot.x, 0, _spot.z).normalized()
	_stop()
	_start(_spot, facing)
	_client.mist = {"radius": radius, "next_radius": radius * 0.7, "left": 65.0, "shrinking": true, "damage": 2.0}
	_fighter(2, _spot + facing * 14.0, -facing, "spear", 1)
	await _frames(12)
	await _save("mur")
	_stop()


func _inside() -> void:
	if not _wanted("brume"):
		return
	_start(_spot, _forward)
	_client.mist = {"radius": Vector2(_spot.x, _spot.z).length() - 25.0, "next_radius": 150.0,
			"left": 90.0, "shrinking": true, "damage": 4.0}
	_client.me.hp = 22.0
	_fighter(2, _at(7.0, 1.0), -_forward, "axe", 0, 7.5)
	await _frames(30)
	await _save("brume")
	_stop()


func _minimap() -> void:
	if not _wanted("carte"):
		return
	_start(_spot, _forward)
	_client.mist = {"radius": 800.0, "next_radius": 550.0, "left": 100.0, "shrinking": false, "damage": 2.0}
	var key := InputEventKey.new()
	key.keycode = KEY_M
	key.pressed = true
	_hud._unhandled_input(key)
	await _frames(12)
	await _save("carte")
	_stop()


func _end(won: bool) -> void:
	var shot := "victoire" if won else "defaite"
	if not _wanted(shot):
		return
	_start(_spot, _forward)
	await _frames(6)
	if won:
		_client.alive = 1
		_client.me.rank = 1
		_client.me.kills = 6
		_client.winner_id = 1
		_client.match_over.emit(1)
	else:
		_client.alive = 12
		_client.me.alive = false
		_client.me.hp = 0.0
		_client.me.rank = 13
		_client.fighter_died.emit(1, 7, "crossbow", 13)
		_fighter(7, _at(9.0, 2.0), -_forward, "crossbow", 2)
	await _frames(30)
	await _save(shot)
	_stop()


## Gros plans (seulement avec --only=mains). Une image par état ; colonnes : les armes,
## ou les niveaux d'armure ; lignes : joueur de face, de profil et de dos (vue du jeu),
## puis un autre combattant sous les mêmes angles.
func _hands() -> void:
	const CELL := Vector2i(300, 340)
	const WEAPONS := ["dagger", "sword", "spear", "axe", "bow", "crossbow"]
	_viewport.size = CELL
	for state: String in ["repos", "marche_avant", "marche_arriere", "course", "elan", "impact", "garde",
			"garde_bouclier", "visee", "armure", "armure_course"]:
		if not _states.is_empty() and not state in _states:
			continue
		var armored: bool = state.begins_with("armure")
		var columns := 4 if armored else WEAPONS.size()
		var sheet := Image.create_empty(CELL.x * columns, CELL.y * 6, false, Image.FORMAT_RGB8)
		var moving: bool = state.begins_with("marche") or state.ends_with("course")
		for col in columns:
			var weapon: String = "sword" if armored else WEAPONS[col]
			var level := col if armored else 0
			for who in 2:
				_start(_spot, _forward)
				_hud.visible = false
				_client.me.weapons = [weapon, ""]
				_client.me.armor = level
				_client.me.shield = 2 if state == "garde_bouclier" else 0
				var target := _player
				var guard: bool = state.begins_with("garde") and Rules.can_guard(weapon, 0)
				var drawing: bool = state == "visee" and Rules.can_aim(weapon)
				var speed := 7.5 if state.ends_with("course") else (4.2 if moving else 0.0)
				if who == 0:
					_client.me.guard = guard
					_player.aiming = drawing
					_client.me.draw = 1.0 if drawing and weapon == "bow" else -1.0
				else:
					_player.visible = false
					_client.me.weapons = ["", ""]
					_fighter(2, _spot, _forward, weapon, level, speed)
					_state(2, _client.me.shield, guard)
					if drawing and weapon == "bow":
						_client.fighters[2].draw = 1.0
				await _frames(12)
				if who == 1:
					target = _view._fighters[2]
				var id := 1 if who == 0 else 2
				var stride := 1.0 if state.ends_with("course") else 0.7
				if state == "marche_arriere":
					stride = -0.7
				if moving:
					if who == 0:
						_player._arms[1].rotation.x = stride * 0.8
						_player._arms[0].rotation.x = -stride * 0.8
						_player._legs[1].rotation.x = -stride
						_player._legs[0].rotation.x = stride
					else:
						target._phase = -signf(stride) * PI * 0.5 - (4.0 + speed * 1.1) / 30.0
					await _frames(1)
				elif state == "elan" or state == "impact":
					var windup: float = Rules.WEAPONS[weapon].windup
					_client.fighter_attacked.emit(id, weapon)
					var seconds := windup * 0.7 if state == "elan" else windup
					await _frames(maxi(roundi(seconds * 30.0), 1))
				var right := _forward.cross(Vector3.UP)
				for view in 3:
					var from: Vector3 = [_forward, right, -_forward][view]
					var up := 2.6 if view == 2 else 1.45
					_camera.fov = 40.0
					_camera.look_at_from_position(_spot + from * 4.2 + Vector3.UP * up,
							_spot + Vector3.UP * 1.1)
					# Une seule image de plus : la pose bouge à peine.
					await RenderingServer.frame_post_draw
					await process_frame
					await RenderingServer.frame_post_draw
					var shot := _viewport.get_texture().get_image()
					shot.convert(Image.FORMAT_RGB8)
					sheet.blit_rect(shot, Rect2i(Vector2i.ZERO, CELL), Vector2i(col * CELL.x, (who * 3 + view) * CELL.y))
				_client.fighters.clear()
				_stop()
				await _frames(1)
		sheet.save_png("%s/mains_%s.png" % [_out, state])
		print("image mains ", state)
	_viewport.size = SIZE
	_camera.fov = 70.0


func _wanted(shot: String) -> bool:
	return _only.is_empty() or shot in _only


func _frames(count: int) -> void:
	for i in count:
		await process_frame


func _save(shot: String) -> void:
	await RenderingServer.frame_post_draw
	_viewport.get_texture().get_image().save_png("%s/ile%d_partie_%s.png" % [_out, _seed, shot])
	print("image ", shot)
