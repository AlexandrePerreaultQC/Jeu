extends "res://tools/capture_end.gd"
## Images des défis : la liste depuis l'écran de départ (vide, puis entamée), l'écran de fin
## avec des défis accomplis et la liste ouverte depuis là. Rien n'est écrit sur le disque.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --path . -s tools/capture_challenges.gd -- --seed=1 --out=captures
## Pour 1920×1080 : la même chose avec cette taille et --suffix=_1080.


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--suffix="):
			_suffix = arg.get_slice("=", 1)
		elif arg.begins_with("--seed="):
			_seed = arg.get_slice("=", 1).to_int()
	DirAccess.make_dir_recursive_absolute(_out)
	_main = load("res://src/main.tscn").instantiate()
	_main.ask_mode = true
	root.add_child(_main)
	await process_frame
	await _shot("defis_menu", 20)
	_press(KEY_J)
	await _shot("defis_depart", 20)
	_press(KEY_J)
	await process_frame

	_main._menu.queue_free()
	_main._menu = null
	_main.match_mode = "solo"
	_main.new_island(_seed)
	await _loaded()
	var sim := _stage()
	_main.records = {"rank_solo": 40, "kills": 1, "games": 6, "wins": 0}
	_main.challenges = {"progress": {"seasoned_blade": 21.0, "long_ride": 7400.0, "cabins": 2.0,
			"good_customer": 4.0, "rummager": 5.0, "final_ten": 14.0}, "done": {"victory": true}}
	# Le pire cas : longue défaite, record battu et plusieurs défis d'un coup.
	var me: RefCounted = sim.fighters[0]
	me.hp = 0.01
	me.kills = 4
	me.tally = {"damage_dealt": 465.0, "damage_taken": 243.0, "arrows": 19.0, "arrow_hits": 9.0,
			"headshots": 3.0, "parries": 6.0, "on_foot": 1840.0, "on_horse": 2900.0,
			"chests": 4.0, "picked": 17.0, "thefts": 2.0, "trades": 1.0, "creatures": 5.0,
			"melee_kills": 4.0, "sawmill_chests": 1.0}
	sim.time = 737.0
	sim.tick = roundi(737.0 / 0.05)
	sim._arrows.append({"id": 9999, "by": 2, "weapon": "crossbow",
			"from": me.pos + Vector3(2.0, 1.2, 0.0), "dir": Vector3.LEFT, "speed": 60.0,
			"damage": 90.0, "range": 90.0, "t": 0.0, "done": 0.0})
	await _shot("defis_fin", 60)
	assert(not me.alive)
	_press(KEY_J)
	await _shot("defis_liste", 20)
	quit()
