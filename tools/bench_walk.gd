extends SceneTree
## Marche jusqu'au château dans une vraie partie à 50 et relève les saccades : durée de chaque image, et ce
## qui s'est passé pendant les images lentes (nœuds ajoutés, mémoire de la carte, temps de la carte et du
## processeur). À lancer avec une vraie fenêtre, rien d'autre ne tournant.
## godot --path . -s tools/bench_walk.gd -- [--seed=1] [--passes=2] [--affichage=normal] [--sortie=marche.csv]
##   [--depart=x,z]   sinon le départ tiré par la partie, jamais le même
## La 2e passe refait le même trajet dans la même séance : ce qui ne saccade qu'à la 1re vient d'un premier
## chargement, ce qui revient aux deux vient d'un calcul répété.

const NavGrid := preload("res://src/bots/nav_grid.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")

const SIZE := Vector2i(1920, 1080)
const SPIKE_MS := 25.0   ## une image plus longue que cela (et que 2 fois la médiane habituelle) est une saccade
const ARRIVED := 8.0     ## m du point visé devant la porte
const STUCK_S := 4.0     ## sans avancer : on saute
const LOST_S := 12.0     ## toujours bloqué : on le pose plus loin, et ces images ne comptent pas
const PASS_MAX_S := 600.0
const SETTLE_FRAMES := 30
const HEADER := "passe;t;x;z;ms;avant_ms;dessin_ms;apres_ms;carte_ms;rendu_cpu_ms;tics_physique;tic_serveur;appels;triangles;noeuds;objets;textures_mo;tampons_mo;nettete;ajouts"

var _main: Node
var _pre := 0         ## µs : début et fin du dessin de la dernière image
var _post := 0
var _last := 0        ## µs : fin de l'image précédente
var _tick := -1      ## dernier tic de serveur vu
var _physics := 0
var _added := {}      ## ce qui est entré dans la scène pendant l'image en cours : sorte -> nombre
var _rows: Array[Dictionary] = []
var _fixes: Array[Vector3] = [] ## replacements imposés par le serveur pendant la passe


func _initialize() -> void:
	_run()


func _run() -> void:
	var seed_value := 1
	var passes := 2
	var out := "marche.csv"
	var quality := DisplaySettings.load_choice()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--passes="):
			passes = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--sortie="):
			out = arg.get_slice("=", 1)
		elif arg.begins_with("--affichage="):
			quality = DisplaySettings.clean(arg.get_slice("=", 1))
	await _start_game(seed_value, quality)

	var nav := NavGrid.new()
	nav.setup(_main.data)
	var player: Node3D = _main.player
	var start := player.global_position
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--depart="):
			var spot := arg.get_slice("=", 1).split_floats(",")
			start = Vector3(spot[0], _main.data.surface_at(spot[0], spot[1]), spot[1])
	var from := Vector2(start.x, start.z)
	var target := Vector2.ZERO
	var best := INF
	for gate: Vector2 in _main.data.gate_fronts():
		if from.distance_to(gate) < best:
			best = from.distance_to(gate)
			target = gate
	var field := nav.field_to(target)
	print("BANC départ %s, porte visée %s, %.0f m à vol d'oiseau" % [from.round(), target, best])

	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	node_added.connect(_on_node_added)
	RenderingServer.frame_pre_draw.connect(func() -> void: _pre = Time.get_ticks_usec())
	RenderingServer.frame_post_draw.connect(func() -> void: _post = Time.get_ticks_usec())
	_main.client.position_fixed.connect(func(pos: Vector3) -> void: _fixes.append(pos))
	for k in passes:
		while _main._runner != null and _main._runner.busy():
			await process_frame
		_main.server.sim.fighters[0].pos = start # sinon le serveur refuse le retour au départ
		player.place(start, Vector3(target.x, start.y, target.y))
		for i in SETTLE_FRAMES:
			await process_frame
		_fixes.clear()
		await _walk(k + 1, nav, field, target)
		_report(k + 1)
	_write(out)
	quit()


