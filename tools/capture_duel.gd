extends "res://tools/capture_beauty.gd"
## Deux combattants au corps à corps, vus de côté et de dessus : bot contre bot, puis mon
## personnage contre un bot. Imprime, à chaque coup porté, l'écart entre le corps de
## l'attaquant et sa cible. Mêmes options que capture_beauty.gd (« --out=captures/duel »).

const SHEET := Vector2i(360, 300)
const KEYS := 8 ## images par planche, une toutes les trois images de jeu

var _views: Array[SubViewport] = []
var _cams: Array[Camera3D] = []


func _initialize() -> void:
	_run.call_deferred()


func _tour() -> void:
	var bots: RefCounted = BotDirector.new()
	bots.setup(_sim, _main.server.nav)
	_main.server.bots = bots
	for child in _main.find_children("*", "CanvasLayer", true, false):
		child.visible = false
	for k in 2:
		var view := SubViewport.new()
		view.size = SHEET
		view.world_3d = root.world_3d
		view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		root.add_child(view)
		var cam := Camera3D.new()
		cam.fov = 38.0
		view.add_child(cam)
		cam.make_current()
		_views.append(view)
		_cams.append(cam)
	for weapon: String in [_weapon()]:
		var spot := _flat(0.3)
		var side := Vector3(1, 0, 0)
		_put(spot + Vector3(0, 0, 25), Vector3(0, 0, -1))
		await _duel("bots_" + weapon, _sim.fighters[1], _sim.fighters[2], spot, weapon, false)
		await _duel("moi_" + weapon, _me, _sim.fighters[3], spot + side * 8.0, weapon, true)


func _weapon() -> String:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--arme="):
			return arg.get_slice("=", 1)
	return "sword"


func _duel(label: String, a: RefCounted, b: RefCounted, spot: Vector3, weapon: String, mine: bool) -> void:
	for f in [a, b]:
		f.weapons[0] = weapon
		f.hp = 100.0
	var half := Vector3(1.6, 0, 0)
	b.pos = _ground(spot + half)
	if mine:
		_put(_ground(spot - half), half)
	else:
		a.pos = _ground(spot - half)
	var sheet := Image.create(SHEET.x * KEYS, SHEET.y * 2, false, Image.FORMAT_RGBA8)
	var hp := [a.hp, b.hp]
	var angles: Array[int] = []
	var gaps: Array[float] = []
	var first := -1
	for frame in 420:
		a.hp = maxf(a.hp, 60.0)
		b.hp = maxf(b.hp, 60.0)
		hp = [a.hp, b.hp] if frame == 0 else hp
		if mine:
			var to: Vector3 = b.pos - _main.player.global_position
			_main.player._yaw.rotation.y = atan2(-to.x, -to.z) - _main.player.rotation.y
			_main.player._pitch.rotation.x = -0.25
			_main.player.wants_attack = true
		if not mine and frame < 2:
			a.pos = _ground(spot - half)
		await process_frame
		for i in 2:
			var victim: RefCounted = [a, b][i]
			var other: RefCounted = [a, b][1 - i]
			if victim.hp < float(hp[i]) - 0.5:
				var to := Vector2(victim.pos.x - other.pos.x, victim.pos.z - other.pos.z)
				var facing := Vector2(0, -1).rotated(-_shown_heading(other))
				angles.append(roundi(rad_to_deg(absf(facing.angle_to(to)))))
				gaps.append(snappedf(to.length(), 0.01))
			hp[i] = victim.hp
		var k := frame - first
		var middle: Vector3 = (a.pos + b.pos) * 0.5
		var across: Vector3 = (b.pos - a.pos).cross(Vector3.UP).normalized()
		_cams[0].look_at_from_position(middle + across * 5.5 + Vector3.UP * 1.6, middle + Vector3.UP)
		_cams[1].look_at_from_position(middle + Vector3.UP * 7.0, middle, across)
		if first < 0 and frame > 40 and angles.size() > 2 and _swinging(a):
			first = frame + 1
		if first >= 0 and k >= 0 and k % 2 == 0 and k / 2 < KEYS:
			await RenderingServer.frame_post_draw
			for row in 2:
				var shot := _views[row].get_texture().get_image()
				shot.convert(Image.FORMAT_RGBA8)
				sheet.blit_rect(shot, Rect2i(Vector2i.ZERO, SHEET), Vector2i(SHEET.x * (k / 2), SHEET.y * row))
	sheet.save_png("%s/%s.png" % [_out, label])
	print("%s : %d coups, écarts corps-cible (degrés) %s, distances %s" % [label, angles.size(), angles, gaps])
	_main.player.wants_attack = false
	a.pos = Vector3(900.0, 0.0, 900.0) if a != _me else a.pos
	b.pos = Vector3(900.0, 0.0, 950.0)


func _swinging(f: RefCounted) -> bool:
	return f.swing != ""


func _shown_heading(f: RefCounted) -> float:
	if f == _me:
		return _main.player.heading
	var view: Node3D = _main._match_view._fighters.get(f.id)
	return view.rotation.y if view != null else f.heading
