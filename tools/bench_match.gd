extends SceneTree
## Fluidité d'une vraie partie à 50, vue par un joueur au milieu des combats : durée de
## chaque image (calcul seul en --headless, avec le dessin sous xvfb) et parts du serveur.
## Le joueur, immortel et immobile, suit le bot le plus entouré.
## godot --headless --fixed-fps 60 --path . -s tools/bench_match.gd -- \
##     --seed=1 [--seconds=60] [--affichage=leger] [--skip=0] [--sans-fil]
## Avec --fixed-fps les images s'enchaînent sans attendre : « --skip » avance la partie
## d'autant de secondes avant de mesurer. Les durées dépendent de la machine : comparer
## deux versions l'une après l'autre, rien d'autre ne tournant.

const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const FOLLOW_TICKS := 100 ## tics entre deux changements de bot suivi
const CROWD := 40.0       ## rayon où l'on compte les voisins (m)
const SLOW_MS := 16.7     ## au-delà, l'image manque son tour à 60 images/s

var _main: Node
var _seconds := 60.0
var _skip := 0.0


func _initialize() -> void:
	_run()


func _run() -> void:
	var seed_value := 1
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--seconds="):
			_seconds = arg.get_slice("=", 1).to_float()
		elif arg.begins_with("--skip="):
			_skip = arg.get_slice("=", 1).to_float()
	_main = load("res://src/main.tscn").instantiate()
	_main.match_mode = "solo"
	_main.threaded_match = not "--sans-fil" in OS.get_cmdline_user_args()
	_main.warm_views = true
	root.add_child(_main)
	await _loaded()
	var before := Time.get_ticks_msec()
	_main.new_island(seed_value)
	await _loaded()
	print("BANC chargement : %.1f s" % ((Time.get_ticks_msec() - before) / 1000.0))
	var sim: RefCounted = _main.server.sim
	while sim.time < _skip and sim.winner_id == 0:
		sim.fighters[0].hp = 100.0
		_main.server.tick()
	var frames: Array[float] = []
	var ticked: Array[float] = [] # celles où un tic du serveur a eu lieu
	var plain: Array[float] = []
	var tick: int = sim.tick
	var calls := 0.0
	var tris := 0.0
	var seen := 0.0
	var next := 0
	var end: float = sim.time + _seconds
	var last := Time.get_ticks_usec()
	while sim.time < end and sim.winner_id == 0:
		var me: Fighter = sim.fighters[0]
		me.hp = 100.0
		if _main._runner.busy(): # le serveur est au fil de calcul : on n'y touche pas
			pass
		elif sim.tick >= next:
			next = sim.tick + FOLLOW_TICKS
			_follow(sim, me)
			last = Time.get_ticks_usec()
		await process_frame
		var now := Time.get_ticks_usec()
		var ms := (now - last) / 1000.0
		last = now
		frames.append(ms)
		(plain if sim.tick == tick else ticked).append(ms)
		tick = sim.tick
		calls += Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
		tris += Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
		seen += _main.client.fighters.size() + _main.client.creatures.size()
	_report("image", frames)
	_report("image avec tic", ticked)
	_report("image sans tic", plain)
	var n := maxf(frames.size(), 1.0)
	print("BANC %d images, %.0f appels de dessin, %.0f triangles, %.1f corps à l'écran ou proches, %d nœuds" % [
			frames.size(), calls / n, tris / n, seen / n,
			int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT))])
	quit()


func _report(name: String, times: Array[float]) -> void:
	var total := 0.0
	var slow := 0
	for t in times:
		total += t
		slow += int(t > SLOW_MS)
	times.sort()
	var n := times.size()
	if n == 0:
		return
	print("BANC %s : %.2f ms en moyenne, médiane %.2f, 95 %% sous %.2f, 99 %% sous %.2f, pire %.1f ; %.2f %% au-delà de %.1f ms" % [
			name, total / n, times[int(n * 0.5)], times[int(n * 0.95)], times[int(n * 0.99)],
			times[-1], 100.0 * slow / n, SLOW_MS])


## Se place à côté du bot qui a le plus de voisins.
func _follow(sim: RefCounted, me: Fighter) -> void:
	var best: Fighter = null
	var most := -1
	for f: Fighter in sim.fighters:
		if f != me and f.alive:
			var near: int = sim.fighters_near(f.pos, CROWD).size()
			if near > most:
				most = near
				best = f
	if best == null:
		return
	me.pos = best.pos
	_main.player.place(best.pos + Vector3.UP * 0.05, best.pos + Vector3(0, 0, -5))


func _loaded() -> void:
	await process_frame
	while _main._thread != null or _main.player == null:
		await process_frame
	for k in 5:
		await process_frame
