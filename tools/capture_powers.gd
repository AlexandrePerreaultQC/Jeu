extends SceneTree
## Les pouvoirs dans le vrai jeu (scène principale, serveur, caméra du joueur) : les autels de
## jour et de nuit, la prière, puis chaque pouvoir. Une planche d'images par scène, ou toutes
## les images pour en faire un film.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 960x540 --fixed-fps 30 --path . -s tools/capture_powers.gd -- --seed=1 \
##     --out=captures/pouvoirs [--only=autels,priere,dash] [--nuit] [--film] [--sans-hud]

const AltarPlan := preload("res://src/world/altar_plan.gd")
const PowerRules := preload("res://src/powers/power_rules.gd")
const Weather := preload("res://src/world/weather.gd")
const BotDirector := preload("res://src/bots/bot_director.gd")
const CreatureDirector := preload("res://src/creatures/creature_director.gd")

const CLEAR := {"rain": 0.0, "fog": 0.0, "cloud": 0.25, "kind": "clair"}
const STEP := 1.0 / 30.0
## Scène -> secondes où prendre une image de la planche.
const TIMES := {
	"priere": [0.5, 1.2, 2.0, 2.75, 3.05, 3.5],
	"dash": [0.07, 0.17, 0.27, 0.5],
	"sprint": [0.1, 0.4, 0.9, 1.6],
	"leap": [0.1, 0.4, 0.8, 1.5],
	"fire": [0.4, 0.75, 1.0, 1.2, 1.45, 1.65, 1.9, 2.4],
}

var _opts := {"seed": "1", "out": "captures/pouvoirs", "only": ""}
var _main: Node
var _sim: RefCounted
var _data: RefCounted
var _me: RefCounted
var _altars: Array[Dictionary] = []
var _shots: Array[Image] = []
var _filmed := 0


func _initialize() -> void:
	_run()


class _StillBots extends BotDirector:
	func update() -> void:
		pass


class _StillBeasts extends CreatureDirector:
	func update() -> void:
		pass


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		_opts[arg.trim_prefix("--").get_slice("=", 0)] = arg.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(_opts.out)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	_main = load("res://src/main.tscn").instantiate()
	_main.match_mode = "solo"
	_main.prepare_ahead = false
	root.add_child(_main)
	await _loaded()
	if _main.data.seed_value != int(_opts.seed): # sans --seed sur la ligne de commande
		_main.new_island(int(_opts.seed))
		await _loaded()
	_sim = _main.server.sim
	_data = _main.data
	_me = _sim.fighters[0]
	_sim.tick = 2000
	_sim.time = 100.0
	_main.server.bots = _StillBots.new()
	_main.server.creatures = _StillBeasts.new()
	for f in _sim.fighters:
		if f != _me:
			f.pos = Vector3(900.0, maxf(_data.height_at(900.0, 900.0), 0.0), 900.0)
	if _opts.has("sans-hud"):
		_main._hud.visible = false
	var state := CLEAR.duplicate()
	state.hour = 0.5 if _opts.has("nuit") else 11.0
	state.night = Weather.night_at_hour(state.hour)
	_main._ambience.freeze(state)
	_altars = AltarPlan.make(_data)
	if _wanted("autels"):
		for key: String in PowerRules.POWERS:
			await _altar(key)
		_sheet("autels", 2)
	if _wanted("priere"):
		await _prayer()
	for key: String in PowerRules.POWERS.keys() + ["leap"]:
		if _wanted(key):
			await _power(key)
	quit()


func _wanted(scene: String) -> bool:
	return _opts.only == "" or scene in String(_opts.only).split(",")


func _loaded() -> void:
	await process_frame
	while _main._thread != null or _main.player == null:
		await process_frame
	for k in 5:
		await process_frame


## Le joueur à « back » mètres d'un point, tourné vers lui, la caméra derrière.
func _put(target: Vector3, from: Vector3, pitch := -0.14) -> void:
	var player: Node3D = _main.player
	var spot := Vector3(from.x, _data.height_at(from.x, from.z), from.z)
	var ahead := Vector3(target.x - spot.x, 0, target.z - spot.z).normalized()
	player.place(spot + Vector3.UP * 0.1, spot + ahead * 10.0)
	_me.pos = spot
	_me.heading = atan2(-ahead.x, -ahead.z)
	player._yaw.rotation.y = _me.heading - player.rotation.y
	player._pitch.rotation.x = pitch


