extends SceneTree
## Images de l'entraînement : écran de départ au premier lancement, quelques leçons, fin.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --path . -s tools/capture_training.gd -- --seed=2 --out=captures
## Pour 1920×1080 : la même chose avec cette taille et --suffix=_1080.
## Avec --tutoriel : seulement l'écran de départ, la carte et la fin du tutoriel.
## Avec --mannequin : seulement l'homme de paille, vu par le joueur puis de près (--mannequin=arc,face… : ces vues de DUMMY_VIEWS).

const Lessons := preload("res://src/training/lessons.gd")
const Course := preload("res://src/training/course.gd")

## L'homme de paille : leçon, d'où le joueur le regarde (droite, devant), puis, pour une vue de près, la caméra dans le
## repère du mannequin (m) et le champ (degrés) ; frames : images à attendre.
const DUMMY_VIEWS := {
	"arc": {"lesson": "bow", "at": Vector2(0, -2.5), "frames": 12},
	"garde": {"lesson": "guard", "at": Vector2(0, -6.2), "frames": 30},
	"face": {"lesson": "bow", "at": Vector2(2.5, 1.5), "eye": Vector3(0.5, 1.45, -3.0), "fov": 45.0, "frames": 12},
	"dos": {"lesson": "bow", "at": Vector2(2.5, 1.5), "eye": Vector3(-1.4, 1.6, 2.7), "fov": 45.0, "frames": 12},
	"buste": {"lesson": "bow", "at": Vector2(2.5, 1.5), "eye": Vector3(0.7, 1.6, -1.3), "look": 1.45, "fov": 45.0, "frames": 12},
	"combat": {"lesson": "guard", "at": Vector2(0, -6.0), "eye": Vector3(-3.0, 1.5, -1.6), "fov": 45.0, "frames": 12},
	"loin": {"lesson": "bow", "at": Vector2(2.5, 1.5), "eye": Vector3(4.0, 2.5, -24.0), "fov": 25.0, "frames": 12},
}

var _out := "captures"
var _suffix := ""
var _seed := 2
var _main: Node
var _tutorial := false
var _dummy := false
var _views := PackedStringArray()


func _initialize() -> void:
	_run()


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--suffix="):
			_suffix = arg.get_slice("=", 1)
		elif arg == "--tutoriel":
			_tutorial = true
		elif arg.begins_with("--mannequin"):
			_dummy = true
			_views = arg.get_slice("=", 1).split(",") if "=" in arg else PackedStringArray(DUMMY_VIEWS.keys())
		elif arg.begins_with("--seed="):
			_seed = arg.get_slice("=", 1).to_int()
	DirAccess.make_dir_recursive_absolute(_out)
	_main = load("res://src/main.tscn").instantiate()
	_main.ask_mode = true
	_main.first_time = true # rien n'est écrit sur le disque
	root.add_child(_main)
	await _shot("entrainement_depart", 20)
	_main._menu.queue_free()
	_main._menu = null
	_main.training = true
	if _tutorial:
		_main.course_key = Lessons.QUICK
	_main.new_island(_seed)
	await _loaded()
	if _tutorial:
		await _tutorial_shots()
		return

	if _dummy:
		await _dummy_shots()
		return

	# Première leçon : depuis le départ, vers le repère.
	await _shot("entrainement_bouger", 90)
	await _lesson("guard", Vector2(0, -6.5), Vector2(0, -4))
	await _shot("entrainement_garde", 100)
	await _lesson("chest", Vector2(0, -10), Vector2(0, 10))
	await _shot("entrainement_coffre", 60)
	await _lesson("trade", Vector2(-2, -4.0), Vector2(-3, -2))
	await create_timer(0.5).timeout
	_press(KEY_T)
	await _shot("entrainement_marchand", 40)
	await _lesson("escape", Vector2(0, -0.5), Vector2(0, 6))
	await create_timer(0.5).timeout
	_main.client.send_action("pickup", _course()._loot)
	await _shot("entrainement_garde_seme", 40)
	# Réussite : le signe à l'écran.
	await _lesson("swap", Vector2(0, -10), Vector2(0, 0))
	_press(KEY_2)
	await create_timer(0.6).timeout
	_press(KEY_1)
	while not _course().succeeded():
		await process_frame
	await _shot("entrainement_reussi", 2)
	while not _course().finished:
		_press(KEY_N)
		await process_frame
		await process_frame
	await create_timer(1.3).timeout
	await _shot("entrainement_fin", 20)
	quit()


func _tutorial_shots() -> void:
	await _shot("tutoriel_bouger", 60)
	while _course().lesson().key != "goal":
		_press(KEY_N)
		await process_frame
		await process_frame
	await _shot("tutoriel_but", 40)
	_press(KEY_N)
	await create_timer(1.3).timeout
	await _shot("tutoriel_fin", 20)
	quit()


func _dummy_shots() -> void:
	var camera := Camera3D.new()
	root.add_child(camera)
	for key in _views:
		var spec: Dictionary = DUMMY_VIEWS[key]
		var target: Vector2 = Lessons.LESSONS.filter(func(l: Dictionary) -> bool: return l.key == spec.lesson)[0].dummy.at
		await _lesson(spec.lesson, spec.at, target)
		camera.current = false
		for k: int in spec.frames:
			await process_frame
		if spec.has("eye"):
			var dummy: Node3D = _main._match_view._fighters[Course.DUMMY]
			camera.fov = spec.fov
			camera.look_at_from_position(dummy.global_transform * (spec.eye as Vector3), dummy.global_position + Vector3.UP * float(spec.get("look", 1.0)))
			camera.current = true
		root.canvas_cull_mask = 0 if spec.has("eye") else 0xffffffff # de près, sans l'écran de jeu
		await _shot("mannequin_" + key, 6)
	quit()


func _course() -> RefCounted:
	return _main.server.sim.course


## Va à la leçon, pose le joueur et le tourne vers un point du terrain (droite, devant).
func _lesson(key: String, at: Vector2, toward: Vector2) -> void:
	var sim: RefCounted = _main.server.sim
	for k in Lessons.LESSONS.size():
		if Lessons.LESSONS[k].key == key:
			_course().begin(sim, k)
	var from: Vector3 = _course()._ground(sim, at)
	var to: Vector3 = _course()._ground(sim, toward)
	if key == "chest":
		to = sim.chests.list[sim.arena.chest].pos
	sim.fighters[0].pos = from
	sim._budget.clear()
	_main.player.place(from, to)
	await process_frame


func _loaded() -> void:
	await process_frame
	while _main._thread != null or _main.player == null:
		await process_frame
	for k in 5:
		await process_frame


func _press(key: Key) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = key
		event.physical_keycode = key
		event.pressed = pressed
		Input.parse_input_event(event)


func _shot(shot: String, frames: int) -> void:
	for k in frames:
		await process_frame
	root.get_texture().get_image().save_png("%s/%s%s.png" % [_out, shot, _suffix])
	print("Image : ", shot, _suffix)
