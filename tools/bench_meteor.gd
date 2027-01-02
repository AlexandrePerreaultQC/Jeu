extends "res://tools/bench_walk.gd"
## La chute de la météorite, regardée jusqu'au cratère et au golem : elle ne tombe qu'une fois par partie, et
## tout ce qui n'est pas préparé au chargement fige l'image à ce moment.
## À lancer comme un premier lancement : copie de Godot sous un nouveau nom et dossier utilisateur vide.
## godot --path . -s tools/bench_meteor.gd -- [--seed=1] [--duree=20] [--affichage=normal] [--sortie=meteorite.csv]

const SETTLE_S := 4.0 ## attente au départ, non mesurée


func _run() -> void:
	var seed_value := 1
	var seconds := 20.0
	var out := "meteorite.csv"
	var quality := DisplaySettings.load_choice()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--duree="):
			seconds = arg.get_slice("=", 1).to_float()
		elif arg.begins_with("--sortie="):
			out = arg.get_slice("=", 1)
		elif arg.begins_with("--affichage="):
			quality = DisplaySettings.clean(arg.get_slice("=", 1))
	await _start_game(seed_value, quality)
	_instrument()
	await _free()
	var sim: RefCounted = _main.server.sim
	var gate: Vector2 = _main.data.gate_fronts()[0]
	var at := gate * 1.6
	var spot := Vector3(at.x, _main.data.surface_at(at.x, at.y), at.y)
	var me: RefCounted = sim.fighters[0]
	me.pos = spot
	me.kills = 99 # elle vise le plus grand tueur
	_main.player.local_control = false
	_main.player.place(spot, Vector3(0, spot.y, 0))
	var wait := Time.get_ticks_msec() + int(SETTLE_S * 1000.0)
	while Time.get_ticks_msec() < wait:
		await process_frame
	await _free()
	if not sim.meteor.launch(sim):
		print("BANC météorite : aucune place libre")
		quit(1)
		return
	var target: Vector3 = sim.meteor.spot
	var away := Vector2(target.x - spot.x, target.z - spot.z)
	print("BANC météorite : vise à %.0f m" % away.length())
	_main.player._yaw.rotation.y = atan2(-away.x, -away.y)
	_begin()
	var clock := 0.0
	while clock < seconds:
		clock += await _frame(1, clock, at) / 1000.0
	_report(1)
	_write(out)
	quit()


## Attend que le fil de calcul ait rendu le serveur.
func _free() -> void:
	while _main._runner != null and _main._runner.busy():
		await process_frame
