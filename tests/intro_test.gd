extends "res://tests/run_tests.gd"
## La vidéo d'intro (src/intro/) : scénario cohérent, jouée jusqu'au bout, passée d'une touche.
## godot --headless --path . -s tests/intro_test.gd

const Film := preload("res://src/intro/film.gd")
const Intro := preload("res://src/intro/intro.gd")
const Opening := preload("res://src/intro/opening.gd")
const Titles := preload("res://src/intro/titles.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")

const BoatView := preload("res://src/view/boat_view.gd")
const Sounds := preload("res://src/audio/sound_catalog.gd")

const LENGTH := Vector2(30.0, 45.0) ## secondes, demandé par Alexandre
const CAPTIONS := 3
const STEP := 0.25
const LIVELY := 0.3     ## m/s
const STILL_MAX := 0.3  ## secondes

var _problems: Array[String] = []


## _run attend des images : la fin est dite par quit().
func _process(_delta: float) -> bool:
	if not _started:
		_started = true
		_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	_test_script()
	var data := IslandGenerator.generate(Film.ISLAND)
	var display := DisplaySettings.resolve("minimal")
	var intro := Intro.new()
	root.add_child(intro)
	var ends := [0]
	intro.finished.connect(func() -> void: ends[0] += 1)
	intro.play(data, display)
	intro.set_process(false)
	var seen := {}
	for k in ceili(Film.seconds() / STEP) + Film.SHOTS.size() + 1:
		if ends[0] > 0:
			break
		seen[intro._shot] = true
		_expect(intro.stage.camera.position.is_finite(), "caméra perdue au plan %d" % intro._shot)
		intro.advance(STEP)
	_expect(seen.size() == Film.SHOTS.size(), "%d plans joués" % seen.size())
	_expect(ends[0] == 1, "la fin est dite %d fois" % ends[0])
	await _test_skip(intro, ends)
	intro.queue_free()
	await process_frame
	_test_choice()
	await _test_opening()
	for problem in _problems:
		print("ÉCHEC intro : ", problem)
	print("RÉSUMÉ intro_test : %d échec(s), %d erreur(s) de script" % [_problems.size(), _errors.count])
	quit(1 if _problems.size() + _errors.count > 0 else 0)


func _test_script() -> void:
	var total := Film.seconds()
	_expect(total >= LENGTH.x and total <= LENGTH.y, "elle dure %.1f s" % total)
	var captions := 0
	for shot in Film.SHOTS:
		captions += int(shot.has("caption"))
		var tracks: Array = [shot.camera, shot.get("mist", [])]
		for role: Dictionary in shot.get("cast", []):
			tracks.append(role.get("path", []))
			tracks.append(role.get("cues", []))
		for track: Array in tracks:
			for k in track.size() - 1:
				_expect(float(track[k][0]) < float(track[k + 1][0]), "%s : secondes en désordre" % shot.name)
		_test_lively(shot)
		_expect(not shot.has("air") or Sounds.LOOPS.has(shot.air), "%s : ambiance inconnue" % shot.name)
		_expect(not shot.has("floor") or Sounds.STEP_SURFACES.has(shot.floor), "%s : sol inconnu" % shot.name)
		for sound: Array in shot.get("noises", []):
			_expect(Sounds.SOUNDS.has(sound[1]), "%s : bruit inconnu : %s" % [shot.name, sound[1]])
	_expect(captions == CAPTIONS, "%d phrases" % captions)
	var music := AudioStreamOggVorbis.load_from_file(ProjectSettings.globalize_path(Film.MUSIC))
	_expect(music != null, "musique introuvable")
	if music != null:
		_expect(absf(music.get_length() - total) < 1.5, "la musique dure %.1f s, le film %.1f" % [music.get_length(), total])


## Alexandre, 26 décembre : personne ne reste planté. Un mort et un boss qui frappe, si.
func _test_lively(shot: Dictionary) -> void:
	var cast: Array = shot.get("cast", [])
	for k in cast.size():
		var role: Dictionary = cast[k]
		if not role.as in ["fighter", "animal"]:
			continue
		var end: float = shot.seconds
		for strike: Array in shot.get("strikes", []):
			if strike[3] == k and strike[4] == "fall":
				end = minf(end, strike[0])
		var still := 0.0
		var worst := 0.0
		var t: float = role.get("from", 0.0)
		if role.has("aboard"): # à bord, c'est la barque qui avance
			t = float(role.leap) + BoatView.HOP_SECONDS
			_expect(cast[role.aboard[0]].as == "boat", "%s : l'acteur %d n'est pas dans une barque" % [shot.name, k])
			_expect(is_equal_approx(t, float(role.path[0][0])), "%s : l'acteur %d ne court pas dès qu'il touche terre" % [shot.name, k])
			_expect(float(role.leap) >= float(cast[role.aboard[0]].path[-1][0]), "%s : l'acteur %d saute avant l'accostage" % [shot.name, k])
		while t < end:
			var pace: float = (Film.along(role.path, t)[1] as Vector2).length()
			pace += absf(Film.lifted(role, t + 0.05).x - Film.lifted(role, t).x) / 0.05
			still = still + 0.05 if pace < LIVELY else 0.0
			worst = maxf(worst, still)
			t += 0.05
		_expect(worst <= STILL_MAX, "%s : l'acteur %d reste planté %.2f s" % [shot.name, k, worst])


func _test_skip(intro: Intro, ends: Array) -> void:
	for key: Key in Titles.SKIP_KEYS:
		intro._playing = true
		var before: int = ends[0]
		var event := InputEventKey.new()
		event.keycode = key
		event.pressed = true
		root.push_input(event)
		await process_frame
		_expect(ends[0] == before + 1, "%s ne passe pas la vidéo" % OS.get_keycode_string(key))


func _expect(ok: bool, message: String) -> void:
	if not ok:
		_problems.append(message)


func _test_choice() -> void:
	var path := "user://intro_test.json"
	_expect(Opening.enabled(path), "coupée au tout premier lancement")
	Opening.set_enabled(false, path)
	_expect(not Opening.enabled(path), "le choix « non » n'est pas gardé")
	Opening.set_enabled(true, path)
	_expect(Opening.enabled(path), "le choix « oui » n'est pas gardé")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))


## Le film tourné d'avance dure ce que dit le scénario ; il démarre tout de suite et se passe.
func _test_opening() -> void:
	_expect(Film.at(0.0)[0] == Film.SHOTS[0] and Film.at(Film.seconds() + 9.0)[0] == Film.SHOTS[-1], "plan du film mal trouvé")
	var opening := Opening.new()
	var ends := [0]
	opening.finished.connect(func() -> void: ends[0] += 1)
	root.add_child(opening)
	_expect(opening._video.is_playing(), "la vidéo ne démarre pas tout de suite")
	_expect(absf(opening._video.get_stream_length() - Film.seconds()) < 0.2,
			"le film dure %.2f s, le scénario %.2f : relancer tools/filmer_intro.sh" % [opening._video.get_stream_length(), Film.seconds()])
	await process_frame
	var event := InputEventMouseButton.new()
	event.button_index = MOUSE_BUTTON_LEFT
	event.position = root.get_visible_rect().size * 0.5
	event.pressed = true
	root.push_input(event)
	await process_frame
	_expect(ends[0] == 1, "au lancement, un clic la termine %d fois" % ends[0])
	await process_frame
	_expect(root.find_children("*", "CanvasLayer", false, false).is_empty(), "la vidéo reste après coup")
