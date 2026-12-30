extends "res://tools/capture_beauty.gd"
## Dans le vrai jeu : les trois chariots du convoi au bord de leur lieu de départ, la météorite et son cratère, la couronne et le
## rituel de résurrection, de jour et de nuit (mêmes options que capture_beauty.gd). Vues d'une caméra libre, sans interface.

const CartView := preload("res://src/view/cart_view.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const MeteorRules := preload("res://src/game/meteor_rules.gd")
const MeteorView := preload("res://src/view/meteor_view.gd")
const RitualView := preload("res://src/view/ritual_view.gd")
const ReviveRules := preload("res://src/game/revive_rules.gd")
const Styles := preload("res://src/world/island_styles.gd")

const DAY := 11.0
const NIGHT := 0.5
const CARTS := {"rive": Styles.SEA, "ville_haute": Styles.GUILD, "ailleurs": Styles.MIST}

var _eye: Camera3D


func _tour() -> void:
	_eye = Camera3D.new()
	_eye.fov = 50.0
	_eye.far = 4000.0
	_main.add_child(_eye)
	for name: String in CARTS:
		await _cart(name, CARTS[name])
	await _meteor()
	await _crown()
	await _ritual()


## Un chariot sur le chemin, au bord d'un village de cette sorte.
func _cart(name: String, style: int) -> void:
	if not (_wanted("chariot_" + name) or _wanted("chariot_nuit_" + name)):
		return
	var best := Vector2.INF
	var way := 0.0
	for k in _data.villages.size():
		var v: Dictionary = _data.villages[k]
		if Styles.of_village(_data, k) != style or v.has("coast"):
			continue
		for road: Variant in _data.roads:
			var points: PackedVector2Array = road if road is PackedVector2Array else road.points
			for i in range(3, points.size() - 3):
				var gap := points[i].distance_to(v.pos)
				var ahead := (points[i + 2] - points[i - 2]).normalized()
				if gap > float(v.radius) + 6.0 and gap < float(v.radius) + 28.0 and not best.is_finite() \
						and absf(_data.height_at(points[i].x + ahead.x * 4.0, points[i].y + ahead.y * 4.0) - _data.height_at(points[i].x, points[i].y)) < 0.35:
					best = points[i]
					way = atan2(-ahead.x, -ahead.y)
	if not best.is_finite():
		print("pas de chemin pour ", name)
		return
	var at := _ground(Vector3(best.x, 0.0, best.y))
	var cart := CartView.new()
	cart.style = CartView.style_of(_data, at, at)
	_main._match_view.add_child(cart)
	cart.setup({"id": 1, "pos": at, "heading": way})
	print("chariot %s : modèle %d" % [name, CartView.LOOKS[cart.style]])
	var turn := Basis(Vector3.UP, way)
	await _look("chariot_" + name, at + turn * Vector3(5.6, 2.3, 2.6), at + turn * Vector3(0.0, 0.85, -0.9), DAY, at + turn * Vector3(-3.0, 0.0, 0.5))
	await _look("chariot_nuit_" + name, at + turn * Vector3(4.2, 2.0, 5.4), at + turn * Vector3(0.0, 0.9, 0.0), NIGHT, at + turn * Vector3(-3.0, 0.0, 0.5))
	cart.queue_free()


func _meteor() -> void:
	var spot := _flat(0.3)
	var client := MatchClient.new()
	var view := MeteorView.new()
	_main._match_view.add_child(view)
	view.setup(_data, client)
	view.set_process(false)
	var back := MeteorView.COME_FROM.normalized()
	client.meteor = {"pos": spot, "left": 0.55, "fall": MeteorRules.FALL_SECONDS, "radius": MeteorRules.RADIUS}
	view._process(0.02)
	var ball: Vector3 = view._ball.position
	await _look("meteore", _ground(spot + back.cross(Vector3.UP).normalized() * 75.0) + Vector3.UP * 3.0, ball - back * -22.0, DAY, spot + Vector3(30.0, 0.0, 0.0))
	client.meteor.left = 0.0
	view._process(0.02)
	view._process(3.0)
	view._process(0.02)
	var side := Vector3(-0.8, 0.0, 0.6)
	await _look("cratere", spot + side * 19.0 + Vector3.UP * 9.0, spot, DAY, spot + side.rotated(Vector3.UP, 1.0) * 9.5)
	await _look("cratere_ras", _ground(spot + side * 15.0) + Vector3.UP * 1.7, spot + Vector3.UP * 0.3, DAY, spot + side.rotated(Vector3.UP, 1.0) * 9.5)
	await _look("cratere_nuit", spot + side * 19.0 + Vector3.UP * 9.0, spot, NIGHT, spot + side.rotated(Vector3.UP, 1.0) * 9.5)
	view.queue_free()
	await process_frame
	# Le même sur une pente : il l'épouse.
	var steep := _slope()
	client.meteor.pos = steep
	view = MeteorView.new()
	_main._match_view.add_child(view)
	view.setup(_data, client)
	view._process(0.02)
	await _look("cratere_pente", steep + Vector3(-15.0, 13.0, 13.0), steep, DAY, steep + Vector3(12.0, 0.0, 0.0))
	view.queue_free()


## Un pré dégagé en pente d'environ une demie.
func _slope() -> Vector3:
	for i in range(0, _data.N * _data.N, 17):
		var p: Vector2 = _data.cell_pos(i)
		if _data.heights[i] < 6.0 or _data.heights[i] > 60.0 or p.length() < 160.0:
			continue
		var tilt := Vector2(_data.height_at(p.x + 6.0, p.y) - _data.height_at(p.x - 6.0, p.y), _data.height_at(p.x, p.y + 6.0) - _data.height_at(p.x, p.y - 6.0)) / 12.0
		if tilt.length() > 0.32 and tilt.length() < 0.5 and range(12).all(func(k: int) -> bool:
				var q := p + Vector2.from_angle(k * TAU / 12.0) * 10.0
				return _data.blocked[_data.index_at(q.x, q.y)] == 0):
			return Vector3(p.x, _data.surface_at(p.x, p.y), p.y)
	return _flat(0.3)


func _someone(at: Vector3, heading: float, more := {}) -> FighterView:
	var who := FighterView.new()
	_main._match_view.add_child(who)
	var info := {"id": 40, "pos": at, "heading": heading, "speed": 0.0, "health": 1.0, "armor": 2, "weapon": "sword"}
	info.merge(more, true)
	who.setup(info)
	for label: Node in who.find_children("*", "Label3D", true, false):
		label.visible = false
	return who


func _crown() -> void:
	var spot := _flat(0.3)
	var near := _someone(spot, 0.4, {"crown": true})
	var far := _someone(_ground(spot + Vector3(-7.0, 0.0, -22.0)), 0.4, {"crown": true, "id": 41})
	await _look("couronne", spot + Vector3(0.35, 2.15, -2.3), spot + Vector3(-0.1, 1.95, 0.0), DAY, spot + Vector3(6.0, 0.0, 4.0))
	await _look("couronne_nuit", spot + Vector3(0.35, 2.15, -2.3), spot + Vector3(-0.1, 1.95, 0.0), NIGHT, spot + Vector3(6.0, 0.0, 4.0))
	await _look("couronne_loin", spot + Vector3(-1.0, 2.4, 6.0), spot + Vector3(-3.0, 1.6, -8.0), DAY, spot + Vector3(6.0, 0.0, 14.0))
	near.queue_free()
	far.queue_free()


func _ritual() -> void:
	var church: Dictionary = _data.churches[0]
	var spot := _ground(Vector3(church.altar.x, 0.0, church.altar.y))
	var out := Vector3(church.altar.x - church.pos.x, 0.0, church.altar.y - church.pos.y).normalized()
	var from := spot + (out * 7.0).rotated(Vector3.UP, 0.75) + Vector3.UP * 2.8
	var who := _someone(spot, 0.4, {"id": 42})
	for shot: Array in [["rituel_debut", 0.0, 0.8, DAY], ["rituel", 0.62, 6.0, DAY], ["rituel_nuit", 0.62, 6.0, NIGHT], ["rituel_nuit_fin", 0.99, 14.0, NIGHT]]:
		var rite := RitualView.new()
		_main._match_view.add_child(rite)
		rite.set_process(false)
		rite.sync([{"pos": spot, "left": ReviveRules.SECONDS * (1.0 - float(shot[1]))}])
		for k in 60:
			rite.advance(float(shot[2]) / 60.0)
		await _look(shot[0], from, spot + Vector3(0.0, 1.75, 0.0), shot[3], from + out * 4.0)
		rite.queue_free()
	who.queue_free()


## from, to : la caméra ; stand : où se tient le joueur, autour de qui pousse l'herbe.
func _look(shot: String, from: Vector3, to: Vector3, hour: float, stand: Vector3) -> void:
	if not _wanted(shot):
		return
	_put(_ground(stand), to - stand)
	_eye.look_at_from_position(from, to)
	_eye.make_current()
	var state := CLEAR.duplicate()
	state.hour = hour
	state.night = Weather.night_at_hour(hour)
	_main._ambience.freeze(state)
	for k in 60: # seules les dernières images sont dessinées (--fixed-fps obligatoire)
		RenderingServer.render_loop_enabled = k >= 54
		_me.hp = 100.0
		_eye.make_current()
		await process_frame
	for layer: CanvasLayer in root.find_children("*", "CanvasLayer", true, false):
		layer.visible = false # après la dernière image du jeu, qui les remontre
	RenderingServer.force_draw()
	root.get_texture().get_image().save_png("%s/ile%d_%s.png" % [_out, _seed, shot])
	print("vue %s : appels %d, triangles %d" % [shot, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