## Une partie solo à 50, chargée et prête, dans une vraie fenêtre.
func _start_game(seed_value: int, quality: String) -> void:
	root.mode = Window.MODE_WINDOWED
	root.size = SIZE
	_main = load("res://src/main.tscn").instantiate()
	_main.match_mode = "solo"
	_main.threaded_match = true
	_main.warm_views = true
	_main.quality = quality
	root.add_child(_main)
	await _loaded()
	# « --synchro » : comme en jeu ; sinon coupée, pour voir le coût réel des images.
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if "--synchro" in OS.get_cmdline_user_args()
			else DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var before := Time.get_ticks_msec()
	_main.new_island(seed_value)
	await _loaded()
	print("BANC carte graphique : %s, affichage %s, fenêtre %s, écran %.0f Hz, synchro %d" % [RenderingServer.get_video_adapter_name(), quality, root.size, DisplayServer.screen_get_refresh_rate(), DisplayServer.window_get_vsync_mode()])
	print("BANC chargement : %.1f s" % ((Time.get_ticks_msec() - before) / 1000.0))


func _instrument() -> void:
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	node_added.connect(_on_node_added)
	_main.client.position_fixed.connect(func(pos: Vector3) -> void: _fixes.append(pos))
	RenderingServer.frame_pre_draw.connect(func() -> void: _pre = Time.get_ticks_usec())
	RenderingServer.frame_post_draw.connect(func() -> void: _post = Time.get_ticks_usec())


func _walk(number: int, nav: RefCounted, field: PackedInt32Array, target: Vector2) -> void:
	var player: Node3D = _main.player
	player.local_control = false # la marche remplace le clavier
	var clock := 0.0
	var still := 0.0
	var lost := 0
	var skip := 0
	var anchor := player.global_position
	_begin()
	while clock < PASS_MAX_S:
		var at := Vector2(player.global_position.x, player.global_position.z)
		if at.distance_to(target) < ARRIVED:
			break
		var next: Vector2 = nav.follow(field, at)
		var way := (next - at).normalized()
		player._yaw.rotation.y = lerp_angle(player._yaw.rotation.y, atan2(-way.x, -way.y), 0.15)
		player.set_intent(Vector3(way.x, 0.0, way.y), still > STUCK_S, true)
		var ms := await _frame(number, clock, at, skip == 0)
		clock += ms / 1000.0
		skip = maxi(skip - 1, 0)
		still += ms / 1000.0
		if player.global_position.distance_to(anchor) > 2.0:
			anchor = player.global_position
			still = 0.0
		elif still > LOST_S:
			var jump := at + way * 6.0
			player.place(Vector3(jump.x, _main.data.surface_at(jump.x, jump.y), jump.y), Vector3(target.x, 0, target.y))
			lost += 1
			still = 0.0
			skip = 10
	var left := Vector2(player.global_position.x, player.global_position.z).distance_to(target)
	print("BANC passe %d : %s en %.0f s, bloqué et replacé %d fois" % [number,
			"arrivé au château" if left < ARRIVED else "PAS arrivé (%.0f m restants)" % left, clock, lost])


## À appeler juste avant la première image mesurée d'une passe.
func _begin() -> void:
	_tick = -1
	_physics = Engine.get_physics_frames()
	_added.clear()
	_last = Time.get_ticks_usec()


## Attend une image, la mesure (si « keep ») et rend sa durée en ms.
func _frame(number: int, clock: float, at: Vector2, keep := true) -> float:
	await process_frame
	var now := Time.get_ticks_usec()
	var ms := (now - _last) / 1000.0
	# L'image coupée en trois : scripts de l'image, dessin, puis physique et attente.
	var before_draw := (_pre - _last) / 1000.0
	var drawing := (_post - _pre) / 1000.0
	var after_draw := (now - _post) / 1000.0
	_last = now
	var server_tick := _tick
	if not (_main._runner != null and _main._runner.busy()): # au fil de calcul : on n'y touche pas
		var sim: RefCounted = _main.server.sim
		sim.fighters[0].hp = 100.0 # les bots ne doivent pas arrêter la mesure
		server_tick = sim.tick
	var rid := root.get_viewport_rid()
	var steps := Engine.get_physics_frames()
	if keep:
		_rows.append({"passe": number, "t": clock + ms / 1000.0, "x": at.x, "z": at.y, "ms": ms,
				"avant": before_draw, "dessin": drawing, "apres": after_draw,
				"gpu": RenderingServer.viewport_get_measured_render_time_gpu(rid),
				"cpu": RenderingServer.viewport_get_measured_render_time_cpu(rid),
				"tics": steps - _physics, "tic": int(server_tick != _tick),
				"appels": Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
				"triangles": Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),
				"noeuds": Performance.get_monitor(Performance.OBJECT_NODE_COUNT),
				"objets": Performance.get_monitor(Performance.OBJECT_COUNT),
				"textures": Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0,
				"tampons": Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED) / 1048576.0,
				"nettete": root.scaling_3d_scale, "ajouts": _summary()})
	_tick = server_tick
	_physics = steps
	_added.clear()
	return ms