## Avance de « seconds » sans dessiner, sauf pour un film.
func _wait(seconds: float) -> void:
	for k in roundi(seconds / STEP):
		_me.hp = 100.0
		RenderingServer.render_loop_enabled = false
		await process_frame
		if _opts.has("film") and _filmed >= 0:
			_shoot().save_jpg("%s/film_%04d.jpg" % [_opts.out, _filmed], 0.92)
			_filmed += 1


func _shoot() -> Image:
	RenderingServer.render_loop_enabled = true
	RenderingServer.force_draw(false)
	RenderingServer.render_loop_enabled = false
	return root.get_texture().get_image()


## Deux ou trois images dessinées pour rien : ombres, exposition et reflets se posent.
func _settle() -> void:
	var filmed := _filmed
	_filmed = -1
	await _wait(0.6)
	for k in 3:
		_shoot()
		await _wait(STEP)
	_filmed = filmed


func _spot(key: String) -> Vector3:
	for altar in _altars:
		if altar.power == key:
			return altar.pos
	return Vector3.ZERO


## D'où regarder un autel : le côté le plus dégagé des arbres, vers le rivage de préférence.
func _open_side(at: Vector3, far: float) -> Vector3:
	var best := Vector3(at.x, 0, at.z).normalized()
	var least := INF
	for k in 24:
		var way := Vector3(at.x, 0, at.z).normalized().rotated(Vector3.UP, TAU * k / 24.0)
		var cost := absf(angle_difference(0.0, TAU * k / 24.0)) * 0.4
		for t: Dictionary in _data.trees:
			var to := Vector3(t.pos.x - at.x, 0, t.pos.z - at.z)
			var along := to.dot(way)
			if along > 0.0 and along < far + 7.0 and (to - way * along).length() < 3.0:
				cost += 1.0
		if cost < least:
			least = cost
			best = way
	return best


func _altar(key: String) -> void:
	var at := _spot(key)
	var side := _open_side(at, 6.0)
	_put(at, at + side * 5.2, -0.10)
	await _settle()
	_shots.append(_shoot())


func _prayer() -> void:
	var key: String = _opts.get("power", "dash")
	var at := _spot(key)
	_put(at, at + _open_side(at, 5.0) * 2.5, -0.20)
	await _settle()
	await _wait(0.5)
	_sim.powers.start_channel(_sim, _me)
	await _pictures(TIMES.priere)
	_sheet("priere", 2)


## Un pouvoir d'autel, ou « leap » : le grand saut de tous, depuis l'autel du Dash.
func _power(key: String) -> void:
	var held := PowerRules.POWERS.has(key)
	var at := _spot(key if held else "dash")
	var side := _open_side(at, 16.0)
	# Dos à l'autel, vers l'espace libre ; la boule de feu vise le sol, un peu plus loin.
	_put(at + side * 40.0, at + side * 9.0, -0.21 if key == "fire" else -0.14)
	if held:
		_sim.powers.grant(_sim, _me, key)
	_me.stamina = 100.0
	await _settle()
	await _wait(1.2)
	var player: Node3D = _main.player
	player.local_control = false
	player.set_intent(side if key != "fire" else Vector3.ZERO, false, true)
	await _wait(0.6)
	if key == "dash":
		player.request_roll()
	elif held:
		player.request_power()
	else:
		player.wants_jump = true # un appui, un saut
	await _pictures(TIMES[key])
	player.set_intent(Vector3.ZERO, false, false)
	player.local_control = true
	_sheet(key, 2)


func _pictures(times: Array) -> void:
	var now := 0.0
	for t: float in times:
		await _wait(t - now)
		now = t
		_shots.append(_shoot())


func _sheet(scene: String, cols: int) -> void:
	var size := _shots[0].get_size()
	var sheet := Image.create(size.x * cols, size.y * ceili(float(_shots.size()) / cols), false, Image.FORMAT_RGB8)
	for k in _shots.size():
		_shots[k].convert(Image.FORMAT_RGB8)
		@warning_ignore("integer_division")
		sheet.blit_rect(_shots[k], Rect2i(Vector2i.ZERO, size), Vector2i(k % cols, k / cols) * size)
	_shots.clear()
	var file := "%s/%s%s.png" % [_opts.out, scene, "_nuit" if _opts.has("nuit") else ""]
	print(file, " ", error_string(sheet.save_png(file)))
