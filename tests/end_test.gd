extends SceneTree
## Écran de fin dans la vraie scène : touche d'arme pressée en mourant, clic à côté des
## boutons, caméra qui suit l'allié puis reste au sol quand il tombe à son tour, et
## « Regarder la partie » (qui l'on peut suivre, comment on en change, fin de partie).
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


## Des images, à la cadence de la physique : sans écran elles défilent sinon si vite que
## le serveur n'a pas encore joué un tic.
func _frames(count: int) -> void:
	for k in count:
		await physics_frame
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
	sim._hits.append({"to": sim.fighters[id - 1], "by": 5, "damage": 1.0e9, "cause": "sword",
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
	await _test_watch_solo()
	await _test_watch_duo()
	print("RÉSUMÉ : écran de fin, %d vérification(s), %d échec(s)" % [_checks, _failures])
	quit(1 if _failures > 0 else 0)


## Des combattants qui ne meurent pas seuls pendant qu'on les regarde.
func _sturdy(sim: RefCounted) -> void:
	for f: RefCounted in sim.fighters:
		if f.id > 2:
			f.hp = 1.0e6


func _watched() -> int:
	return _main.client.watch.get("id", 0)


func _test_watch_solo() -> void:
	var sim: RefCounted = await _start("solo")
	_sturdy(sim)
	# Un vivant ne peut obtenir la vue de personne.
	for step in [0, 1, -1]:
		_main.client.request_watch(step)
	await _frames(10)
	_check(_watched() == 0 and _main.server._viewpoint(sim.fighters[0]) == sim.fighters[0].pos,
			"vivant : vue d'un autre accordée")
	sim.fighters[4].hp = 1.0e6
	_kill(sim, 1)
	await _frames(10)
	var hud: CanvasLayer = _main._hud
	_check(hud._end.visible and hud._watch_button.visible and _watched() == 0,
			"mort : pas de bouton « Regarder la partie », ou suivi sans demande")
	_press(KEY_V)
	await _frames(10)
	_check(_watched() == 0, "V pris en compte dès la mort")
	await create_timer(Hud.END_DELAY + 0.2).timeout
	# Immobile (ni pas ni roulade) : la caméra ne court pas après une cible en mouvement.
	sim.fighters[4].pace = 0.0
	sim.fighters[4].stamina = 0.0
	_press(KEY_V)
	await _frames(20)
	_check(_watched() == 5 and hud._spectate.visible and not hud._end.visible,
			"V : on ne suit pas son tueur (%d)" % _watched())
	_check(hud._spectate._title.text == "Vous regardez : Combattant 5", hud._spectate._title.text)
	var at: Vector3 = _main.player.global_position
	_check(at.distance_to(sim.fighters[4].pos) < 1.0, "la caméra n'est pas sur le combattant suivi")
	_press(KEY_RIGHT)
	await _frames(10)
	_check(_watched() == 6, "suivant : %d" % _watched())
	_press(KEY_LEFT)
	await _frames(10)
	_check(_watched() == 5, "précédent : %d" % _watched())
	# Celui qu'on regarde tombe : on passe à son tueur.
	sim.fighters[6].hp = 1.0e6
	sim._hits.append({"to": sim.fighters[4], "by": 7, "damage": 1.0e9, "cause": "sword",
			"from": Vector2.RIGHT, "head": false})
	sim._resolve({5: 1.0})
	sim._hits.clear()
	sim._damage.clear()
	await _frames(10)
	_check(_watched() == 7, "tueur du suivi non repris : %d" % _watched())
	_press(KEY_V)
	await _frames(5)
	_check(hud._end.visible and not hud._spectate.visible, "V : pas de retour aux résultats")
	_press(KEY_V)
	await _frames(5)
	_check(not hud._end.visible and hud._spectate.visible, "V : pas de retour à la partie")
	# Fin de partie : l'écran de fin revient, avec le gagnant.
	for f: RefCounted in sim.fighters:
		f.alive = f.id == 7
	sim.alive_count = 1
	await _frames(20)
	_check(hud._end.visible and hud._end_detail.text.contains("Gagnant : combattant 7"),
			"fin de partie : %s" % hud._end_detail.text)
	_check(not hud._watch_button.visible, "bouton « Regarder » après la fin")
	_check(hud._end_stats._panel.visible and hud._end_stats._values.kills.text == "0",
			"écran de fin sans statistiques")
	_check(hud._end_stats._records.text.contains("parties jouées"), "records absents")
	_check(not _main._keep_saves, "un test écrirait les records du joueur")
	_check(_main._next.pending(), "pas de partie préparée pendant l'écran de fin")
	var old: RefCounted = _main.server
	_press(KEY_R)
	await _frames(3)
	_check(_main._thread != null and not _main._next.pending(), "R après la partie sans effet")
	await _loaded()
	_check(_main.server != old and _main.server.sim.tick < 100 and _main.server.sim.winner_id == 0,
			"la partie préparée n'est pas neuve")
	await _test_next_mode()


func _test_watch_duo() -> void:
	var sim: RefCounted = await _start("duo")
	_sturdy(sim)
	sim.fighters[1].hp = 1.0e6
	_kill(sim, 1)
	await _frames(20)
	_check(_watched() == 2, "duo : l'allié n'est pas suivi d'office")
	for step in [0, 1, 1, -1]:
		_main.client.request_watch(step)
		await _frames(3)
		_check(_watched() == 2, "duo, allié debout : vue d'un adversaire (%d)" % _watched())
	_kill(sim, 2)
	await _frames(20)
	_check(_watched() == 0 and _main._hud._end.visible, "duo éliminé : suivi sans demande")
	await create_timer(Hud.END_DELAY + 0.2).timeout
	_press(KEY_V)
	await _frames(20)
	_check(_watched() > 2 and not _main._hud._end.visible, "duo éliminé : pas de vue de la partie")


## Partie préparée en solo, puis Duo choisi à l'écran de fin : même île, partie refaite.
func _test_next_mode() -> void:
	_main._next.prepare(["solo", _main.crown_memory],
			_main._generate.bind(7, 3, "solo", _main.crown_memory))
	_main._on_mode_chosen("duo")
	await _loaded()
	_check(_main.data.seed_value == 7 and _main.server.sim.mode == "duo",
			"changement de mode : île %d, mode %s" % [_main.data.seed_value, _main.server.sim.mode])
