extends SceneTree
## Images de la vraie partie : marchands, invitation à monter, galop, coup en selle, cavaliers.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --path . -s tools/capture_riding.gd -- --seed=1 --out=captures

const Riding := preload("res://src/game/riding.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")

var _out := "captures"


func _initialize() -> void:
	_run()


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(_out)
	var main: Node = load("res://src/main.tscn").instantiate()
	root.add_child(main)
	while main.player == null:
		await process_frame
	var sim: RefCounted = main.server.sim
	sim.tick = 2000
	sim.time = 100.0
	var f: RefCounted = sim.fighters[0]
	var place := _flat_place(main)
	main.player.place(place, place + Vector3(0, 0, -30))
	f.pos = place
	# Un colporteur, puis un riche marchand, panneau d'échange ouvert.
	f.supplies = {"bandage": 3, "food": 3}
	f.weapons[0] = "axe"
	for kind: String in ["pedlar", "merchant"]:
		var seller: RefCounted = sim.population._add(sim, kind, Vector2(place.x + 0.9, place.z - 2.4), 950, 0)
		seller.span_ticks = 1
		await _shot("troc_%s_invite" % kind, 10)
		main.player.trading = true
		await _shot("troc_%s" % kind, 10)
		main.player.trading = false
		seller.alive = false
		sim.population._cells[seller.cell].erase(seller)
		await _shot("troc_vide", 20)
	f.supplies = {}
	# Les quatre montures en rang devant le joueur, et deux autres cavaliers.
	var kinds := Catalog.KINDS.keys().filter(func(k: String) -> bool: return not Riding.stats(k).is_empty())
	for k in kinds.size():
		var at := place + Vector3((k - 1.5) * 2.4, 0, -4.5)
		var horse: RefCounted = sim.population._add(sim, kinds[k], Vector2(at.x, at.z), 900 + k, -1)
		horse.heading = 1.1
		horse.span_ticks = 1
		horse.rest_until = 1e9
	await _shot("cheval_rang", 20)
	var mine: RefCounted = sim.population.list[-3]
	mine.pos = place + Vector3(1.8, 0, 0)
	sim.population.moved(mine)
	await _shot("cheval_invite", 8)
	main.client.send_action("mount", 0)
	f.weapons[0] = "sword"
	f.shield = 1
	f.armor = 2
	await _shot("cheval_selle", 40)
	var rivals: Array = []
	for k in 2:
		var other: RefCounted = sim.fighters[k + 1]
		other.human = true
		other.weapons[0] = ["axe", "spear"][k]
		other.pos = sim.population.list[-4 + k * 3].pos
		other.intent.mount = true
		rivals.append(other)
	main.player._pitch.rotation.x = -0.12
	await _shot("cheval_rivaux", 30)
	main.player._yaw.rotation.y += PI * 0.62
	await _shot("cheval_profil", 20)
	# Au galop.
	main.player.local_control = false
	main.player._distance = 7.0
	for k in 50:
		main.player.set_intent(Vector3(0, 0, 1), false, true)
		await physics_frame
	print("vitesse ", Vector2(main.player.velocity.x, main.player.velocity.z).length(), " monté ", f.mount != null)
	await _shot("cheval_galop", 1)
	main.player.wants_attack = true
	for k in 14:
		await physics_frame
	await _shot("cheval_coup", 1)
	quit()


func _flat_place(main: Node) -> Vector3:
	var data: RefCounted = main.data
	for i in range(0, data.N * data.N, 11):
		var p: Vector2 = data.cell_pos(i)
		if data.inland[i] < 0.12 or p.length() < 200.0:
			continue
		var ok := true
		for k in 12:
			ok = ok and main.server.nav.straight_clear(p, p + Vector2.from_angle(k * TAU / 12.0) * 30.0)
		if ok and data.slope_at(p.x, p.y) < 0.08:
			return Vector3(p.x, main.server.sim.ground.ground_y(p.x, p.y), p.y)
	return Vector3.ZERO


func _shot(shot: String, frames: int) -> void:
	for k in frames:
		await process_frame
	root.get_texture().get_image().save_png("%s/%s.png" % [_out, shot])
	print("Image : ", shot)
