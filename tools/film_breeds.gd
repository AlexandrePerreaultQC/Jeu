extends "res://tools/capture_breeds_world.gd"
## Film muet des races dans une vraie partie : les bêtes marchent, courent et frappent avec les
## gestes du jeu. Une suite d'images par plan, à assembler avec ffmpeg.
## xvfb-run -a -s "-screen 0 960x540x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 960x540 --fixed-fps 24 --path . -s tools/film_breeds.gd -- --out=film [--only=galop]
## Pour juger un plan en une minute : --pas=8, une image sur huit.
## ffmpeg -framerate 24 -i film/galop_%04d.jpg -c:v libx264 -pix_fmt yuv420p galop.mp4

const Rules := preload("res://src/game/rules.gd")
const Riding := preload("res://src/game/riding.gd")

const RATE := 24 ## images par seconde, comme --fixed-fps
const LENS := 48.0 ## champ de la caméra (degrés)
const RUN_UP := 1.0 ## les acteurs sont lancés avant la première image (s)
const LANE := 9.0 ## largeur sans arbre ni buisson, des bêtes à la caméra (m)
const SLOPE := 0.10 ## pente la plus forte le long du trajet
## Les plans. hour : heure ; seconds : durée ; place : un pré, de la côte (0) au centre (1), un par
##          plan, sinon les traces du précédent s'y voient ; cave : une grotte qui abrite cette bête.
##   cast : acteurs, [bête, rang de sa race, à droite (m), devant (m), vitesse (m/s)] ; les montures
##          ont leur cavalier
##   blows : [instant (s), acteur, arme]
##   eye et aim : place et visée de la caméra au début puis à la fin, [à droite, hauteur, devant], dans
##          un repère qui avance avec le premier acteur
const SHOTS := {
	"galop": {"place": 0.5, "hour": 9.5, "seconds": 3.6,
			"cast": [["pony", 0, 2.6, -2.3, 8.6], ["horse", 0, 0.9, -1.0, 8.7], ["pony", 1, -1.0, 1.1, 8.6], ["horse", 1, -2.8, 2.2, 8.5]],
			"eye": [Vector3(6.6, 1.2, 4.6), Vector3(4.6, 1.5, 7.2)], "aim": [Vector3(0.0, 1.3, 0.0), Vector3(-0.2, 1.4, 0.0)]},
	"charge": {"place": 0.6, "hour": 10.0, "seconds": 3.6,
			"cast": [["courser", 0, 2.7, -3.1, 10.2], ["warhorse", 1, 0.9, -1.0, 10.1], ["courser", 1, -0.6, 1.4, 10.2], ["warhorse", 0, -2.2, 3.8, 10.1]],
			"eye": [Vector3(7.6, 1.2, 4.8), Vector3(5.8, 1.5, 8.0)], "aim": [Vector3(0.0, 1.4, 0.9), Vector3(-0.2, 1.5, 0.9)]},
	"loups": {"place": 0.3, "hour": 23.0, "seconds": 3.4,
			"cast": [["wolf", 1, 0.2, 0.0, 6.4], ["wolf", 1, -1.6, -1.4, 6.3], ["wolf", 1, 1.7, -2.0, 6.5]],
			"blows": [[2.5, 0, "fangs"]],
			"eye": [Vector3(1.6, 0.85, 3.6), Vector3(-1.1, 0.7, 2.8)], "aim": [Vector3(0.0, 0.62, -0.6), Vector3(0.1, 0.65, -0.2)]},
	"cerfs": {"place": 0.2, "hour": 8.0, "seconds": 3.0,
			"cast": [["deer", 0, 0.0, -1.1, 8.2], ["deer", 0, -2.2, 1.5, 8.3]],
			"eye": [Vector3(4.8, 1.1, 2.0), Vector3(4.2, 1.4, 3.4)], "aim": [Vector3(-0.8, 1.05, 0.1), Vector3(-0.8, 1.1, 0.1)]},
	"ours": {"place": 0.7, "hour": 20.4, "seconds": 3.6,
			"cast": [["bear", 1, 0.0, 0.0, 1.5]], "blows": [[2.0, 0, "claws"]],
			"eye": [Vector3(-3.9, 2.0, 1.8), Vector3(-2.4, 1.7, 3.9)], "aim": [Vector3(0.0, 1.0, 0.0), Vector3(0.0, 1.0, 0.2)]},
	"chauves": {"cave": "bat", "seconds": 3.0,
			"cast": [["bat", 1, 0.0, 0.0, 1.8], ["bat", 1, -1.5, -0.9, 1.7], ["bat", 1, 1.4, -1.4, 1.6]],
			"blows": [[2.0, 0, "fangs"]],
			"eye": [Vector3(0.8, 1.6, 3.2), Vector3(-0.5, 1.5, 2.6)], "aim": [Vector3(0.0, 1.55, 0.0), Vector3(0.0, 1.55, 0.0)]},
	"mere": {"cave": "spider", "seconds": 3.6,
			"cast": [["brood_spider", 2, 0.0, 0.0, 1.2]], "blows": [[2.2, 0, "fangs"]],
			"eye": [Vector3(3.8, 1.7, 3.8), Vector3(1.6, 1.45, 4.9)], "aim": [Vector3(0.0, 0.7, 0.0), Vector3(0.0, 0.7, 0.2)]},
}

