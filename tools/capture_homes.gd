extends SceneTree
## Images des formes de maisons : dehors (devant et dessus), dedans (rez-de-chaussée et étage),
## une rue de chaque niveau de village et une haute ville de loin, de jour et de nuit.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --fixed-fps 30 --path . -s tools/capture_homes.gd -- \
##     --seed=1 --out=captures/maisons [--only=estate,rue,toits]
## « toits » : quelqu'un sur un toit en L et sur une grande demeure, des caisses contre trois formes.

const BuildingPlan := preload("res://src/world/building_plan.gd")
const RoofPlan := preload("res://src/world/roof_plan.gd")
const CratePlan := preload("res://src/world/crate_plan.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const Weather := preload("res://src/world/weather.gd")
const BotDirector := preload("res://src/bots/bot_director.gd")
const CreatureDirector := preload("res://src/creatures/creature_director.gd")

var _out := "captures/maisons"
var _seed := 1
var _only := PackedStringArray()
var _main: Node
var _camera: Camera3D
var _sim: RefCounted
var _data: RefCounted


func _initialize() -> void:
	_run()


class _StillBots extends BotDirector:
	func update() -> void:
		pass


class _StillBeasts extends CreatureDirector:
	func update() -> void:
		pass


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--seed="):
			_seed = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--only="):
			_only = arg.get_slice("=", 1).split(",")
	DirAccess.make_dir_recursive_absolute(_out)
	_main = load("res://src/main.tscn").instantiate()
	_main.match_mode = "solo"
	root.add_child(_main)
	await _loaded()
	_main.new_island(_seed)
	await _loaded()
	_sim = _main.server.sim
	_data = _main.data
	_sim.tick = 2000
	_sim.time = 100.0
	_main.server.bots = _StillBots.new()
	_main.server.creatures = _StillBeasts.new()
	for f in _sim.fighters:
		f.pos = Vector3(900.0, maxf(_data.height_at(900.0, 900.0), 0.0), 900.0)
	for c in _sim.population.list:
		c.alive = false
	_sim.population._cells.clear()
	_camera = Camera3D.new()
	_camera.fov = 70.0
	_camera.far = 3000.0
	root.add_child(_camera)

	for kind: String in HomeCatalog.HOMES:
		if not _wanted(kind):
			continue
		for b: Dictionary in _data.buildings:
			if b.kind == kind and b.has("village"):
				await _home(b)
				break
	if _wanted("toits"):
		await _roofs()
	if _wanted("rue"):
		for tier in [1, 2, 3]:
			await _street(tier)
	_main._view.visible = true
	quit()


func _home(b: Dictionary) -> void:
	var plan := BuildingPlan.make(b)
	var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
	var s: Vector3 = b.size
	var h := s * 0.5
	var far := maxf(s.x, s.z)
	var door := Vector3(plan.door_x, 0, plan.door_z)
	var front := _sight(xf, Vector3(0, s.y * 0.6, h.z + 0.4), [Vector3(far * 0.6, s.y + 1.5, h.z + far * 0.65),
			Vector3(-far * 0.6, s.y + 1.5, h.z + far * 0.65), Vector3(far * 0.25, s.y + 2.5, h.z + far * 0.9),
			Vector3(far * 0.5, s.y + 6.0, h.z + far * 0.7), Vector3(0, s.y + 9.0, h.z + far * 0.6)])
	await _shot(b.kind + "_devant", front, xf * Vector3(0, s.y * 0.5, 0), xf * (door + Vector3(0, 0, 2.5)))
	await _shot(b.kind + "_dessus", xf * Vector3(-far * 0.75, s.y + far * 0.9, h.z + far * 0.35), xf * Vector3(0, s.y * 0.4, 0), xf * (door + Vector3(0, 0, 3.5)))
	var back := _sight(xf, Vector3(0, s.y * 0.6, -h.z - 0.4), [Vector3(-far * 0.7, s.y + 3.0, -h.z - far * 0.55),
			Vector3(far * 0.7, s.y + 3.0, -h.z - far * 0.55), Vector3(-far * 0.35, s.y + 6.0, -h.z - far * 0.7),
			Vector3(0, s.y + 10.0, -h.z - far * 0.6)])
	await _shot(b.kind + "_derriere", back, xf * Vector3(0, s.y * 0.5, 0), xf * Vector3(0, 0, -h.z - 4.0))
	var main: Rect2 = plan.wings[0].rect
	var t: float = plan.wall
	# Dedans : depuis le coin avant droit du corps principal, vers le fond et la gauche.
	var eye := Vector3(main.end.x - t - 0.3, 2.45, main.end.y - t - 0.3)
	await _shot(b.kind + "_dedans", xf * eye, xf * Vector3(main.position.x + main.size.x * 0.25, 0.7, main.position.y + 0.5), xf * (door + Vector3(0, 0.1, -1.2)))
	if plan.wings.size() > 1:
		var arm: Rect2 = plan.wings[1].rect
		var c := arm.get_center()
		await _shot(b.kind + "_aile", xf * Vector3(arm.end.x - t - 0.3, 2.45, arm.end.y - t - 0.3), xf * Vector3(c.x - 0.5, 0.6, main.get_center().y - 1.0), xf * Vector3(c.x, 0.1, c.y))
		await _shot(b.kind + "_passage", xf * Vector3(main.end.x - t - 1.6, 2.45, main.position.y + t + 2.2), xf * Vector3(c.x, 0.7, c.y), xf * (door + Vector3(0, 0.1, -1.2)))
	if plan.wings[0].floors > 1:
		var up: float = plan.split
		await _shot(b.kind + "_etage", xf * Vector3(main.end.x - t - 0.3, up + 2.2, main.end.y - t - 0.3), xf * Vector3(main.position.x + main.size.x * 0.25, up + 0.4, main.position.y + 0.8), xf * Vector3(main.get_center().x, up, main.get_center().y + 1.0))
		if plan.wings.size() > 1:
			var c := (plan.wings[1].rect as Rect2).get_center()
			await _shot(b.kind + "_etage_aile", xf * Vector3(main.end.x - t - 1.0, up + 2.0, main.get_center().y + 0.5), xf * Vector3(c.x, up + 0.5, c.y), xf * Vector3(main.get_center().x, up, main.get_center().y + 1.0))


## Quelqu'un debout sur un toit (à plusieurs ailes), puis les caisses de trois formes.
func _roofs() -> void:
	for kind: String in ["house_ell", "hut_ell", "estate"]:
		var found: Array = _data.buildings.filter(func(b: Dictionary) -> bool:
				return b.kind == kind and (kind == "estate" or b.has("crates")))
		if found.is_empty():
			continue
		var b: Dictionary = found[0]
		var plan := BuildingPlan.make(b)
		var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
		var s: Vector3 = b.size
		var far := maxf(s.x, s.z)
		var arm: Rect2 = plan.wings[1].rect
		var c := arm.get_center()
		var at := Vector3(c.x + 0.4, 0, arm.end.y - 1.6)
		at.y = RoofPlan.top(plan.roof, at.x, at.z)
		var front := signf(c.x) if c.x != 0.0 else 1.0
		await _shot("toit_" + kind, xf * Vector3(front * far * 0.75, at.y + far * 0.4, s.z * 0.5 + far * 0.6),
				xf * Vector3(0, at.y - 1.0, 0), xf * at)
		await _shot("toit_" + kind + "_haut", xf * Vector3(front * far * 0.3, at.y + far * 0.95, s.z * 0.5 + far * 0.2),
				xf * Vector3(0, s.y * 0.5, 0), xf * at)
	for kind: String in ["hut_long", "house", "house_ell"]:
		for b: Dictionary in _data.buildings:
			if b.kind != kind or not b.has("crates"):
				continue
			var pile := CratePlan.shape(b)
			var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
			var mid: float = (float(pile.z0) + float(pile.z1)) * 0.5
			var x: float = (float(pile.foot) + float(pile.end)) * 0.5
			var man := Vector3(float(pile.head) + float(pile.way) * 0.6, pile.top, mid)
			var eye := _sight(xf, Vector3(x, 1.5, pile.z0 - 0.2), [Vector3(x - float(pile.way) * 5.0, 4.0, float(pile.z0) - 5.5),
					Vector3(x, 4.5, float(pile.z0) - 7.0), Vector3(x + float(pile.way) * 5.0, 4.0, float(pile.z0) - 5.5),
					Vector3(x, 9.0, float(pile.z0) - 6.0)])
			await _shot("caisses_" + kind, eye, xf * Vector3(x, 1.6, pile.z1), xf * man)
			break


## Le premier point de vue (repère de la maison) d'où l'on voit la cible sans obstacle.
func _sight(xf: Transform3D, to: Vector3, choices: Array) -> Vector3:
	for from: Vector3 in choices:
		var ok := true
		for side: float in [-2.0, 0.0, 2.0]:
			ok = ok and _sim.ground.line_clear(xf * from, xf * (to + Vector3(side, 0, 0)))
		if ok:
			return xf * from
	return xf * (choices[-1] as Vector3)


## Une rue d'un village de ce niveau, à hauteur d'homme, puis le village de loin.
func _street(tier: int) -> void:
	var v: Dictionary = _data.villages.filter(func(x: Dictionary) -> bool: return x.tier == tier)[0]
	var centre := Vector3(v.pos.x, v.y, v.pos.y)
	var out := Vector3(v.pos.x, 0, v.pos.y).normalized()
	var eyes := _street_eyes(centre, out, v.radius)
	for k in eyes.size():
		await _shot("rue%d_%d" % [tier, k], eyes[k], centre + Vector3.UP * 2.0, eyes[k])
	var high: Vector3 = centre + out.rotated(Vector3.UP, 0.3) * (v.radius * 1.5) + Vector3.UP * (v.radius * 0.8)
	await _shot("village%d_haut" % tier, high, centre, centre + out * 5.0)
	if tier == 3:
		var away: Vector3 = centre + out * 150.0
		away.y = maxf(_data.height_at(away.x, away.z), centre.y) + 35.0
		await _shot("hauteville_loin_jour", away, centre, centre + out * 60.0)
		await _shot("hauteville_loin_nuit", away, centre, centre + out * 60.0, 0.5)
		await _shot("hauteville_nuit", high, centre, centre + out * 5.0, 0.5)


## Deux points de la rue d'où l'on voit la place : assez loin, sans mur devant ni à côté.
func _street_eyes(centre: Vector3, out: Vector3, radius: float) -> Array:
	var found: Array = []
	for pass_ in [[0.8, 4.0], [0.65, 4.0], [0.95, 4.0], [0.5, 2.0], [0.7, 1.0], [0.4, 1.0], [0.3, 1.0]]:
		var reach: float = pass_[0]
		var wide: float = pass_[1]
		for step in 72:
			var dir := out.rotated(Vector3.UP, step * TAU / 72.0)
			var from: Vector3 = centre + dir * (radius * reach)
			from.y = _data.height_at(from.x, from.z) + 2.6
			if found.any(func(p: Vector3) -> bool: return p.distance_to(from) < radius * reach):
				continue
			var ok: bool = not _data.buildings.any(func(b: Dictionary) -> bool:
				var local: Vector3 = (from - b.pos).rotated(Vector3.UP, -b.rot)
				return absf(local.x) < b.size.x * 0.5 + 1.5 and absf(local.z) < b.size.z * 0.5 + 1.5)
			var side := dir.cross(Vector3.UP)
			for w: float in [-wide, -wide * 0.5, 0.0, wide * 0.5, wide]:
				ok = ok and _sim.ground.line_clear(from, centre + side * w + Vector3.UP * 2.0)
				ok = ok and _sim.ground.line_clear(from, from - dir * 3.0 + side * w)
			if ok:
				found.append(from)
				if found.size() == 2:
					return found
	return found


func _shot(shot: String, from: Vector3, to: Vector3, man: Vector3, hour := 11.0) -> void:
	var me: RefCounted = _sim.fighters[0]
	var spot := Vector3(man.x, _sim.ground.ground_y(man.x, man.z, man.y + 0.5), man.z)
	_main.player.place(spot + Vector3.UP * 0.05, Vector3(to.x, spot.y, to.z))
	me.pos = spot
	var state := {"rain": 0.0, "fog": 0.0, "cloud": 0.25, "kind": "clair", "hour": hour,
			"night": Weather.night_at_hour(hour)}
	_main._ambience.freeze(state)
	_camera.current = true
	_camera.global_position = from
	_camera.look_at(to)
	for k in 14:
		me.hp = 100.0
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("%s/%s.png" % [_out, shot])
	print("Image : ", shot)


func _wanted(what: String) -> bool:
	return _only.is_empty() or what in _only


func _loaded() -> void:
	await process_frame
	while _main._thread != null or _main.player == null:
		await process_frame
	for k in 5:
		await process_frame
