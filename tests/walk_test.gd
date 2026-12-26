extends SceneTree
## Un vrai personnage suit walk_field() d'une plage jusqu'à une porte du château, puis traverse
## chaque grotte.
## godot --headless --fixed-fps 60 --path . -s tests/walk_test.gd -- --seeds=1,2,3

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const Player := preload("res://src/player/player.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")
const CaveNet := preload("res://src/world/cave_net.gd")
const Massif := preload("res://src/world/massif.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")
const VIEW_PATH := "res://src/world/island_view.gd"

const STUCK_SECONDS := 6.0
const CAMERA_REACH := 5.0 ## recul ordinaire de la caméra (player.gd)
const REACH := 1.5 ## distance à laquelle une case du chemin est atteinte

var _errors := ErrorCounter.new()


func _initialize() -> void:
	_run()


func _run() -> void:
	OS.add_logger(_errors)
	await process_frame
	var seeds: Array[int] = [1, 2, 3]
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seeds="):
			seeds.clear()
			for s in arg.substr(8).split(",", false):
				seeds.append(s.to_int())
	var failures := 0
	var use_view := ResourceLoader.exists(VIEW_PATH)
	print("Sol : ", "island_view.gd" if use_view else "temporaire (relief et bâtiments)")
	for s in seeds:
		if not await _walk(s, use_view):
			failures += 1
	print("RÉSUMÉ : %d traversée(s), %d en échec, %d erreur(s) de script" % [
			seeds.size(), failures, _errors.count])
	quit(0 if failures == 0 and _errors.count == 0 and not seeds.is_empty() else 1)


func _walk(seed_value: int, use_view: bool) -> bool:
	var data := IslandGenerator.generate(seed_value)
	var next := data.walk_field()
	var spawn := data.spawns[seed_value % data.spawns.size()]
	var path := PackedInt32Array([data.index_at(spawn.x, spawn.z)])
	if next[path[0]] < 0:
		print("ÉCHEC île %d : aucun chemin depuis le départ" % seed_value)
		return false
	while next[path[-1]] != path[-1]:
		path.append(next[path[-1]])

	var world: Node3D
	if use_view:
		var script: GDScript = load(VIEW_PATH)
		world = script.new()
		root.add_child(world)
		world.build(data)
	else:
		world = _temporary_ground(data)
		root.add_child(world)
	var player := Player.new()
	player.local_control = false
	player.data = data
	root.add_child(player)
	player.place(spawn + Vector3.UP * 0.3, Vector3.ZERO)
	for i in 3:
		await physics_frame

	var step := 0
	var best_step := 0
	var idle := 0
	var frames := 0
	var ok := true
	while step < path.size():
		var target := data.cell_pos(path[step])
		var to := target - Vector2(player.global_position.x, player.global_position.z)
		if to.length() < REACH:
			step += 1
			continue
		var dir := to.normalized()
		player.set_intent(Vector3(dir.x, 0, dir.y), false, true)
		await physics_frame
		frames += 1
		idle += 1
		if step > best_step:
			best_step = step
			idle = 0
		if idle > STUCK_SECONDS * 60.0 or player.rescue_count > 0:
			var p := player.global_position
			print("ÉCHEC île %d : %s en (%.1f, %.1f, %.1f), case %d/%d, %s" % [seed_value,
					"passé sous le relief" if player.rescue_count > 0 else "coincé",
					p.x, p.y, p.z, step, path.size(), _describe_hit(player)])
			ok = false
			break
	if ok:
		var end := player.global_position
		print("OK île %d : porte atteinte, %d cases, %.0f s de jeu, %.0f m du centre" % [
				seed_value, path.size(), frames / 60.0, Vector2(end.x, end.z).length()])
	if ok and use_view:
		ok = await _through_caves(data, player)
	player.queue_free()
	world.queue_free()
	await physics_frame
	return ok


