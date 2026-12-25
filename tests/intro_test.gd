extends "res://tests/run_tests.gd"
## La vidéo d'intro (src/intro/) : scénario cohérent, jouée jusqu'au bout, passée d'une touche.
## godot --headless --path . -s tests/intro_test.gd

const Film := preload("res://src/intro/film.gd")
const Intro := preload("res://src/intro/intro.gd")
const Tunes := preload("res://src/audio/tunes.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")

const LENGTH := Vector2(30.0, 45.0) ## secondes, demandé par Alexandre
const CAPTIONS := 3
const STEP := 0.25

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
	_expect(captions == CAPTIONS, "%d phrases" % captions)
	var tune := -1
	for k in Tunes.TUNES.size():
		if Tunes.TUNES[k].name == Film.TUNE:
			tune = k
	_expect(tune >= 0, "air introuvable")
	if tune >= 0:
		_expect(absf(Tunes.seconds(tune) - total) < 1.5, "l'air dure %.1f s, le film %.1f" % [Tunes.seconds(tune), total])


func _test_skip(intro: Intro, ends: Array) -> void:
	for key: Key in Intro.SKIP_KEYS:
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
