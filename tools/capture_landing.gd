extends SceneTree
## Images de l'arrivée en barque.
## xvfb-run -a godot --rendering-driver opengl3 --path . -s tools/capture_landing.gd -- --seed=1 --out=captures
## --blasons=tour,soleil,aucun : à la place, la barque aux armes de ces joueurs (Cosmetics.CRESTS), sous plusieurs angles (VIEWS).

const Cosmetics := preload("res://src/game/cosmetics.gd")
const LandingRules := preload("res://src/game/landing_rules.gd")

## Nom -> secondes après le départ, œil et point visé dans le repère de la barque (sans eux, la caméra du jeu), angle.
## of « ship » : dans le repère du navire qui attend au large. --vues=jeu,navire : seulement celles-là.
const VIEWS := {
	"jeu": {"t": 2.2},
	"flanc": {"t": 1.4, "eye": Vector3(-6.4, 2.9, -4.2), "aim": Vector3(-0.1, 1.75, -0.35), "fov": 48.0},
	"poupe": {"t": 1.4, "eye": Vector3(-2.3, 2.3, 6.6), "aim": Vector3(0.0, 1.9, 0.2), "fov": 46.0},
	"dossier": {"t": 1.4, "eye": Vector3(-0.75, 1.75, 0.2), "aim": Vector3(0.0, 0.95, 2.4), "fov": 60.0, "alone": true},
	"fanion": {"t": 1.4, "eye": Vector3(-2.6, 4.9, -1.2), "aim": Vector3(0.0, 4.1, -0.75), "fov": 40.0},
	"sable": {"t": LandingRules.SAIL_SECONDS - 3.4, "eye": Vector3(-5.6, 2.2, -6.2), "aim": Vector3(0.0, 1.6, -0.5), "fov": 50.0},
	"navire": {"t": 1.4, "of": "ship", "eye": Vector3(-24.0, 5.0, -24.0), "aim": Vector3(0.0, 6.0, 0.0), "fov": 45.0},
}

var _main: Node
var _out := "captures"
var _crests := PackedStringArray()
var _views := PackedStringArray(VIEWS.keys())


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.substr(6)
		elif arg.begins_with("--blasons="):
			_crests = arg.get_slice("=", 1).split(",")
		elif arg.begins_with("--vues="):
			_views = arg.get_slice("=", 1).split(",")
	DirAccess.make_dir_recursive_absolute(_out)
	_run.call_deferred()


func _wait(seconds: float) -> void:
	var end := Time.get_ticks_msec() + int(seconds * 1000.0)
	while Time.get_ticks_msec() < end:
		await process_frame


func _shot(name: String) -> void:
	await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(_out.path_join(name + ".png"))
	print("image : " + name)


func _run() -> void:
	_main = load("res://src/main.tscn").instantiate()
	_main.beach_choice = true
	_main.match_mode = "trio"
	root.add_child(_main)
	while _main.player == null or _main.client == null:
		await process_frame
	# Rien à dessiner tant que la barque n'est pas là : le rendu logiciel ralentirait l'attente.
	RenderingServer.render_loop_enabled = _crests.is_empty()
	await _wait(1.0)
	if _crests.is_empty():
		await _shot("plage_0_vide")
	var landing: RefCounted = _main.server.landing
	_main.client.send_beach(2)
	while landing.left > 18.0: # le rendu logiciel fait avancer lentement
		await process_frame
	await _wait(1.0)
	if _crests.is_empty():
		await _shot("plage_1_choix")
	while landing.phase == 0:
		await process_frame
	if not _crests.is_empty():
		await _arms()
		quit()
		return
	await _wait(2.0)
	await _shot("plage_2_barque")
	_main.client.send_skip()
	await _wait(2.0)
	await _shot("plage_3_debarque")
	quit()


## La traversée du jeu, arrêtée aux mêmes instants pour chaque blason.
func _arms() -> void:
	await _wait(1.0)
	var view: Node3D = _main._landing_view
	var spot: Vector3 = _main.client.landing.spot
	paused = true # la partie s'arrête là : rien ne remontre l'affichage de jeu
	for layer: Node in _main.find_children("*", "CanvasLayer", true, false):
		layer.visible = false
	for crest in _crests:
		var look := Cosmetics.decode(_main.client.my_look)
		look.crest = crest
		_main.client.my_look = Cosmetics.encode(look)
		view.boat.wear(crest)
		view.offing.ship.wear(crest)
		if view._me != null:
			view._me.free()
			view._ferryman.free()
			view._me = null
		for name in _views:
			var shot: Dictionary = VIEWS[name]
			for k in 12: # le temps que les corps prennent leur pose
				view._play(spot, shot.t, 0.05)
			for who: Node3D in [view._me, view._ferryman]:
				who.visible = not shot.has("alone")
			if shot.has("eye"):
				var seen: Node3D = view.offing.ship if shot.get("of", "") == "ship" else view.boat
				var eye: Vector3 = seen.to_global(shot.eye)
				var ground: float = view._data.height_at(eye.x, eye.z)
				view.camera.look_at_from_position(Vector3(eye.x, maxf(eye.y, ground + 0.8), eye.z), seen.to_global(shot.aim), Vector3.UP)
			var wide: float = view.camera.fov
			view.camera.fov = shot.get("fov", wide)
			for k in 4:
				await process_frame
			RenderingServer.render_loop_enabled = true
			for k in 3:
				await process_frame
			await _shot("barque_%s_%s" % [crest, name])
			RenderingServer.render_loop_enabled = false
			view.camera.fov = wide