var _step := 1 ## une image gardée sur tant


## À la place du cerveau des bêtes : à chaque tic, il dit seulement où aller.
class _Cast extends CreatureDirector:
	var steer: Callable
	func update() -> void:
		steer.call()


func _tour() -> void:
	await _shoot(SHOTS)


## Tourne ces plans (tools/film_folk.gd a les siens).
func _shoot(shots: Dictionary) -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--pas="):
			_step = maxi(arg.get_slice("=", 1).to_int(), 1)
	_main._hud.offset.x = 1e4
	_main.player.visible = false
	for shot: String in shots:
		if _wanted(shot):
			await _film(shot, shots[shot])


func _film(shot: String, plan: Dictionary) -> void:
	var lead: Array = plan.cast[0]
	var length := float(lead[4]) * (float(plan.seconds) + RUN_UP)
	var path := _hall(plan.cave) if plan.has("cave") else _lane(_flat(plan.place), length)
	var ahead: Vector3 = path[1]
	var side := ahead.cross(Vector3.UP)
	var from: Vector3 = path[0] - ahead * length * 0.5
	var actors: Array[RefCounted] = []
	for k in (plan.cast as Array).size():
		var line: Array = plan.cast[k]
		var c := _new(line[0], line[1], from + side * float(line[2]) + ahead * float(line[3]))
		c.heading = atan2(-ahead.x, -ahead.z)
		c.pace = float(line[4]) / Rules.WALK_SPEED
		if c.stats.has("ride"):
			_mount(k, c)
		actors.append(c)
	var going := [false]
	var cast: RefCounted = _Cast.new() # avec « := », Godot refuse que film_folk.gd étende ce script
	cast.steer = func() -> void:
		for k in actors.size():
			var c := actors[k]
			var mover: RefCounted = _sim.fighters[c.rider - 1] if c.rider > 0 else c
			var full: float = Riding.stats(c.kind).run if c.rider > 0 else plan.cast[k][4]
			mover.intent.move_dir = ahead * (float(plan.cast[k][4]) / full if going[0] else 0.0)
			mover.intent.aim = ahead
			mover.intent.run = c.rider > 0
	_main.server.creatures = cast
	_put(from + ahead * length * 0.5 + side * (3.0 if plan.has("cave") else 14.0), ahead)
	var state := CLEAR.duplicate()
	state.hour = plan.get("hour", 11.0)
	state.night = Weather.night_at_hour(state.hour)
	_main._ambience.freeze(state)
	var camera := Camera3D.new()
	camera.far = 4000.0
	camera.fov = LENS
	_main._view.add_child(camera)
	camera.make_current()
	# La caméra accompagne le premier acteur, là où l'image le montre.
	var follow := func(part: float) -> void:
		var shown: Dictionary = _main._match_view._creatures._views
		var at: Vector3 = shown[actors[0].id].position if shown.has(actors[0].id) else actors[0].pos
		var origin := at - side * float(lead[2]) - ahead * float(lead[3])
		var spots: Array[Vector3] = []
		for line: Array in [plan.eye, plan.aim]:
			var p: Vector3 = (line[0] as Vector3).lerp(line[1], part)
			spots.append(_ground(origin + side * p.x + ahead * p.z) + Vector3.UP * p.y)
		camera.look_at_from_position(spots[0], spots[1])
	follow.call(0.0)
	await _frames(60) # la pénombre d'une grotte s'installe
	going[0] = true
	for k in int(RUN_UP * RATE):
		follow.call(0.0)
		await _frames(1)
	var blows: Array = plan.get("blows", []).duplicate()
	var count := int(float(plan.seconds) * RATE)
	for k in count:
		follow.call(smoothstep(0.0, 1.0, float(k) / count))
		while not blows.is_empty() and k >= float(blows[0][0]) * RATE:
			var blow: Array = blows.pop_front()
			_main._match_view._creatures._tell(actors[blow[1]].id, "play_attack", [blow[2]])
		_me.hp = 100.0
		RenderingServer.render_loop_enabled = k % _step == 0
		if k % _step > 0:
			await process_frame
			continue
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_jpg("%s/%s_%04d.jpg" % [_out, shot, k], 0.94)
	RenderingServer.render_loop_enabled = false
	print("plan ", shot, " : ", count, " images")
	camera.queue_free()
	going[0] = false
	for c in actors:
		if c.rider > 0:
			_sim.fighters[c.rider - 1].intent.mount = true
	await _frames(6)
	for k in actors.size():
		_sim.fighters[k + 1].pos = Vector3(900.0, 0.0, 900.0)
	_clear()


