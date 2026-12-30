extends "res://tools/capture_wildlife.gd"
## Les bêtes des fermes et du ciel dans le vrai jeu, une image par variante (rang du lieu, island_styles.gd) : troupeaux,
## cours, chiens, oiseaux posés et en vol, poissons. Mêmes options que capture_wildlife.gd ; --seules=cour_2,brebis
## ne prend que les images dont le nom commence ainsi.

const Breeds := preload("res://src/creatures/breeds.gd")
const Looks := preload("res://src/view/wildlife_catalog.gd")

const HOUR := 10.5
const TRIES := 24           ## directions d'où l'on essaie de voir une bête
const TURNS := 7.0          ## de l'une à l'autre : ce tour divisé par tant
const SHEEP := {"most": 6, "from": 6.5, "up": 2.0, "gap": 1.5}
const YARD := {"from": 3.4, "up": 1.5}
const DOG := {"from": 2.6, "up": 1.0}
const BIRD := {"from": 4.5, "up": 2.0, "more": 0.4} ## en longueurs d'oiseau, et tant de mètres de plus
const FLOWN := 30           ## images attendues après l'envol
const FISH := {"from": 3.4, "up": 2.6}

var _only := PackedStringArray()


func _tour(data: RefCounted) -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seules="):
			_only = arg.get_slice("=", 1).split(",")
	RenderingServer.render_loop_enabled = false # seules les photos sont dessinées
	_main._hud.offset.x = 1e4 # l'affichage, hors de l'image
	_sky(HOUR)
	for rank in range(1, 4):
		if _wanted("brebis_%d" % rank):
			await _flock(rank)
		if _wanted("cour_%d" % rank):
			await _pets("cour_%d" % rank, "hen", rank, YARD)
		if _wanted("chien_%d" % rank):
			await _pets("chien_%d" % rank, "dog", rank, DOG)
		for kind: String in Looks.BIRDS:
			var shot := "%s_%d" % [Looks.BIRDS[kind].model, rank]
			if _wanted(shot):
				await _birds(shot, kind, rank, data)
		if _wanted("poisson_%d" % rank):
			await _school(rank)


func _wanted(shot: String) -> bool:
	return _only.is_empty() or Array(_only).any(func(start: String) -> bool: return shot.begins_with(start))


## Un élevage de cette sorte, resserré autour de sa première bête.
func _flock(rank: int) -> void:
	var sheep: Array = _sim.population.list.filter(func(c: RefCounted) -> bool: return c.kind == "sheep" and c.breed == rank - 1)
	if sheep.is_empty():
		print("brebis_%d : aucune sur cette île" % rank)
		return
	sheep = sheep.filter(func(c: RefCounted) -> bool: return c.group == sheep[0].group)
	sheep.resize(mini(sheep.size(), SHEEP.most))
	var middle := Vector3(sheep[0].home.x, 0.0, sheep[0].home.y)
	for k in sheep.size():
		var c: RefCounted = sheep[k]
		var at := middle + Vector3.FORWARD.rotated(Vector3.UP, k * 2.4) * float(SHEEP.gap) * sqrt(k)
		c.alive = true
		c.pos = Vector3(at.x, _main.data.height_at(at.x, at.z), at.z)
		c.heading = k * 1.9
		c.speed = 0.0 if k % 3 else 0.6
		if c.cell not in _sim.population._cells: # la base de cet outil a vidé l'île
			_sim.population._cells[c.cell] = []
		_sim.population._cells[c.cell].erase(c)
		_sim.population._enter(c)
	middle.y = _main.data.height_at(middle.x, middle.z)
	_see(middle + Vector3.UP * 0.4, SHEEP.from, SHEEP.up)
	await _shot("brebis_%d" % rank, 50)
	for c: RefCounted in sheep:
		c.alive = false


## Une bête de cour de cette sorte, et ses voisines.
func _pets(shot: String, kind: String, rank: int, line: Dictionary) -> void:
	var yards: Node = _life.get_children().filter(func(node: Node) -> bool: return "yards" in node).front()
	for a: Dictionary in yards.animals:
		if a.kind == kind and a.rank == rank and _see(_spot(a, kind), line.from, line.up):
			await _pass(40)
			if _see(_spot(a, kind), line.from, line.up): # elle s'est promenée
				await _shot(shot, 1)
				return
	print(shot, " : aucune en vue sur cette île")


func _spot(a: Dictionary, kind: String) -> Vector3:
	var at: Vector2 = a.at if kind == "dog" else a.home
	return Vector3(at.x, _main.data.height_at(at.x, at.y) + (0.4 if kind == "dog" else 0.2), at.y)


## Une volée de cette variante, posée puis dérangée.
func _birds(shot: String, kind: String, rank: int, data: RefCounted) -> void:
	var size := float(Looks.BIRDS[kind].size)
	for group: Dictionary in _life.groups:
		if group.kind != kind or group.rank != rank or group.spots.size() < 2 \
				or not _see(group.pos[0] + Vector3.UP * size * 0.4, BIRD.more + size * BIRD.from, size * BIRD.up):
			continue
		var centre: Vector3 = group.centre
		await _shot(shot + "_pose", 25)
		var runner: RefCounted = _sim.fighters[1]
		var away := (centre - _camera.global_position) * Vector3(1, 0, 1)
		var at := centre + away.normalized() * 4.0
		runner.pos = Vector3(at.x, data.height_at(at.x, at.z), at.z)
		runner.speed = 7.5
		for k in 60:
			if group.air:
				break
			await _pass(1)
		await _pass(FLOWN)
		runner.pos = Vector3(900.0, 0.0, 900.0)
		runner.speed = 0.0
		var up: Vector3 = group.pos[0]
		_camera.global_position = up - away.normalized() * (BIRD.more + size * BIRD.from) + Vector3.UP * size
		_camera.look_at(up)
		await _shot(shot + "_vol", 1)
		return
	print(shot, " : aucune en vue sur cette île")


func _school(rank: int) -> void:
	for cell: Array in _life._schools.values():
		for school: Dictionary in cell:
			if school.rank == rank and _see(school.pos, FISH.from, FISH.up):
				await _shot("poisson_%d" % rank, 30)
				return
	print("poisson_%d : aucun en vue sur cette île" % rank)


## Place la caméra là où rien ne cache ce point ; faux si on ne le voit de nulle part.
func _see(to: Vector3, far: float, up: float) -> bool:
	for k in TRIES:
		var from := to + Vector3.BACK.rotated(Vector3.UP, 0.6 + k * TAU / TURNS) * far * (1.0 + 0.02 * k) + Vector3.UP * up
		from.y = maxf(from.y, _main.data.height_at(from.x, from.z) + 0.6)
		if _sim.ground.line_clear(from, to):
			_look(from, to)
			return true
	return false


func _shot(name: String, frames: int) -> void:
	await _pass(frames)
	RenderingServer.render_loop_enabled = true
	await super(name, 3)
	RenderingServer.render_loop_enabled = false


## Laisse passer des images sans les dessiner ; la brume ne tue personne.
func _pass(frames: int) -> void:
	for k in frames:
		for f: RefCounted in _sim.fighters.slice(0, 2):
			f.hp = 100.0
		_camera.current = true
		await process_frame
