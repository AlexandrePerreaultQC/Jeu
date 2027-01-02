extends "res://tools/bench_walk.gd"
## Un jour entier en accéléré, puis la pluie, devant la porte du château : la carte graphique prépare à part
## chaque matière selon l'éclairage, et un changement de temps peut donc figer l'image au premier lancement.
## À lancer comme un premier lancement : copie de Godot sous un nouveau nom et dossier utilisateur vide.
## godot --path . -s tools/bench_sky.gd -- [--seed=1] [--duree=40] [--affichage=normal] [--sortie=ciel.csv]

const Weather := preload("res://src/world/weather.gd")
const SETTLE_S := 4.0   ## attente au départ, non mesurée
const RAIN_PART := 0.25 ## part finale de la durée, sous une averse qui passe


func _run() -> void:
	var seed_value := 1
	var seconds := 40.0
	var out := "ciel.csv"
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
	while _main._runner != null and _main._runner.busy():
		await process_frame
	var gate: Vector2 = _main.data.gate_fronts()[0]
	var at := gate * 1.25
	var spot := Vector3(at.x, _main.data.surface_at(at.x, at.y), at.y)
	_main.server.sim.fighters[0].pos = spot
	_main.player.local_control = false
	_main.player.place(spot, Vector3(0, spot.y, 0))
	_main._ambience.freeze(_sky(0.0))
	var wait := Time.get_ticks_msec() + int(SETTLE_S * 1000.0)
	while Time.get_ticks_msec() < wait:
		await process_frame
	_begin()
	var clock := 0.0
	while clock < seconds:
		var sky := _sky(clock / seconds)
		_main._ambience.freeze(sky)
		var ms := await _frame(1, clock, at)
		if ms > SPIKE_MS:
			print("BANC ciel : %.0f ms à %.1f h, nuit %.2f, pluie %.2f" % [ms, sky.hour, sky.night, sky.rain])
		clock += ms / 1000.0
	_report(1)
	_write(out)
	quit()


## part : de 0 à 1, toute la séance.
static func _sky(part: float) -> Dictionary:
	var day := clampf(part / (1.0 - RAIN_PART), 0.0, 1.0)
	var hour := fposmod(10.0 + day * 24.0, 24.0)
	var rain := sin(clampf((part - 1.0 + RAIN_PART) / RAIN_PART, 0.0, 1.0) * PI)
	return {"hour": hour, "night": Weather.night_at_hour(hour), "kind": "averse" if rain > 0.0 else "clair",
			"rain": rain, "fog": 0.4 * rain, "cloud": lerpf(0.12, 1.0, rain)}
