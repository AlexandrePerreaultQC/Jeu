extends SceneTree
## Navigation et comportement des bots.
## godot --headless --path . -s tests/bots_test.gd -- --seeds=1,2,3,4,5 --matches=2

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")
const BotDirector := preload("res://src/bots/bot_director.gd")
const BotBrain := preload("res://src/bots/bot_brain.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const SETUP_LIMIT := 1.5      ## secondes
const IDLE_LIMIT := 60.0      ## secondes sans progrès alors qu'on veut avancer
const IDLE_DIST := 3.0
const MATCH_LIMIT := 1680.0   ## 28 min de jeu

var _errors := ErrorCounter.new()
var _failures := 0
var _started := false


func _process(_delta: float) -> bool:
	if _started:
		# _run s'est interrompu sans appeler quit : erreur de script.
		quit(1)
		return true
	_started = true
	_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	var seeds: Array[int] = [1, 2, 3, 4, 5]
	var matches := 2
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seeds="):
			seeds.clear()
			for s in arg.substr(8).split(",", false):
				seeds.append(s.to_int())
		elif arg.begins_with("--matches="):
			matches = arg.substr(10).to_int()
	for s in seeds:
		var data := IslandGenerator.generate(s)
		_check_navigation(s, data)
		_check_kill(s, data)
	var first := IslandGenerator.generate(seeds[0])
	_check_defence(first)
	_check_charge_answer(first)
	_check_duels(first)
	_check_rails()
	_check_field_loop()
	_check_judgement(first)
	_check_tactics(first)
	_check_deep_water()
	for s in seeds.slice(0, matches):
		_check_match(s, IslandGenerator.generate(s))
	print("RÉSUMÉ : %d île(s), %d échec(s), %d erreur(s) de script" % [
			seeds.size(), _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 and not seeds.is_empty() else 1)


func _fail(message: String) -> void:
	_failures += 1
	print("ÉCHEC " + message)


## Vrai si, depuis la case c, le champ mène à l'arrivée par des pas permis.
func _arrives(nav: NavGrid, field: PackedInt32Array, c: int) -> bool:
	if c < 0 or field[c] < 0:
		return false
	for i in IslandData.N * IslandData.N:
		if field[c] == c:
			return true
		if not nav.can_step(c, field[c]):
			return false
		c = field[c]
	return false


func _check_navigation(s: int, data: IslandData) -> void:
	var start := Time.get_ticks_usec()
	var nav := NavGrid.new()
	nav.setup(data)
	var setup_time := (Time.get_ticks_usec() - start) / 1e6
	if setup_time >= SETUP_LIMIT:
		_fail("île %d : NavGrid.setup en %.2f s" % [s, setup_time])
	var spawn_cells := PackedInt32Array()
	for p in data.spawns:
		spawn_cells.append(nav.nearest_walkable(Vector2(p.x, p.z)))
	var reached := {}
	for v in data.villages:
		var field := nav.field_to(v.pos)
		for i in spawn_cells.size():
			if _arrives(nav, field, spawn_cells[i]):
				reached[i] = true
	if reached.size() != spawn_cells.size():
		_fail("île %d : %d départ(s) sans chemin vers un village" % [s, spawn_cells.size() - reached.size()])
	var court := nav.field_to(Vector2.ZERO)
	for i in spawn_cells.size():
		if court[spawn_cells[i]] >= 0:
			_fail("île %d : la cour est atteinte avant l'ouverture (départ %d)" % [s, i + 1])
			break
	nav.open_gates()
	court = nav.field_to(Vector2.ZERO)
	var lost := 0
	for c in spawn_cells:
		if not _arrives(nav, court, c):
			lost += 1
	if lost > 0:
		_fail("île %d : %d départ(s) sans chemin vers la cour après l'ouverture" % [s, lost])
	print("île %d : NavGrid.setup %.2f s, navigation vérifiée" % [s, setup_time])


## Un bot armé tue une cible immobile à 12 m (et à 35 m à l'arc), en terrain dégagé, sans
## l'aide de la brume.
func _check_kill(s: int, data: IslandData) -> void:
	# La dernière : un arc de loin, où il faut bander et compenser la chute.
	for case: Array in [["sword", 12.0], ["bow", 12.0], ["bow", 35.0]]:
		var weapon: String = case[0]
		var gap: float = case[1]
		var sim := MatchSim.new()
		sim.setup(data, s, 1)
		var nav := NavGrid.new()
		nav.setup(data)
		var director := BotDirector.new()
		director.setup(sim, nav)
		for f in sim.fighters:
			if f.id > 2:
				f.alive = false
		# Le compte des vivants reste à 50 : à 2, les portes s'ouvriraient et la brume finale,
		# non le bot, userait la cible.
		for id: int in sim.loot.keys():
			sim.remove_loot(id)
		# Ni faune ni habitants : une bête qui attaque le bot ou un passant sur la ligne de tir
		# ferait juger autre chose que son combat contre la cible.
		for c in sim.population.list.duplicate():
			sim.population.remove(c)
		# Dans l'intérieur, entre un départ et le centre : la
		# première paire de points qui se voient, en terrain dégagé.
		var from := Vector3.INF
		var to := Vector3.INF
		for spawn in data.spawns:
			var at := spawn * 0.45
			at.y = sim.ground.ground_y(at.x, at.z)
			for k in 16:
				var p := at + Vector3(gap, 0, 0).rotated(Vector3.UP, k * TAU / 16.0)
				p.y = sim.ground.ground_y(p.x, p.z)
				if sim.ground.is_free(at.x, at.z) \
						and nav.straight_clear(Vector2(at.x, at.z), Vector2(p.x, p.z)) \
						and sim.ground.line_clear(at + Vector3.UP * 1.4, p + Vector3.UP * 1.4):
					from = at
					to = p
					break
			if from != Vector3.INF:
				break
		# Portes marquées ouvertes, de jour et après la trêve : le bot voit à pleine portée, et
		# la brume, à 1 000 m, ne gagne ces points qu'après les 60 s du cas.
		sim.tick = roundi(100.0 / Rules.TICK)
		sim.time = sim.tick * Rules.TICK
		sim.gate_time = sim.time
		var target := sim.fighters[0]
		var bot := sim.fighters[1]
		target.pos = to
		bot.pos = from
		bot.weapons[0] = weapon
		bot.active_slot = 0
		bot.arrows = 40
		for i in int(60.0 / Rules.TICK):
			# Temps clair : ce cas juge le combat du bot, pas le brouillard de l'île.
			sim.sky.rain = 0.0
			sim.sky.fog = 0.0
			director.update()
			sim.step()
			if not target.alive:
				break
		if target.alive:
			_fail("île %d : cible immobile à %.0f m encore à %.0f PV après 60 s (%s)" % [
					s, gap, target.hp, weapon])


## Partie réduite à deux combattants face à face, sur une plage dégagée.
func _arena(data: IslandData, match_seed: int, humans: int, gap: float,
		from := Vector3.INF) -> Dictionary:
	var sim := MatchSim.new()
	sim.setup(data, match_seed, humans)
	var nav := NavGrid.new()
	nav.setup(data)
	var director := BotDirector.new()
	director.setup(sim, nav)
	for f in sim.fighters:
		if f.id > 2:
			f.alive = false
	sim.alive_count = 2
	for id: int in sim.loot.keys():
		sim.remove_loot(id)
	if from == Vector3.INF:
		from = data.spawns[0]
	var to := from
	for k in 16:
		var p := from + Vector3(gap, 0, 0).rotated(Vector3.UP, k * TAU / 16.0)
		if nav.straight_clear(Vector2(from.x, from.z), Vector2(p.x, p.z)) \
				and sim.ground.line_clear(from + Vector3.UP * 1.4,
						Vector3(p.x, sim.ground.ground_y(p.x, p.z) + 1.4, p.z)):
			to = Vector3(p.x, sim.ground.ground_y(p.x, p.z), p.z)
			break
	sim.fighters[0].pos = from
	sim.fighters[1].pos = to
	# La trêve est passée.
	sim.tick = 400
	sim.time = 20.0
	return {"sim": sim, "director": director, "from": from, "to": to}


## Un attaquant fictif répète ses coups : les bots gardent, roulent et parent dans
## les fourchettes, et arrêtent la dague moins souvent que la hache.
func _check_defence(data: IslandData) -> void:
	var stopped := {}
	for weapon: String in ["dagger", "sword", "axe"]:
		var total := {"swings": 0, "guard": 0, "roll": 0, "parry": 0}
		var seen := {"attacks": 0, "guard": 0, "roll": 0, "parry": 0}
		for duel in 40:
			var arena := _arena(data, duel + 1, 1, 1.5)
			var sim: MatchSim = arena.sim
			var attacker := sim.fighters[0]
			var bot := sim.fighters[1]
			attacker.weapons[0] = weapon
			bot.weapons[0] = "sword"
			bot.shield = 1
			for swing in 8:
				for f: MatchSim.Fighter in [attacker, bot]:
					f.pos = arena.from if f == attacker else arena.to
					f.hp = 100.0
					f.stamina = 100.0
					f.stagger_left = 0.0
					f.roll_left = 0.0
				attacker.intent.aim = (arena.to - arena.from).normalized()
				var started := false
				var outcome := ""
				var hurt := false
				for i in 40:
					attacker.intent.attack = not started
					attacker.stamina = 100.0
					bot.hp = 100.0
					attacker.hp = 100.0
					arena.director.update()
					# Le bot ne riposte pas : on ne mesure que sa défense.
					bot.intent.attack = false
					sim.step()
					for e: Dictionary in sim.events:
						if e.t == "attack" and e.id == attacker.id:
							started = true
							seen.attacks += 1
						elif e.t == "roll" and e.id == bot.id:
							outcome = "roll"
						elif e.t == "hurt" and e.id == bot.id:
							hurt = true
						elif e.t == "blocked" and e.id == bot.id:
							outcome = "parry" if e.parry else "guard"
				# Une roulade partie trop tard n'a rien arrêté.
				if outcome != "" and not (outcome == "roll" and hurt):
					seen[outcome] += 1
			var brain: RefCounted = arena.director.brains[bot.id]
			for key: String in total:
				total[key] += brain.decisions[key]
		if total.swings < 200 or seen.attacks < 200:
			_fail("défense contre %s : %d coups vus, %d partis" % [weapon, total.swings, seen.attacks])
			continue
		var share := func(n: int) -> float: return float(n) / total.swings
		var guard: float = share.call(total.guard)
		var roll: float = share.call(total.roll)
		var parry: float = share.call(total.parry)
		if guard < 0.30 or guard > 0.55 or roll < 0.10 or roll > 0.25 or parry > 0.10:
			_fail("décisions contre %s hors fourchettes : garde %.2f, roulade %.2f, parade %.2f"
					% [weapon, guard, roll, parry])
		var parried: float = float(seen.parry) / seen.attacks
		if parried > 0.12:
			_fail("parades réussies contre %s : %.2f" % [weapon, parried])
		stopped[weapon] = float(seen.guard + seen.roll + seen.parry) / seen.attacks
		print("défense contre %s : décisions %.2f/%.2f/%.2f, effets garde %d, roulade %d, parade %d sur %d"
				% [weapon, guard, roll, parry, seen.guard, seen.roll, seen.parry, seen.attacks])
	# Le socle seul ne garde ni ne roule : la comparaison attend les règles.
	if stopped.get("axe", 0.0) > 0.0 and stopped.get("dagger", 1.0) >= stopped.axe:
		_fail("la dague est arrêtée aussi souvent que la hache")


## Face à une charge tenue 1,2 s, les bots gardent, reculent ou l'interrompent.
func _check_charge_answer(data: IslandData) -> void:
	var seen := {"blocked": 0, "broken": 0, "back": 0}
	for duel in 30:
		var arena := _arena(data, duel + 1, 1, 1.5)
		var sim: MatchSim = arena.sim
		var attacker := sim.fighters[0]
		var bot := sim.fighters[1]
		attacker.weapons[0] = "sword"
		bot.weapons[0] = "sword"
		for i in 10:
			arena.director.update()
			bot.intent.attack = false
			sim.step()
		bot.pos = arena.to
		bot.stamina = 100.0
		bot.swing = ""
		attacker.intent.aim = (arena.to - arena.from).normalized()
		var outcome := ""
		var back := false
		for i in 40:
			attacker.intent.attack = i < 24
			attacker.intent.hold = i < 24
			attacker.hp = 100.0
			attacker.stamina = 100.0
			arena.director.update()
			sim.step()
			back = back or (attacker.charge >= 0.0 and bot.pos.distance_to(attacker.pos) > 2.6)
			for e: Dictionary in sim.events:
				if outcome == "" and e.t == "blocked" and e.id == bot.id:
					outcome = "blocked"
				elif outcome == "" and e.t == "charge_cancel" and e.id == attacker.id:
					outcome = "broken"
		if outcome == "" and back:
			outcome = "back"
		if outcome != "":
			seen[outcome] += 1
	print("réponses à la charge sur 30 : %s" % [seen])
	if seen.blocked < 4 or seen.broken < 1 or seen.back < 1:
		_fail("les bots répondent mal à la charge : %s" % [seen])


## La grille ne propose aucun pas au travers d'un muret, plus mince qu'une case.
func _check_rails() -> void:
	for s: int in [29, 43]:
		var data := IslandGenerator.generate(s)
		var nav := NavGrid.new()
		nav.setup(data)
		var bad := 0
		var near := 0
		for c in IslandData.N * IslandData.N:
			if not nav.decks.touches(c) or not nav.is_walkable(c):
				continue
			for to: int in [c + 1, c + IslandData.N]:
				if not nav.can_step(c, to):
					continue
				near += 1
				var a := data.cell_pos(c)
				var b := data.cell_pos(to)
				for i in range(1, 17):
					var p := a.lerp(b, i / 16.0)
					if not nav.decks.is_free(p.x, p.y, data.height_at(p.x, p.y)):
						bad += 1
						break
		if near == 0 or bad > 0:
			_fail("île %d : %d pas au travers d'un muret sur %d" % [s, bad, near])
	# Les deux endroits où un bot restait planté jusqu'à la brume.
	for spot: Array in [[43, Vector2(0, -328), Vector2(0, -324)],
			[29, Vector2(176, -356), Vector2(176, -352)]]:
		var nav := NavGrid.new()
		nav.setup(IslandGenerator.generate(spot[0]))
		if nav.straight_clear(spot[1], spot[2]):
			_fail("île %d : ligne droite au travers d'un muret en %s" % [spot[0], spot[1]])


## Sur le champ partagé, deux cases voisines se renvoyaient un bot sans fin.
func _check_field_loop() -> void:
	var data := IslandGenerator.generate(23)
	var nav := NavGrid.new()
	nav.setup(data)
	nav.open_gates()
	var field := nav.field_to(Vector2.ZERO)
	var brain := BotBrain.new()
	var start := Vector2(13.7, -479.4)
	var pos := start
	brain._goal = Vector2.ZERO
	for i in 40:
		var next := brain._field_step(nav, field, pos)
		if next == Vector2.INF:
			break
		pos = pos.move_toward(next, 1.5)
	if pos.distance_to(start) < 30.0:
		_fail("champ : le bot tourne sur place (%.1f m en 60 m de marche)" % pos.distance_to(start))


## Brume, butin hors zone, poursuite sans fin, détour et soin adverse.
func _check_judgement(data: IslandData) -> void:
	var arena := _arena(data, 1, 0, 10.0)
	var sim: MatchSim = arena.sim
	var nav: NavGrid = arena.director.nav
	arena.director.update()
	var f := sim.fighters[0]
	var foe := sim.fighters[1]
	var brain: BotBrain = arena.director.brains[f.id]
	var pos := Vector2(f.pos.x, f.pos.z)

	for radius: float in [600.0, 40.0, 28.0, 8.0]:
		sim.mist = {"radius": radius, "next_radius": radius}
		if brain._safe_radius(sim, pos) >= radius:
			_fail("brume à %.0f m : un bot se croit à l'abri à %.0f m"
					% [radius, brain._safe_radius(sim, pos)])

	# Un objet au-delà du rayon sûr : sinon aller-retour entre lui et la brume.
	sim.loot.clear()
	sim._loot_cells.clear()
	var at := pos + pos.normalized() * 6.0
	sim.add_loot("armor", "", 3, Vector3(at.x, sim.ground.ground_y(at.x, at.y), at.y))
	if brain._pick_loot(sim, nav, pos, pos.length() + 2.0):
		_fail("butin visé hors de la zone sûre")
	if not brain._pick_loot(sim, nav, pos, pos.length() + 20.0):
		_fail("butin ignoré dans la zone sûre")

	brain._enemy = foe
	sim.time = 100.0
	f.last_hurt_time = -1000.0
	foe.last_hurt_time = -1000.0
	for i in ceili(BotBrain.CHASE_GIVE_UP) + 3:
		sim.time += 1.0
		brain._watch_chase(sim, 8.0)
	if not brain._gave_up(sim, foe):
		_fail("poursuite sans un coup jamais abandonnée")
	f.last_hurt_by = foe.id
	f.last_hurt_time = sim.time
	if brain._gave_up(sim, foe):
		_fail("frappé par celui qu'il avait laissé, il ne riposte pas")

	# Coincé, il suit son détour au lieu de reprendre aussitôt le champ.
	brain._path = PackedVector2Array([pos + Vector2(8, 0)])
	brain._path_at = 0
	brain._move = BotBrain.Move.PATH
	brain._detour_until = sim.time + 3.0
	brain._go_center(sim, nav, pos)
	if brain._move != BotBrain.Move.PATH:
		_fail("détour remplacé par le champ")

	# Un adversaire qui se soigne : on frappe, même sans garder de quoi rouler.
	brain._winded = true
	f.stamina = float(Rules.WEAPONS.sword.cost) + 1.0
	foe.hp = 100.0
	foe.heal_left = 0.0
	if brain._spends(sim, "sword"):
		_fail("essoufflé, il frappe sans ouverture")
	foe.heal_left = 2.0
	if not brain._spends(sim, "sword"):
		_fail("le soin adverse n'est pas saisi")


## Les ruses (src/bots/tactics.gd) : faire face quand on est rattrapé, rompre contre plusieurs,
## se cacher, et rien de tout cela pour un bot sans ruse.
func _check_tactics(data: IslandData) -> void:
	var arena := _arena(data, 1, 0, 3.0)
	var sim: MatchSim = arena.sim
	var nav: NavGrid = arena.director.nav
	arena.director.update()
	var f := sim.fighters[0]
	var foe := sim.fighters[1]
	var brain: BotBrain = arena.director.brains[f.id]
	var pos := Vector2(f.pos.x, f.pos.z)
	brain.tactics.on_hurt(sim, foe.id, true)
	brain.tactics.on_hurt(sim, foe.id, true)
	if not brain.tactics.at_bay(sim):
		_fail("frappé deux fois en fuyant, il ne fait pas face")
	# Deux assaillants et peu de vie : il rompt.
	sim.fighters[2].alive = true
	sim.fighters[2].pos = f.pos
	f.hp = 20.0
	brain.tactics.on_hurt(sim, 3, false)
	if not brain.tactics.wants_out(sim, brain, nav, pos, 3.0, foe, 1000.0):
		_fail("à un contre deux et presque mort, il ne rompt pas")
	var patch: Vector3 = Vector3(data.bushes[0].pos)
	if sim.ground.covers_near(Vector2(patch.x, patch.z), 1.0).is_empty():
		_fail("aucune cachette trouvée sur un buisson")
	brain.tactics.active = false
	if brain.tactics.wants_out(sim, brain, nav, pos, 3.0, foe, 1000.0) \
			or brain.tactics.way_in(sim, nav, pos, Vector2(foe.pos.x, foe.pos.z), 3.0, foe, 1.0) \
					!= Vector2(foe.pos.x, foe.pos.z):
		_fail("un bot sans ruse ruse quand même")


## À la nage, un cheval à portée ne se monte pas : le bot restait à côté.
func _check_deep_water() -> void:
	var data := IslandGenerator.generate(39)
	var sim := MatchSim.new()
	sim.setup(data, 39, 0)
	var nav := NavGrid.new()
	nav.setup(data)
	var f := sim.fighters[0]
	f.pos = Vector3(372.0, -1.262, 671.8)
	var horse: MatchSim.Fighter = sim.population.add(sim, "pony", Vector2(373.0, 671.7), 0, -1)
	horse.pos.y = f.pos.y
	var brain := BotBrain.new()
	var director := BotDirector.new()
	director.setup(sim, nav)
	brain.setup(sim, f, director)
	if brain._find_horse(sim, nav, Vector2(f.pos.x, f.pos.z)):
		_fail("monture inaccessible depuis l'eau gardée pour but")


## Un point dégagé à 250 m du centre, loin de la brume.
func _open_ground(data: IslandData) -> Vector3:
	var sim := MatchSim.new()
	sim.setup(data, 1, 0)
	var nav := NavGrid.new()
	nav.setup(data)
	for k in 64:
		var p := Vector2.from_angle(k * TAU / 64.0) * 250.0
		var clear := true
		for side in 8:
			clear = clear and nav.straight_clear(p, p + Vector2.from_angle(side * TAU / 8.0) * 12.0)
		if clear:
			return Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y)
	return data.spawns[0]


## Deux bots armés : aucun duel de plus de 90 s.
func _check_duels(data: IslandData) -> void:
	var sets := [["sword", "bow"], ["axe", ""], ["spear", ""], ["dagger", "crossbow"], ["sword", ""]]
	var longest := 0.0
	var ground := _open_ground(data)
	for duel in 20:
		var arena := _arena(data, duel + 1, 0, 8.0, ground)
		var sim: MatchSim = arena.sim
		for f: MatchSim.Fighter in [sim.fighters[0], sim.fighters[1]]:
			var kit: Array = sets[(duel + f.id * (1 + duel / 5)) % sets.size()]
			f.weapons[0] = kit[0]
			f.weapons[1] = kit[1]
			f.shield = duel % 3
			f.arrows = 12
		# Passé le début de partie, où un bot blessé rompt le combat.
		sim.tick = roundi((BotBrain.BOLD_AFTER + 20.0) / Rules.TICK)
		sim.time = sim.tick * Rules.TICK
		# À deux, les portes s'ouvriraient et la brume finale chasserait les bots :
		# la partie croit qu'ils sont encore cinquante.
		sim.alive_count = Rules.FIGHTERS
		var start := sim.time
		var over := false
		while not over and sim.time - start < 90.0:
			arena.director.update()
			sim.step()
			over = not sim.fighters[0].alive or not sim.fighters[1].alive
		longest = maxf(longest, sim.time - start)
		if not over:
			_fail("duel %d sans vainqueur après 90 s (%.0f et %.0f PV)"
					% [duel, sim.fighters[0].hp, sim.fighters[1].hp])
	print("duels : 20 joués, le plus long %.0f s" % longest)


func _check_match(s: int, data: IslandData) -> void:
	var sim := MatchSim.new()
	sim.setup(data, s, 0)
	var nav := NavGrid.new()
	nav.setup(data)
	var director := BotDirector.new()
	director.setup(sim, nav)
	var anchors := {}   # id -> [position, instant]
	var worst := 0.0
	var causes := {"armes": 0, "brume": 0}
	var spent := 0
	var peak := 0
	var ticks := 0
	while sim.winner_id == 0 and sim.time < MATCH_LIMIT:
		var before := Time.get_ticks_usec()
		director.update()
		var cost := Time.get_ticks_usec() - before
		spent += cost
		peak = maxi(peak, cost)
		ticks += 1
		for f in sim.fighters:
			if not f.alive:
				continue
			var a: Array = anchors.get(f.id, [])
			if a.is_empty() or f.intent.move_dir.length() < 0.1 or f.pos.distance_to(a[0]) > IDLE_DIST:
				anchors[f.id] = [f.pos, sim.time]
			elif sim.time - a[1] > IDLE_LIMIT:
				_fail("île %d, partie %d : bot %d sans progrès depuis %.0f s en %s (%.0f s)" % [
						s, s, f.id, IDLE_LIMIT, f.pos, sim.time])
				anchors[f.id] = [f.pos, sim.time]
			else:
				worst = maxf(worst, sim.time - a[1])
		sim.step()
		for e in sim.events:
			if e.t == "died":
				causes["brume" if e.cause == "mist" else "armes"] += 1
	if sim.winner_id == 0:
		_fail("île %d, partie %d : pas de gagnant après %.0f s" % [s, s, sim.time])
	print("île %d, partie %d : gagnant %d en %.0f s, portes %.0f s, morts %d par arme et %d par brume, "
			% [s, s, sim.winner_id, sim.time, sim.gate_time, causes.armes, causes.brume]
			+ "bots %.2f ms par tic (pire %.1f ms), pire surplace %.0f s" % [
			spent / 1000.0 / ticks, peak / 1000.0, worst])
