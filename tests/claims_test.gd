extends SceneTree
## Un joueur honnête n'est jamais repoussé par le contrôle des positions : le vrai
## personnage, avec ses collisions, court, saute et longe les maisons, les remparts et le
## château ; le serveur reçoit sa position 20 fois par seconde.
## godot --headless --fixed-fps 60 --path . -s tests/claims_test.gd -- --seed=1

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const Player := preload("res://src/player/player.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const PER_KIND := 6        ## bâtiments essayés de chaque sorte
const RUNS := 6            ## directions par bâtiment
const FRAMES := 150        ## par course

var _errors := ErrorCounter.new()


func _initialize() -> void:
	_run()


func _run() -> void:
	OS.add_logger(_errors)
	await process_frame
	var seed_value := 1
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.substr(7).to_int()
	var data := IslandGenerator.generate(seed_value)
	var view := IslandView.new()
	root.add_child(view)
	view.build(data)
	var sim := MatchSim.new()
	sim.setup(data, 1, 1)
	for c in sim.population.list:
		c.alive = false
	sim.population._cells.clear()
	for other in sim.fighters.slice(1):
		other.alive = false
	var f := sim.fighters[0]
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var done := {}
	var sent := 0
	var refused := 0
	var places := {}
	for b: Dictionary in data.buildings:
		if done.get(b.kind, 0) >= PER_KIND or b.kind == "field":
			continue
		done[b.kind] = done.get(b.kind, 0) + 1
		var centre: Vector3 = b.pos
		var reach: float = Vector2(b.size.x, b.size.z).length() * 0.5 + 2.0
		for k in RUNS:
			var angle := TAU * k / RUNS + rng.randf() * 0.5
			var at := centre + Vector3(cos(angle), 0, sin(angle)) * reach
			if not sim.ground.is_free(at.x, at.z):
				continue
			at.y = sim.ground.ground_y(at.x, at.z) + 0.2
			var player := Player.new()
			player.local_control = false
			player.data = data
			root.add_child(player)
			player.place(at, Vector3(centre.x, at.y, centre.z))
			for i in 10:
				await physics_frame
			f.pos = player.global_position
			sim._budget.erase(f.id)
			sim._footing.erase(f.id)
			# Vers le bâtiment, un peu de travers, en sautant de temps en temps.
			var dir := Vector3(centre.x - at.x, 0, centre.z - at.z).normalized() \
					.rotated(Vector3.UP, rng.randf_range(-0.6, 0.6))
			for i in FRAMES:
				if i % 45 == 44:
					dir = dir.rotated(Vector3.UP, rng.randf_range(-1.8, 1.8))
				player.set_intent(dir, i % 40 == 20, k % 2 == 0)
				await physics_frame
				if i % 3 == 2:
					f.intent.move_dir = dir
					f.intent.run = k % 2 == 0
					f.intent.aim = dir
					f.intent.has_claim = true
					f.intent.claim = player.global_position
					sim.refused.clear()
					sim.step()
					sent += 1
					if f.id in sim.refused:
						refused += 1
						places[b.kind] = places.get(b.kind, 0) + 1
						f.pos = player.global_position # pour juger la suite
			player.queue_free()
			await physics_frame
	var ok := sent > 2000 and refused == 0 and _errors.count == 0
	if not ok:
		print("ÉCHEC : %d positions honnêtes refusées %s" % [refused, places])
	print("RÉSUMÉ : joueur honnête, île %d, %d positions, %d refusée(s), sortes %s, %d erreur(s) de script" % [
			seed_value, sent, refused, done.keys(), _errors.count])
	quit(0 if ok else 1)
