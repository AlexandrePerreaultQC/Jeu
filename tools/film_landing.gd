extends "res://tools/capture_landing.gd"
## L'arrivée en barque, image par image, et ce qui y clignote : un point qui saute puis revient aussitôt.
##   xvfb-run -a godot --rendering-driver opengl3 --resolution 960x540 --fixed-fps 30 --path . \
##       -s tools/film_landing.gd -- --seed=1 --plage=2 --de=0 --a=7.5 --out=DOSSIER [--sans-images]

const FPS := 30.0
const JUMP := 0.10 ## écart de clarté (0 à 1) à partir duquel un point a sauté

var _beach := 2
var _from := 0.0
var _to := LandingRules.SAIL_SECONDS
var _save := true
var _near := 0.0 ## --proche=0.05 : un autre plan proche que celui du jeu


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--plage="):
			_beach = int(arg.get_slice("=", 1))
		elif arg.begins_with("--de="):
			_from = float(arg.get_slice("=", 1))
		elif arg.begins_with("--a="):
			_to = float(arg.get_slice("=", 1))
		elif arg.begins_with("--proche="):
			_near = float(arg.get_slice("=", 1))
		elif arg == "--sans-images":
			_save = false
	super()


func _run() -> void:
	_main = load("res://src/main.tscn").instantiate()
	_main.beach_choice = true
	_main.match_mode = "trio"
	root.add_child(_main)
	while _main.player == null or _main.client == null:
		await process_frame
	RenderingServer.render_loop_enabled = false # rien à dessiner avant la traversée
	_main.client.send_beach(_beach)
	while _main.server.landing.phase == 0 or _main._landing_view._me == null:
		await process_frame
	var view: Node3D = _main._landing_view
	var spot: Vector3 = _main.client.landing.spot
	if _near > 0.0:
		view.camera.near = _near
	paused = true
	for layer: Node in _main.find_children("*", "CanvasLayer", true, false):
		layer.visible = false
	for k in 20:
		view._play(spot, _from, 1.0 / FPS)
	RenderingServer.render_loop_enabled = true
	print("carte : ", RenderingServer.get_video_adapter_name(), " ; plage ", _beach, " en ", spot)
	var last: Array[PackedByteArray] = []
	for k in int((_to - _from) * FPS):
		view._play(spot, _from + k / FPS, 1.0 / FPS)
		await process_frame
		await RenderingServer.frame_post_draw
		var image := root.get_texture().get_image()
		if _save:
			image.save_png(_out.path_join("f%03d.png" % k))
		image.convert(Image.FORMAT_L8)
		last.append(image.get_data())
		if last.size() > 3:
			last.pop_front()
		if last.size() == 3:
			print("%.2f s : %.2f %% clignotent, clarté %.1f" % [_from + k / FPS, _blink(last), _mean(last[2])])
	quit()


static func _blink(last: Array[PackedByteArray]) -> float:
	var jump := int(JUMP * 255.0)
	var count := 0
	for i in range(0, last[0].size(), 3):
		var there := last[1][i] - last[0][i]
		if absi(there) > jump and signi(there) != signi(last[2][i] - last[1][i]) and absi(last[2][i] - last[1][i]) > jump:
			count += 1
	return 300.0 * count / last[0].size()


static func _mean(bytes: PackedByteArray) -> float:
	var sum := 0
	for i in range(0, bytes.size(), 7):
		sum += bytes[i]
	return 7.0 * sum / bytes.size()