func _on_node_added(node: Node) -> void:
	var script: Script = node.get_script()
	var kind: String = script.resource_path.get_file() if script != null else node.get_class()
	var parent := node.get_parent()
	if script == null and parent != null and parent.get_script() != null:
		kind += " dans " + (parent.get_script() as Script).resource_path.get_file()
	_added[kind] = int(_added.get(kind, 0)) + 1


func _summary() -> String:
	var parts: PackedStringArray = []
	for kind: String in _added:
		parts.append("%d %s" % [_added[kind], kind])
	return ", ".join(parts)


func _report(number: int) -> void:
	var rows := _rows.filter(func(r: Dictionary) -> bool: return r.passe == number)
	if rows.is_empty():
		return
	var times: Array = rows.map(func(r: Dictionary) -> float: return r.ms)
	times.sort()
	var n := times.size()
	var median: float = times[int(n * 0.5)]
	var limit := maxf(SPIKE_MS, median * 2.0)
	var spikes := rows.filter(func(r: Dictionary) -> bool: return r.ms > limit)
	print("BANC passe %d : %d images, médiane %.2f ms, 95 %% sous %.2f, 99 %% sous %.2f, 99,9 %% sous %.2f, pire %.1f" % [
			number, n, median, times[int(n * 0.95)], times[int(n * 0.99)], times[int(n * 0.999)], times[-1]])
	var over := [0, 0, 0]
	for t: float in times:
		over[0] += int(t > 25.0)
		over[1] += int(t > 50.0)
		over[2] += int(t > 100.0)
	print("BANC passe %d : %d images au-delà de 25 ms, %d au-delà de 50, %d au-delà de 100" % [number, over[0], over[1], over[2]])
	print("BANC passe %d : %d replacements imposés par le serveur %s" % [number, _fixes.size(), _fixes.slice(0, 8)])
	spikes.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.ms > b.ms)
	for r: Dictionary in spikes.slice(0, 25):
		print("BANC   %6.1f ms à t=%5.1f (%4.0f, %4.0f) : scripts %.1f, dessin %.1f, physique et attente %.1f (%d tics) ; carte %.1f, rendu %.1f, tic serveur %d | %s" % [
				r.ms, r.t, r.x, r.z, r.avant, r.dessin, r.apres, r.tics, r.gpu, r.cpu, r.tic, r.ajouts])


func _write(path: String) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		print("BANC impossible d'écrire ", path)
		return
	file.store_line(HEADER)
	for r: Dictionary in _rows:
		file.store_line("%d;%.3f;%.1f;%.1f;%.2f;%.2f;%.2f;%.2f;%.2f;%.2f;%d;%d;%d;%d;%d;%d;%.1f;%.1f;%.2f;%s" % [
				r.passe, r.t, r.x, r.z, r.ms, r.avant, r.dessin, r.apres, r.gpu, r.cpu, r.tics, r.tic,
				r.appels, r.triangles, r.noeuds, r.objets, r.textures, r.tampons, r.nettete, r.ajouts])
	print("BANC détail image par image : ", path)


func _loaded() -> void:
	await process_frame
	while _main._thread != null or _main.player == null:
		await process_frame
	while _main._loading.visible: # ce qui se prépare derrière l'écran de chargement n'est pas du jeu
		await process_frame
	for k in 5:
		await process_frame
