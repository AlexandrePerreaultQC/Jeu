extends "res://tools/bench_walk.gd"
## Combat contre chaque boss de l'île dans une vraie partie solo, avec les saccades relevées comme en marche
## (bench_walk.gd). Le joueur, immortel, tourne autour du boss, frappe, pare et roule ; la vie du boss descend
## toute seule pour que le combat dure et passe par toutes ses phases.
## godot --path . -s tools/bench_boss.gd -- [--seed=1] [--passes=2] [--duree=60] [--boss=troll,lord] [--sortie=boss.csv]
## La 2e passe refait les mêmes combats dans la même séance.

const APPROACH := 45.0   ## m : départ du joueur, hors de portée de réveil ; il arrive en courant
const CLOSE := 12.0      ## m : départ dans la salle du trône, fermée par ses murs
const SETTLE_S := 4.0    ## attente au départ, non mesurée : le décor autour se met en place
const NEAR := 3.0        ## m : distance de frappe, au-delà du tour de taille du boss
const ROLL_EVERY := 4.0  ## s entre deux roulades
const BLOCK_S := 0.7     ## s de garde au début de chaque cycle
const LEFT_HP := 0.08    ## part de vie du boss à la fin du combat


func _run() -> void:
	var seed_value := 1
	var passes := 2
	var seconds := 60.0
	var only := PackedStringArray()
	var out := "boss.csv"
	var quality := DisplaySettings.load_choice()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--passes="):
			passes = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--duree="):
			seconds = arg.get_slice("=", 1).to_float()
		elif arg.begins_with("--boss="):
			only = arg.get_slice("=", 1).split(",", false)
		elif arg.begins_with("--sortie="):
			out = arg.get_slice("=", 1)
		elif arg.begins_with("--affichage="):
			quality = DisplaySettings.clean(arg.get_slice("=", 1))
	await _start_game(seed_value, quality)
	_instrument()
	await _idle()
	var sim: RefCounted = _main.server.sim
	var bosses: Array = sim.population.bosses.duplicate()
	bosses.append_array(sim.population.list.filter(func(c: RefCounted) -> bool: return c.kind == "lord"))
	var kinds: Array = bosses.map(func(c: RefCounted) -> String: return c.kind)
	kinds.append("dragon")
	print("BANC boss de l'île : ", ", ".join(PackedStringArray(kinds)))
	var number := 0
	for k in passes:
		for i in kinds.size():
			if not only.is_empty() and not kinds[i] in only:
				continue
			await _idle()
			var boss: RefCounted
			if kinds[i] == "dragon":
				if sim.dragon.beast == null:
					sim.dragon.hatch(sim)
				boss = sim.dragon.beast
			else:
				boss = bosses[i]
			number += 1
			print("BANC combat %d : %s, passe %d" % [number, kinds[i], k + 1])
			await _fight(number, sim, boss, seconds)
			_report(number)
	_write(out)
	quit()


## Attend que le fil de calcul ait rendu le serveur.
func _idle() -> void:
	while _main._runner != null and _main._runner.busy():
		await process_frame


func _fight(number: int, sim: RefCounted, boss: RefCounted, seconds: float) -> void:
	var player: Node3D = _main.player
	player.local_control = false
	var full: float = boss.stats.hp
	boss.alive = true
	boss.hp = full
	var away: float = CLOSE if boss.kind == "lord" else APPROACH
	var at := Vector2(boss.pos.x, boss.pos.z) + Vector2(0.0, away)
	var start := Vector3(at.x, sim.ground.ground_y(at.x, at.y), at.y)
	var me: RefCounted = sim.fighters[0]
	me.pos = start
	me.weapons[0] = "sword"
	me.active_slot = 0
	me.armor = 3
	player.place(start, boss.pos)
	var wait := Time.get_ticks_msec() + int(SETTLE_S * 1000.0)
	while Time.get_ticks_msec() < wait:
		await process_frame
	await _idle()
	var where: Vector3 = boss.pos
	var clock := 0.0
	var rolled := 0.0
	_fixes.clear()
	_begin()
	while clock < seconds:
		if not (_main._runner != null and _main._runner.busy()):
			where = boss.pos
			if boss.alive:
				boss.hp = full * lerpf(1.0, LEFT_HP, clock / seconds)
		var here := Vector2(player.global_position.x, player.global_position.z)
		var to := Vector2(where.x, where.z) - here
		var ahead := to.normalized()
		var gap := to.length() - NEAR - float(boss.girth)
		var way := ahead if gap > 0.5 else ahead.orthogonal() # de près, il tourne autour
		player._yaw.rotation.y = lerp_angle(player._yaw.rotation.y, atan2(-ahead.x, -ahead.y), 0.15)
		player.set_intent(Vector3(way.x, 0.0, way.y), false, gap > 6.0)
		var cycle := fmod(clock, ROLL_EVERY)
		player.wants_block = cycle < BLOCK_S
		player.wants_attack = gap < 3.0 and cycle >= BLOCK_S and fmod(clock, 0.8) < 0.4 # relâché entre deux coups
		if gap < 3.0 and clock - rolled > ROLL_EVERY:
			rolled = clock
			player.request_roll()
		clock += await _frame(number, clock, here) / 1000.0
	player.wants_attack = false
	player.wants_block = false
	var last := Vector2(player.global_position.x - where.x, player.global_position.z - where.z).length()
	print("BANC combat %d : fini à %.0f m du boss, vie du boss %.0f %%, vivant %s" % [number, last, 100.0 * boss.hp / full, boss.alive])