## Le milieu et la direction d'un trajet dégagé et presque plat, le plus près possible d'ici : [place, direction].
func _lane(near: Vector3, length: float) -> Array:
	for k in TRIES:
		var middle := _ground(near + Vector3.FORWARD.rotated(Vector3.UP, k * 2.4) * 2.5 * sqrt(k))
		var ahead := Vector3.FORWARD.rotated(Vector3.UP, k * TAU / 7.0)
		if _free(middle - ahead * length * 0.5, middle + ahead * length * 0.5):
			return [middle, ahead]
	push_error("aucun trajet dégagé de %d m" % length)
	return [near, Vector3.FORWARD]


func _free(a: Vector3, b: Vector3) -> bool:
	var last := _ground(a)
	for k in 13:
		var p := _ground(a.lerp(b, k / 12.0))
		var cell: int = _data.index_at(p.x, p.z)
		if p.y < 2.0 or _data.blocked[cell] != 0 or _data.river_dist[cell] < 12.0 \
				or absf(p.y - last.y) > SLOPE * Vector2(p.x - last.x, p.z - last.z).length() + 0.02:
			return false
		last = p
	for t: Dictionary in _data.trees + _data.bushes:
		var p := Vector2(t.pos.x, t.pos.z)
		if p.distance_to(Geometry2D.get_closest_point_to_segment(p, Vector2(a.x, a.z), Vector2(b.x, b.z))) < LANE:
			return false
	return true


## Un cavalier d'une autre équipe sur cette monture, l'arme au poing.
func _mount(k: int, horse: RefCounted) -> void:
	var rider: RefCounted = _sim.fighters[k + 1]
	rider.human = false
	rider.armor = k
	rider.weapons[0] = ["sword", "axe", "spear", "mace"][k]
	rider.pos = horse.pos
	rider.heading = horse.heading
	Riding.toggle(_sim, rider)
	_plain(rider)


## Le milieu de la grande salle d'une grotte qui abrite cette bête, et sa longueur : [place, direction].
func _hall(kind: String) -> Array:
	var caves: Array = _data.caves.filter(func(c: Dictionary) -> bool:
		return c.spec.crew[c.tier].any(func(l: Array) -> bool: return l[0] == kind))
	var cave: Dictionary = caves[0] if not caves.is_empty() else _data.caves[0]
	for c: RefCounted in _sim.population.list:
		if c.group >= _sim.population.CAVE_GROUP:
			_stand(c, Vector3(900.0, 0.0, 900.0), 0.0, 0.0)
	var room: Dictionary = CaveNet.rooms(cave, "hall")[0]
	var a := CaveNet.spot(cave, Vector2(room.at) - Vector2(room.half) * Vector2(0.35, 0.2))
	var b := CaveNet.spot(cave, Vector2(room.at) + Vector2(room.half) * Vector2(0.35, 0.2))
	return [_ground(Vector3((a.x + b.x) * 0.5, 0, (a.y + b.y) * 0.5)), Vector3(b.x - a.x, 0, b.y - a.y).normalized()]
