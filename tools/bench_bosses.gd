extends SceneTree
## Cadence d'un boss, puis sa force contre un joueur simulé (épée, armure 3, bouclier 2, île 1) qui
## esquive comme un bon bot (src/bots/dodge.gd) et pare ce qu'il n'a pas le temps de quitter : combats
## gagnés, durée, et ce que chaque attaque lui coûte. Pour que les versions d'un boss se vaillent.
## godot --headless --path . -s tools/bench_bosses.gd -- troll|sorcerer|knight_thorns|mist_dragon…
##		[--combats=16 (sans mesurer la cadence)]
const Gen := preload("res://src/world/island_generator.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const BossMoves := preload("res://src/creatures/boss_moves.gd")
const DragonCatalog := preload("res://src/world/dragon_catalog.gd")
const Dodge := preload("res://src/bots/dodge.gd")
const SKILL := 0.5 ## du joueur simulé, de 0 à 1 (dodge.gd)
const PARRY := 0.25 ## si près de l'impact (s), il pare s'il est encore dessous
var data
var hurts := {} ## attaque -> PV perdus par le joueur, dans tous les combats

func _initialize() -> void:
	data = Gen.generate(1)
	var kind := "troll"
	var fights := 0
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--combats="):
			fights = int(a.get_slice("=", 1))
		else:
			kind = a
	# Cette version-là, même si une autre vit sur l'île ; le golem, qui tombe du ciel, prend le dernier repaire.
	if kind in DragonCatalog.KINDS:
		data.dragon.kind = kind
	else:
		var homes: Array = data.lairs.filter(func(lair: Dictionary) -> bool: return kind in lair.spec.bosses)
		(data.lairs[-1] if homes.is_empty() else homes[0]).boss = kind
	if fights == 0:
		fights = 16
		_cadence(kind)
	var wins := 0
	var dur := 0.0
	var time := 0.0
	var hp := 0.0
	var left := 0.0
	for s in fights:
		var r := _fight(kind, s, true)
		time += r.seconds
		if r.won:
			wins += 1
			dur += r.seconds
			hp += r.hp
		left += r.left
	var lost: float = hurts.values().reduce(func(sum: float, each: float) -> float: return sum + each, 0.0)
	print("combat %s : %d/%d victoires, %.1f s, %.0f PV restants ; %.0f PV perdus par minute ; vie du boss restante %.0f %%" % [
			kind, wins, fights, dur / maxi(wins, 1), hp / maxi(wins, 1), lost * 60.0 / time, 100.0 * left / fights])
	var worst := hurts.keys()
	worst.sort_custom(func(a: String, b: String) -> bool: return hurts[a] > hurts[b])
	print("ce qui blesse %s : %.0f PV par combat, dont %s" % [kind, lost / fights, ", ".join(worst.slice(0, 14).map(
			func(m: String) -> String: return "%s %.0f" % [m, hurts[m] / fights]))])
	quit()


## Contre un joueur immortel, à quelques mètres : le temps entre deux attaques.
func _cadence(kind: String) -> void:
	var gaps := []
	var idle := 0.0
	var total := 0.0
	for s in 6:
		var r := _fight(kind, s, false)
		gaps.append_array(r.gaps)
		idle += r.idle
		total += r.seconds
	var mean := 0.0
	for g in gaps:
		mean += g / gaps.size()
	print("cadence %s : %.2f s entre deux annonces (%d), disponible sans attaquer %.0f %%" % [kind, mean, gaps.size(), 100.0 * idle / total])


func _fight(kind: String, s: int, real: bool) -> Dictionary:
	var server := MatchServer.new()
	server.start(data, s + 1, 1)
	var sim = server.sim
	var boss = null
	for c in sim.population.list:
		if c.kind == kind:
			boss = c
		else:
			c.alive = false
			c.span_ticks = 0
	sim.population._cells.clear()
	sim.tick = roundi(100.0 / Rules.TICK)
	sim.time = 100.0
	var turn := 0.0
	var home: Vector2
	if boss == null: # le boss caché : il arrive du ciel une fois son œuf brisé
		sim.dragon.hatch(sim)
		boss = sim.dragon.beast
		home = data.dragon.pos
	else:
		sim.population._cells[boss.cell] = [boss]
		turn = data.lairs[sim.population.bosses.find(boss)].rot
		home = Vector2(boss.pos.x, boss.pos.z)
	var f = sim.fighters[0]
	f.human = false
	var p := home + Vector2.from_angle(turn + s * 0.1) * 6.0
	f.pos = Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y)
	f.weapons[0] = "sword"
	f.active_slot = 0
	f.armor = 3
	f.shield = 2
	var dodge := Dodge.new()
	var zones: Array = [] # celles de la dernière annonce
	var impact := 0.0
	var last := -1.0
	var move := ""
	var gaps := []
	var idle := 0.0
	var blockable := false
	while f.alive and boss.alive and sim.time < (340.0 if real else 160.0):
		var to := Vector2(boss.pos.x - f.pos.x, boss.pos.z - f.pos.z)
		var i = f.intent
		i.aim = Vector3(to.x, 0, to.y).normalized()
		i.attack = false
		i.roll = false
		i.block = false
		i.run = false
		var dir := Vector2.ZERO
		var reach: float = float(Rules.WEAPONS.sword.range) + boss.girth - 0.25
		if to.length() > reach:
			dir = to.normalized()
			i.run = f.stamina > 60.0
		elif f.cooldown < 0.001 and not f.busy() and (not real or (f.stamina > 55.0 and not _under(zones, f))):
			i.attack = true
		i.move_dir = Vector3(dir.x, 0, dir.y)
		if real and dodge.steer(sim, server.nav, f) and not i.roll and blockable and _under(zones, f) \
				and impact - sim.time < PARRY and f.stamina > 10.0: # trop tard pour sortir : il pare
			i.block = true
			i.move_dir = Vector3.ZERO
		if not real:
			f.hp = Rules.MAX_HP
			boss.hp = boss.stats.hp
			i.attack = false
		server.creatures.update()
		var hp: float = f.hp
		sim.step()
		if real and f.hp < hp:
			hurts[move] = float(hurts.get(move, 0.0)) + hp - f.hp
		if not boss.boss.has("cast") and sim.time >= float(boss.boss.get("busy_until", 0.0)):
			idle += Rules.TICK
		for e in sim.events:
			if e.t == "warn" and e.id == boss.id:
				zones = e.zones
				move = e.move
				impact = sim.time + float(e.seconds) + BossMoves.last_delay(e.zones)
				if real:
					dodge.heed(sim, f, SKILL, e.zones, float(e.seconds))
				blockable = not Rules.cause(Moves.MOVES[e.move].cause).get("unblockable", false)
				if last >= 0.0:
					gaps.append(sim.time - last)
				last = sim.time
		if sim.time > impact + Rules.TICK:
			zones = []
	return {"dead": not f.alive, "won": not boss.alive, "seconds": sim.time - 100.0, "hp": f.hp, "left": maxf(boss.hp, 0.0) / boss.stats.hp, "gaps": gaps, "idle": idle}


func _under(zones: Array, f) -> bool:
	return zones.any(func(z: Dictionary) -> bool: return BossMoves.inside(z, f.pos, 0.6))