## Le même personnage traverse chaque grotte, de sa première entrée à chacune des autres, la
## caméra derrière lui : elle garde du recul et ne sort jamais dans la roche.
func _through_caves(data: IslandData, player: Player) -> bool:
	var nav := NavGrid.new()
	nav.setup(data)
	var arm := SpringArm3D.new()
	var probe := SphereShape3D.new()
	probe.radius = 0.25
	arm.shape = probe
	arm.spring_length = CAMERA_REACH
	arm.add_child(Node3D.new())
	root.add_child(arm)
	for cave in data.caves:
		var doors: Array[Vector2] = []
		for mouth: Dictionary in cave.net.mouths:
			doors.append(CaveNet.mouth_spot(cave, mouth, 16.0))
		for k in range(1, doors.size()):
			var path := nav.path(doors[0], doors[k])
			player.place(Vector3(doors[0].x, data.height_at(doors[0].x, doors[0].y) + 0.3, doors[0].y), Vector3.ZERO)
			var idle := 0
			var step := 0
			var frames := 0
			var reach := 0.0
			var outside := 0
			while step < path.size():
				var to := path[step] - Vector2(player.global_position.x, player.global_position.z)
				if to.length() < REACH * 0.5:
					step += 1
					idle = 0
					continue
				player.set_intent(Vector3(to.x, 0, to.y).normalized(), false, true)
				arm.position = player.global_position + Vector3.UP * Player.PIVOT_HEIGHT
				arm.rotation.y = lerp_angle(arm.rotation.y, atan2(-to.x, -to.y), 0.08)
				await physics_frame
				frames += 1
				idle += 1
				reach += arm.get_hit_length()
				outside += int(Massif.ray_hit(data, arm.position, (arm.get_child(0) as Node3D).global_position) < 1.0)
				if idle > STUCK_SECONDS * 60.0 or player.rescue_count > 0:
					print("ÉCHEC grotte %s : coincé en %s, case %s, %s" % [cave.kind, player.global_position,
							(Vector2(player.global_position.x, player.global_position.z) - cave.pos) / IslandData.CELL, _describe_hit(player)])
					return false
			var mean := reach / maxf(frames, 1.0)
			print("grotte %s, entrée %d : traversée en %.0f s, recul moyen de la caméra %.1f m, %d image(s) dans la roche" % [
					cave.kind, k, frames / 60.0, mean, outside])
			if path.is_empty() or mean < CAMERA_REACH * 0.7 or outside > 0:
				print("ÉCHEC grotte %s : caméra" % cave.kind)
				return false
	arm.queue_free()
	return true


func _describe_hit(player: Player) -> String:
	var names := PackedStringArray()
	for k in player.get_slide_collision_count():
		var hit := player.get_slide_collision(k)
		var body := hit.get_collider() as Node
		names.append("%s (normale %s)" % [body.name if body else &"?", hit.get_normal()])
	return "contacts : " + ", ".join(names)


## Relief et bâtiments en collision, tant que la vue de l'île n'existe pas.
func _temporary_ground(data: IslandData) -> Node3D:
	var world := Node3D.new()
	var body := StaticBody3D.new()
	body.collision_layer = 1
	world.add_child(body)
	var shape := HeightMapShape3D.new()
	shape.map_width = IslandData.N
	shape.map_depth = IslandData.N
	var scaled := data.heights.duplicate()
	for i in scaled.size():
		scaled[i] /= IslandData.CELL
	shape.map_data = scaled
	var ground := CollisionShape3D.new()
	ground.shape = shape
	ground.scale = Vector3.ONE * IslandData.CELL
	body.add_child(ground)
	for b in data.buildings:
		if b.kind == "field":
			continue
		var box := BoxShape3D.new()
		box.size = b.size
		var wall := CollisionShape3D.new()
		wall.shape = box
		wall.position = b.pos + Vector3.UP * b.size.y * 0.5
		wall.rotation.y = b.rot
		body.add_child(wall)
	return world
