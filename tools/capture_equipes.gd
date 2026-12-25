extends "res://tools/capture_duo.gd"
## Images des équipes : écran de départ, rituel à l'église (lumière blanche) et carte.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --path . -s tools/capture_equipes.gd -- --seed=1 --out=captures


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(_out)
	_main = load("res://src/main.tscn").instantiate()
	_main.ask_mode = true
	root.add_child(_main)
	await _shot("equipes_depart", 40)
	_main._menu.chosen.emit("trio")
	while _main.player == null:
		await process_frame
	var sim: RefCounted = _main.server.sim
	sim.tick = 2000
	sim.time = 100.0
	for c in sim.population.list:
		c.alive = false
	sim.population._cells.clear()
	var church: Dictionary = _main.data.churches[0]
	var altar: Vector2 = church.altar
	var out: Vector2 = (altar - church.pos).normalized()
	var me: RefCounted = sim.fighters[0]
	_stand(me, _free(altar), church.pos)
	_stand(sim.fighters[1], _free(altar + out * 3.0), altar)
	_stand(sim.fighters[2], _free(altar + out.orthogonal() * 3.0), altar)
	var fallen: RefCounted = sim.fighters[1]
	fallen.hp = 0.0
	fallen.alive = false
	sim.alive_count -= 1
	sim._die(fallen, 0, "mist")
	me.souls = 3
	await _shot("equipes_eglise", 40)
	me.intent.pickup = 0
	sim.revival.start(sim, me)
	# Recul pour voir l'église entière et la colonne.
	_stand(sim.fighters[2], _free(altar + out * 2.0), altar)
	await _shot("equipes_rituel", 60)
	var camera := Camera3D.new()
	camera.fov = 70.0
	_main.add_child(camera)
	var side := out.rotated(0.6)
	var eye := altar + side * 34.0
	camera.global_position = Vector3(eye.x, church.y + 11.0, eye.y)
	camera.look_at(Vector3(church.pos.x, church.y + 9.0, church.pos.y))
	camera.make_current()
	await _shot("equipes_colonne", 30)
	camera.queue_free()
	_press(KEY_M)
	await _shot("equipes_carte", 10)
	quit()
