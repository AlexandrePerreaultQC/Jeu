extends SceneTree
## Écran de fin dans la vraie scène : touche d'arme pressée en mourant, clic à côté des
## boutons, caméra qui suit l'allié puis reste au sol quand il tombe à son tour.
##   godot --headless --path . -s tests/end_test.gd

const Hud := preload("res://src/ui/hud.gd")

var _main: Node
var _checks := 0
var _failures := 0


func _initialize() -> void:
	_run()


func _check(ok: bool, text: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC fin : ", text)


func _press(key: Key) -> void:
	var event := InputEventKey.new()
	event.keycode = key
	event.physical_keycode = key
	event.pressed = true
	Input.parse_input_event(event)


func _frames(count: int) -> void:
	for k in count:
		await process_frame


func _loaded() -> void:
	while _main._thread != null or _main.player == null:
		await process_frame
	await _frames(5)


## Nouvelle partie, trêve passée, tous les autres loin.
func _start(mode: String) -> RefCounted:
	_main.match_mode = mode
	_main.new_island(1)
	await _loaded()
	var sim: RefCounted = _main.server.sim
	sim.tick = 2000
	sim.time = 100.0
	for f: RefCounted in sim.fighters:
		if f.id > 2:
			f.pos = Vector3(0, f.pos.y, 0)
	return sim


func _kill(sim: RefCounted, id: int) -> void:
	sim._hits.clear()
	sim._damage.clear()
	sim._hits.append({"to": sim.fighters[id - 1], "by": 5, "damage": 900.0, "cause": "sword",
			"from": Vector2.RIGHT, "head": false})
	sim._resolve({id: 1.0})
	sim._hits.clear()
	sim._damage.clear()


func _run() -> void:
	_main = load("res://src/main.tscn").instantiate()
	_main.match_mode = "solo"
	root.add_child(_main)
	await _loaded()

	# Solo : changer d'arme au moment de mourir ne relance rien ; plus tard, si.
	var sim: RefCounted = await _start("solo")
	_kill(sim, 1)
	while not _main._hud._end.visible:
		await process_frame
	_press(KEY_2)
	await _frames(3)
	_check(_main._thread == null and _main.match_mode == "solo", "touche 2 en mourant : partie relancée")
	_check(_main._hud._end.mouse_filter == Control.MOUSE_FILTER_STOP, "un clic à côté reprend la souris")
	await create_timer(Hud.END_DELAY + 0.2).timeout
	_press(KEY_2)
	await _frames(3)
	_check(_main._thread != null and _main.match_mode == "duo", "touche 2 sans effet à l'écran de fin")
	await _loaded()

	# Duo : la caméra suit l'allié ; il tombe, elle reste au sol.
	sim = await _start("duo")
	_kill(sim, 1)
	await _frames(60)
	_check(_main._hud._spectate.visible and not _main._hud._end.visible, "pas de vue de l'allié")
	_kill(sim, 2)
	await _frames(10)
	var low := INF
	for k in 150:
		await physics_frame
		var p: Vector3 = _main.player.global_position
		low = minf(low, p.y - _main.data.height_at(p.x, p.z))
	_check(_main._hud._end.visible, "pas d'écran de fin")
	_check(low > -0.6, "la caméra tombe sous le sol : %.2f m" % low)
	print("RÉSUMÉ : écran de fin, %d vérification(s), %d échec(s)" % [_checks, _failures])
	quit(1 if _failures > 0 else 0)
