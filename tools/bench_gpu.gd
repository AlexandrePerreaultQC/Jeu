extends SceneTree
## Coût du dessin sur une vraie carte graphique (à lancer sur un PC, pas ici) : temps du
## processeur graphique et du processeur par image, à des points de vue fixes, puis ce que
## chaque famille de décor ou réglage y prend (on l'enlève et on compare).
## godot --rendering-driver opengl3 --disable-vsync --path . \
##     -s tools/bench_gpu.gd -- [--seed=1] [--affichage=normal] [--frames=40] [--bref]
## --bref : seulement les totaux. --regle=model_detail:4,tree_near:60 : d'autres valeurs que celles du profil.

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")

const EYE := 3.0
const SIZE := Vector2i(1920, 1080)
const SETTLE := 4 ## images ignorées après chaque changement

var _view: Node3D
var _camera: Camera3D
var _frames := 40
var _spots: Array[Array] = [] ## [nom, œil, cible]


func _initialize() -> void:
	_run()


func _run() -> void:
	root.mode = Window.MODE_WINDOWED # le projet demande une fenêtre agrandie
	await process_frame # Windows quitte le plein écran à l'image suivante
	await process_frame
	root.size = SIZE
	var seed_value := 1
	var quality := DisplaySettings.DEFAULT
	var brief := false
	var other := {}
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--affichage="):
			quality = DisplaySettings.clean(arg.get_slice("=", 1))
		elif arg.begins_with("--frames="):
			_frames = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--regle="):
			for pair in arg.get_slice("=", 1).split(","):
				other[pair.get_slice(":", 0)] = pair.get_slice(":", 1).to_float()
		elif arg == "--bref":
			brief = true
	var data := IslandGenerator.generate(seed_value)
	_view = IslandView.new()
	_view.display = DisplaySettings.resolve(quality).merged(other, true)
	root.scaling_3d_scale = _view.display.scale
	root.msaa_3d = _view.display.msaa
	root.add_child(_view)
	_view.build(data)
	_camera = Camera3D.new()
	_camera.fov = 70.0
	_camera.far = 3000.0
	root.add_child(_camera)
	_camera.current = true
	await process_frame # la taille et la caméra sont en place
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	_choose(data)
	print("BANC %s, %s, %s, %d x %d" % [RenderingServer.get_video_adapter_name(), OS.get_processor_name(),
			quality, root.size.x, root.size.y])
	var base := await _all(true)
	print("BANC total : %.2f ms de carte graphique, %.2f ms de processeur" % [base.x, base.y])
	if not brief:
		for change: Array in _changes():
			change[1].call(true)
			var without := await _all(false)
			change[1].call(false)
			var again := await _all(false) # la référence, reprise juste après
			print("BANC %-28s %6.2f ms de carte graphique, %6.2f ms de processeur" % [change[0],
					again.x - without.x, again.y - without.y])
	quit()


## Un grand village, la forêt, une plage et la cour du château.
func _choose(data: RefCounted) -> void:
	var town: Dictionary = data.villages[0]
	for v: Dictionary in data.villages:
		if v.tier > town.tier:
			town = v
	_look(data, "bourg", town.pos + Vector2(6, 4), town.pos + Vector2(60, 40))
	_look(data, "vers le château", town.pos + (-town.pos).normalized() * (float(town.radius) + 15.0), Vector2.ZERO)
	@warning_ignore("integer_division")
	var tree: Dictionary = data.trees[data.trees.size() / 2]
	_look(data, "forêt", Vector2(tree.pos.x + 3.0, tree.pos.z), Vector2(tree.pos.x + 60.0, tree.pos.z + 20.0))
	var beach: Vector3 = data.spawns[0]
	_look(data, "plage", Vector2(beach.x, beach.z), Vector2.ZERO)


func _look(data: RefCounted, name: String, from: Vector2, to: Vector2) -> void:
	var y: float = maxf(data.height_at(from.x, from.y), 0.0) + EYE
	_spots.append([name, Vector3(from.x, y, from.y), Vector3(to.x, y, to.y)])


## Moyenne des points de vue : (carte graphique, processeur), en ms.
func _all(say: bool) -> Vector2:
	var sum := Vector2.ZERO
	for spot: Array in _spots:
		_camera.position = spot[1]
		_camera.look_at(spot[2])
		_view.set_viewer(spot[1])
		for k in (60 if say else SETTLE): # la première fois, l'herbe se sème autour
			_view.set_viewer(spot[1])
			await process_frame
		var gpu: Array[float] = []
		var cpu: Array[float] = []
		var rid := root.get_viewport_rid()
		for k in _frames:
			await process_frame
			gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
			cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(rid)
					+ RenderingServer.get_frame_setup_time_cpu())
		gpu.sort()
		cpu.sort()
		@warning_ignore("integer_division")
		var one := Vector2(gpu[_frames / 2], cpu[_frames / 2])
		sum += one / _spots.size()
		if say:
			print("BANC %-16s %6.2f ms de carte graphique, %6.2f ms de processeur, %4d k triangles, %d appels" % [
					spot[0], one.x, one.y,
					int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1000.0),
					int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))])
	return sum


## [nom, fonction(retirer)] : ce qu'on enlève tour à tour.
func _changes() -> Array:
	var msaa := root.msaa_3d
	var scale := root.scaling_3d_scale
	var out := [
		["ombres du soleil", func(off: bool) -> void: _view.sun.shadow_enabled = not off],
		["lissage (msaa)", func(off: bool) -> void:
			root.msaa_3d = Viewport.MSAA_DISABLED if off else msaa],
		["moitié des points", func(off: bool) -> void:
			root.scaling_3d_scale = scale * (0.707 if off else 1.0)],
		["halo (glow)", func(off: bool) -> void:
			_view.environment.glow_enabled = not off and _view.display.screen_effects],
		["relief", _hide([_view.get_node("Relief")])],
		["plantes, rochers, champs", _hide([_view.nature])],
		["eau", _hide([_view.water])],
		["bâtiments", _hide(_view.find_children("Bloc_*", "Node3D", false, false))],
		["menu dessin", _hide(_view.get_children().filter(func(n: Node) -> bool:
			return n is MeshInstance3D or n is MultiMeshInstance3D))],
		["petits objets, herbe rase", _hide([_view._details])],
	]
	if _view.effects != null:
		out.append(["ombre des creux, rayons", _hide([_view.effects])])
	return out


func _hide(nodes: Array) -> Callable:
	return func(off: bool) -> void:
		for node: Node3D in nodes:
			node.visible = not off
