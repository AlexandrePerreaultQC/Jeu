extends "res://tools/capture_beauty.gd"
## Photos du site : le vrai jeu, sans affichage ni repères, vu par une caméra libre.
## xvfb-run -a -s "-screen 0 1920x1080x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1920x1080 --fixed-fps 30 --path . -s tools/capture_site.gd -- \
##     --seed=1 --out=captures/site [--only=accueil,combat]

const FAR := Vector3(900.0, 0.0, 900.0)
const NO_MIST := 6000.0
## Combattants du duel : arme, armure, bouclier.
const DUEL := [["sword", 2, 1], ["axe", 1, 0]]
const DUEL_SHOTS := 3 ## images gardées, une toutes les DUEL_STEP images de jeu
const DUEL_STEP := 5

var _camera: Camera3D


func _tour() -> void:
	_sim.mist.radius = NO_MIST
	_camera = Camera3D.new()
	_camera.fov = 55.0
	_camera.far = 4000.0
	root.add_child(_camera)
	_me.weapons[0] = "sword"
	_me.armor = 2
	_me.shield = 1
	await _castle()
	await _towns()
	await _duel()
	await _ride()


## Le joueur de dos face au château. Chaque vue : distance, angle (tours), décalage de la
## caméra à gauche du joueur, visée à gauche du château, heure.
const CASTLE := {
	"accueil_0": [118.0, 0.0, 1.2, 28.0, 10.0],
	"accueil_1": [118.0, 0.965, 1.2, 28.0, 10.0],
	"accueil_2": [118.0, 0.06, 1.2, 28.0, 10.0],
	"chateau_0": [76.0, 0.0, -1.6, 0.0, 19.3],
	"chateau_1": [84.0, 0.0, 1.6, 6.0, 9.5],
}


func _castle() -> void:
	for shot: String in CASTLE:
		if not _wanted(shot.get_slice("_", 0)):
			continue
		var v: Array = CASTLE[shot]
		var out := Vector3(0.0, 0.0, 1.0).rotated(Vector3.UP, float(v[1]) * TAU)
		var spot := _free_near(out * float(v[0]))
		_put(spot, -out)
		var left := out.cross(Vector3.UP)
		await _take(shot, spot + out * 5.0 + left * float(v[2]) + Vector3.UP * 2.4,
				Vector3(0, _data.castle_y + 9.0, 0) + left * float(v[3]), v[4])


func _towns() -> void:
	for tier: int in [3]:
		var town: Dictionary = _data.villages.filter(func(x: Dictionary) -> bool: return x.tier == tier)[0]
		var centre := Vector3(town.pos.x, town.y, town.pos.y)
		for k: int in [2]:
			var out := Vector3(town.pos.x, 0, town.pos.y).normalized().rotated(Vector3.UP, k * TAU / 4.0)
			var spot := _free_near(centre + out * float(town.radius) * 0.45)
			_put(spot, centre - spot)
			await _take("village_%d" % tier, spot + out * 4.5 + Vector3.UP * 2.6,
					centre + Vector3.UP * 3.0, 16.5)


func _duel() -> void:
	if not _wanted("combat"):
		return
	var spot := _flat(0.3)
	_put(spot + Vector3(0, 0, 14), Vector3(0, 0, 1))
	var bots := BotDirector.new()
	bots.setup(_sim, _main.server.nav)
	_main.server.bots = bots
	var pair: Array = [_sim.fighters[1], _sim.fighters[2]]
	for k in 2:
		pair[k].weapons[0] = DUEL[k][0]
		pair[k].armor = DUEL[k][1]
		pair[k].shield = DUEL[k][2]
		pair[k].pos = _ground(spot + Vector3(k * 3.2 - 1.6, 0, 0))
	var kept := 0
	var wait := 0
	for frame in 500:
		for f in pair:
			f.hp = maxf(f.hp, 70.0)
		RenderingServer.render_loop_enabled = false
		await process_frame
		wait -= 1
		if frame > 40 and wait <= 0 and (pair[0].swing != "" or pair[1].swing != ""):
			var middle: Vector3 = (pair[0].pos + pair[1].pos) * 0.5
			var across: Vector3 = (pair[1].pos - pair[0].pos).cross(Vector3.UP).normalized()
			var along: Vector3 = across.cross(Vector3.UP)
			await _take("combat_%d" % kept, middle - across * 3.3 + along * 1.3 + Vector3.UP * 1.5,
					middle + Vector3.UP * 1.1, 16.5, 2)
			kept += 1
			wait = DUEL_STEP
			if kept == DUEL_SHOTS:
				break
	_main.server.bots = _StillBots.new()
	for f in pair:
		f.pos = FAR


func _ride() -> void:
	if not _wanted("cheval"):
		return
	var spot := _flat(0.3)
	var ahead := Vector3(-spot.x, 0, -spot.z).normalized()
	_put(spot, ahead)
	RenderingServer.render_loop_enabled = false
	var mine: RefCounted = _sim.population._add(_sim, "horse", Vector2(spot.x + 1.4, spot.z), 970, -1)
	mine.pos = _ground(spot + Vector3(1.4, 0, 0))
	await _frames(10)
	_main.client.send_action("mount", 0)
	await _frames(40)
	_main.player.local_control = false
	for k in 60:
		_main.player.set_intent(ahead, false, true)
		RenderingServer.render_loop_enabled = false
		await process_frame
	for k in 6:
		var at: Vector3 = _main.player.global_position
		var side := ahead.rotated(Vector3.UP, 0.75 if k < 3 else 2.3)
		await _take("cheval_%d" % k, at + side * 5.2 + Vector3.UP * 1.9, at + Vector3.UP * 1.5, 10.0, 3)


## Une photo ; « settle » : images de jeu laissées au décor pour se poser.
func _take(shot: String, eye: Vector3, target: Vector3, hour: float, settle := 24) -> void:
	if not _wanted(shot.get_slice("_", 0)):
		return
	var state := CLEAR.duplicate()
	state.hour = hour
	state.night = Weather.night_at_hour(hour)
	_main._ambience.freeze(state)
	eye.y = maxf(eye.y, _ground(eye).y + 0.8)
	for layer in _main.find_children("*", "CanvasLayer", true, false):
		layer.offset = Vector2(0, 9999) # « visible » est rétabli par le jeu à chaque image
	for k in settle:
		RenderingServer.render_loop_enabled = k >= settle - 2
		_me.hp = 100.0
		_camera.look_at_from_position(eye, target)
		_camera.make_current()
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_jpg("%s/%s.jpg" % [_out, shot], 0.9)
	print("photo ", shot)
