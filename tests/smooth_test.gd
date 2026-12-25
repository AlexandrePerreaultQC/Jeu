extends SceneTree
## Fluidité à 144 images par seconde : mon corps, et la caméra avec lui, avancent à chaque
## image et non à chaque pas de physique (60 par seconde).
## godot --headless --fixed-fps 144 --path . -s tests/smooth_test.gd

const ErrorCounter := preload("res://tests/error_counter.gd")
const Player := preload("res://src/player/player.gd")
const Smooth := preload("res://src/view/smooth.gd")

var _errors := ErrorCounter.new()
var _failures := 0


func _initialize() -> void:
	OS.add_logger(_errors)
	_run()


func _run() -> void:
	await process_frame
	physics_interpolation = true
	var world := Node3D.new()
	world.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	root.add_child(world)
	var floor_body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(400, 2, 400)
	shape.shape = box
	shape.position.y = -1.0
	floor_body.add_child(shape)
	world.add_child(floor_body)
	var player := Player.new()
	world.add_child(player)
	player.local_control = false
	player.place(Vector3(0, 0.05, 0), Vector3(0, 0, -10))
	for k in 60:
		player.set_intent(Vector3(0, 0, -1), false, true)
		await process_frame
	var camera: Camera3D = player._camera
	var steps: Array[float] = []
	var last := camera.get_global_transform_interpolated().origin
	for k in 144:
		player.set_intent(Vector3(0, 0, -1), false, true)
		await process_frame
		var at := camera.get_global_transform_interpolated().origin
		steps.append(last.distance_to(at))
		last = at
	var mean := 0.0
	for s in steps:
		mean += s / steps.size()
	var still := steps.filter(func(s: float) -> bool: return s < mean * 0.5).size()
	_check(mean > 0.03, "le joueur n'avance pas (%.3f m par image)" % mean)
	_check(still <= 3, "%d images sur %d sans avancer : saccades" % [still, steps.size()])
	_check(steps.max() < mean * 1.7, "à-coup de %.3f m pour %.3f en moyenne" % [steps.max(), mean])
	# Une rotation adoucie fait le même chemin par seconde à 60 et à 144 images.
	var slow := 1.0
	var fast := 1.0
	for k in 60:
		slow *= 1.0 - Smooth.share(0.25, 1.0 / 60.0)
	for k in 144:
		fast *= 1.0 - Smooth.share(0.25, 1.0 / 144.0)
	_check(absf(slow - fast) < 0.001, "rotation différente selon la cadence")
	var failed := _failures > 0 or _errors.count > 0
	print("RÉSUMÉ fluidité : %s (%.3f m par image, %d arrêt(s), %d échec(s), %d erreur(s))" % [
			"ÉCHEC" if failed else "OK", mean, still, _failures, _errors.count])
	OS.remove_logger(_errors)
	quit(1 if failed else 0)


func _check(ok: bool, what: String) -> void:
	if not ok:
		_failures += 1
		print("ÉCHEC : " + what)
