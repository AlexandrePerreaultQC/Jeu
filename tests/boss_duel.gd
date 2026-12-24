extends RefCounted
## Joueurs simulés contre la garnison de la salle du trône, pour mesurer sa difficulté :
## « recul » frappe puis recule sans rien lire au sol ; « esquive » sort des zones
## annoncées (ou roule à travers) et frappe quand le boss reste planté.

const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const BossMoves := preload("res://src/creatures/boss_moves.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const ThroneHall := preload("res://src/world/throne_hall.gd")
const MatchServer := preload("res://src/net/match_server.gd")

const REACT := 0.25       ## délai avant de répondre à une annonce
const ROLL_LAST := 0.22   ## encore dans la zone si près de l'impact : roulade
static var kept := 42.0      ## endurance sous laquelle l'esquiveur ne frappe plus


## Une partie aux portes ouvertes, avec un seul combattant équipé (épée, cuirasse, bouclier)
## devant le trône ; un second reste loin, pour que la partie continue.
static func arena(data: RefCounted, match_seed: int) -> MatchServer:
	var server := MatchServer.new()
	server.start(data, match_seed + 1, 2)
	var sim := server.sim
	for f in sim.fighters:
		f.alive = f.id <= 2
	sim.alive_count = 2
	sim.tick = roundi(100.0 / Rules.TICK)
	sim.time = 100.0
	sim.gate_time = sim.time
	sim.ground.gates_open = true
	server.nav.open_gates()
	var other := sim.fighters[1]
	other.pos = Vector3(32.0, sim.ground.ground_y(32.0, 32.0), 32.0)
	var f := sim.fighters[0]
	f.human = false
	var p := ThroneHall.threshold()
	f.pos = Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y)
	f.weapons[0] = "sword"
	f.active_slot = 0
	f.armor = 2
	f.shield = 1
	return server


static func garrison(sim: MatchSim) -> Array[Creature]:
	var out: Array[Creature] = []
	for c in sim.population.list:
		if c.alive and c.stats.has("domain"):
			out.append(c)
	return out


## Joue jusqu'à la mort de l'un ou de tous les adversaires. guards : faux, le seigneur seul.
## Rend {won, seconds, left (part de vie restante du seigneur), hp}.
static func fight(server: MatchServer, dodges: bool, guards: bool, limit := 170.0, trace := false, guards_first := false, heals := false) -> Dictionary:
	var sim := server.sim
	var f := sim.fighters[0]
	if heals: # ce qu'un joueur bien préparé porte sur lui
		f.supplies["bandage"] = 3
		f.supplies["potion"] = 1
	var lord: Creature = null
	for c in garrison(sim):
		if c.kind == "lord":
			lord = c
		elif not guards:
			sim.population.remove(c)
	var start := sim.time
	var zones: Array = []
	var blockable := false
	var impact := 0.0
	var react := 0.0
	var side := 1.0
	while f.alive and sim.winner_id == 0 and not garrison(sim).is_empty() and sim.time - start < limit:
		var foe: Creature = null
		for c in garrison(sim):
			if foe == null or (guards_first and foe.kind == "lord" and c.kind != "lord") \
					or (f.pos.distance_to(c.pos) < f.pos.distance_to(foe.pos)
					and not (guards_first and c.kind == "lord" and foe.kind != "lord")):
				foe = c
		var to := Vector2(foe.pos.x - f.pos.x, foe.pos.z - f.pos.z)
		var reach: float = float(Rules.WEAPONS[f.weapon()].range) + foe.girth - 0.25
		var pos := Vector2(f.pos.x, f.pos.z)
		var intent := f.intent
		intent.aim = Vector3(to.x, 0.0, to.y).normalized()
		intent.attack = false
		intent.run = not dodges # qui lit le boss ménage son souffle pour esquiver
		intent.roll = false
		intent.block = false
		var dir := Vector2.ZERO
		var caught: bool = dodges and not zones.is_empty() and sim.time >= react \
				and zones.any(func(z: Dictionary) -> bool: return BossMoves.inside(z, f.pos, 0.7))
		if caught:
			intent.run = true
		if caught:
			var out := _way_out(zones, f, pos)
			dir = out[0]
			# Trop juste pour en sortir en courant : on roule, ou à défaut on bloque.
			var short: bool = out[1] > (impact - sim.time) * Rules.RUN_SPEED * 0.8
			if (short or impact - sim.time <= ROLL_LAST) and f.stamina >= Rules.ROLL_COST:
				intent.roll = true
				intent.roll_dir = Vector3(dir.x, 0.0, dir.y)
			elif short and blockable and f.stamina > 10.0:
				intent.block = true
				intent.aim = Vector3(to.x, 0.0, to.y).normalized()
				dir = Vector2.ZERO
		elif f.cooldown > 0.25 and not f.busy():
			# Le coup est donné : on recule, face à lui.
			dir = -to.normalized() if to.length() < 6.0 else Vector2.ZERO
			if not _room(pos + dir * 2.0):
				dir = dir.rotated(PI * 0.5 * side)
				if not _room(pos + dir * 2.0):
					side = -side
		elif to.length() > reach:
			dir = to.normalized()
		elif f.cooldown < 0.001 and not f.busy() and (not dodges or f.stamina >= kept):
			# L'esquiveur garde de quoi rouler avant de frapper, sauf entre deux annonces.
			intent.attack = true
		# Le coup d'épée d'un garde se lit à son élan : on lève le bouclier.
		for c in garrison(sim):
			if dodges and not caught and f.heal_left <= 0.0 and c.swing != "" and c.pos.distance_to(f.pos) < 3.2 \
					and f.stamina > 10.0 and not f.busy():
				intent.block = true
				intent.attack = false
				intent.aim = Vector3(c.pos.x - f.pos.x, 0.0, c.pos.z - f.pos.z).normalized()
		if heals and f.heal_left > 0.0: # soin en cours : ne pas l'annuler en frappant
			intent.attack = false
		elif heals and not caught and f.hp < Rules.MAX_HP - 45.0 and Rules.bag_count(f.supplies) > 0 \
				and not f.busy():
			intent.heal = true
			intent.attack = false
		intent.move_dir = Vector3(dir.x, 0.0, dir.y)
		if dir != Vector2.ZERO and caught and not intent.block:
			intent.aim = Vector3(dir.x, 0.0, dir.y).normalized()
		server.creatures.update()
		sim.step()
		if trace:
			for e: Dictionary in sim.events:
				if e.t in ["warn", "hurt", "blocked"] or (e.t == "attack" and e.id == f.id):
					var l := Vector2(lord.pos.x, lord.pos.z)
					print("%.2f %s %s hp %.0f st %.0f gap %.1f pos %s block %s roll %.2f" % [sim.time, e.t,
							e.get("move", e.get("amount", "")), f.hp, f.stamina, l.distance_to(pos), pos, f.guard, f.roll_left])
		for e: Dictionary in sim.events:
			if e.t == "warn" and dodges:
				zones = e.zones
				impact = sim.time + float(e.seconds)
				react = sim.time + REACT
				blockable = not Rules.cause(Moves.MOVES[e.move].cause).get("unblockable", false) \
						and e.move != "lord_charge"
		if sim.time > impact + Rules.TICK:
			zones = []
	return {"won": f.alive and lord.hp <= 0.0 and garrison(sim).is_empty(), "seconds": sim.time - start,
			"left": maxf(lord.hp, 0.0) / float(lord.stats.hp), "hp": f.hp,
			"used": 4 - Rules.bag_count(f.supplies) if heals else 0}


## Le va-et-vient au seuil : avancer jusqu'à z = inside_z pour frapper ou tirer, ressortir
## jusqu'à z = out_z entre deux coups ; sort aussi des zones annoncées. Rend {won, left, hp,
## hits (coups portés), lowest (vie la plus basse du seigneur)}.
static func peek(server: MatchServer, weapon: String, inside_z: float, out_z: float,
		guards: bool, limit := 240.0) -> Dictionary:
	var sim := server.sim
	var f := sim.fighters[0]
	f.weapons[0] = weapon
	f.arrows = 200
	f.pos = Vector3(0.0, sim.ground.ground_y(0.0, out_z), out_z)
	var lord: Creature = null
	for c in garrison(sim):
		if c.kind == "lord":
			lord = c
		elif not guards:
			sim.population.remove(c)
	var ranged: bool = Rules.WEAPONS[weapon].speed > 0.0
	var start := sim.time
	var zones: Array = []
	var impact := 0.0
	var react := 0.0
	var until := 0.0 # la flèche est en vol jusque-là
	var lowest: float = lord.hp
	var hits := 0
	while f.alive and lord.alive and sim.time - start < limit:
		var target := lord
		if not ranged:
			for c in garrison(sim):
				if c.pos.distance_to(f.pos) < target.pos.distance_to(f.pos):
					target = c
		var to := target.pos - f.pos
		var flat := Vector2(to.x, to.z)
		var intent := f.intent
		var aim: Vector3 = target.pos + Vector3.UP * 1.3 - (f.pos + Vector3.UP * Rules.SHOT_HEIGHT)
		intent.aim = aim.normalized() if ranged else Vector3(to.x, 0.0, to.z).normalized()
		intent.attack = false
		intent.roll = false
		intent.run = false
		var danger: bool = not zones.is_empty() and sim.time >= react \
				and zones.any(func(z: Dictionary) -> bool: return BossMoves.inside(z, f.pos, 0.6))
		var ready: bool = f.cooldown < 0.001 and not f.busy() and not danger and f.stamina > 25.0
		var goal := out_z
		if ranged:
			var there: bool = absf(f.pos.z - inside_z) < 0.15
			if f.draw >= 0.0:
				intent.attack = f.draw < 1.0
				goal = inside_z
				if not intent.attack:
					until = sim.time + flat.length() / float(Rules.WEAPONS[weapon].speed) + 0.15
			elif sim.time < until:
				goal = inside_z
			elif ready:
				goal = inside_z
				if there:
					intent.attack = true
					if not Rules.can_draw(weapon):
						until = sim.time + flat.length() / float(Rules.WEAPONS[weapon].speed) + 0.15
		else:
			var reach: float = float(Rules.WEAPONS[weapon].range) + target.girth - 0.2
			var close := Vector2(target.pos.x - f.pos.x, target.pos.z - inside_z).length() < reach
			if f.swing != "" or (ready and close):
				goal = inside_z
				intent.attack = f.swing == "" and absf(f.pos.z - inside_z) < 0.4
			elif zones.is_empty() and f.stamina > 60.0:
				goal = inside_z - 0.8 # amorcer : se faire voir
		if danger:
			goal = maxf(out_z, 27.0)
			intent.run = true
		var dz := goal - f.pos.z
		intent.run = intent.run or out_z > 20.0
		intent.move_dir = Vector3(0, 0, clampf(dz / 0.3, -1.0, 1.0)) if absf(dz) > 0.05 else Vector3.ZERO
		if danger and impact - sim.time <= ROLL_LAST and f.stamina >= Rules.ROLL_COST:
			intent.roll = true
			intent.roll_dir = Vector3(0, 0, 1)
		server.creatures.update()
		sim.step()
		lowest = minf(lowest, lord.hp)
		for e: Dictionary in sim.events:
			if e.t == "hurt" and e.get("by", 0) == f.id:
				hits += 1
			if e.t == "warn":
				zones = e.zones
				impact = sim.time + float(e.seconds)
				react = sim.time + REACT
		if sim.time > impact + Rules.TICK:
			zones = []
	return {"won": not lord.alive, "left": maxf(lord.hp, 0.0) / float(lord.stats.hp), "hp": f.hp,
			"hits": hits, "lowest": maxf(lowest, 0.0) / float(lord.stats.hp)}


## Une place de la salle d'où ses coups portent : un bon joueur ne recule pas vers la porte.
static func _room(p: Vector2) -> bool:
	return ThroneHall.inside(p.x, p.y, 0.8) \
			and ThroneHall.entered(p.x, p.y, float(Catalog.KINDS.lord.entry) + 0.5)


## [direction, distance] qui sort le plus vite de toutes les zones sans quitter la salle.
static func _way_out(zones: Array, f: Fighter, pos: Vector2) -> Array:
	for step in range(1, 10):
		for k in 16:
			var p := pos + Vector2.from_angle(k * TAU / 16.0) * step
			if _room(p) and not zones.any(func(z: Dictionary) -> bool:
					return BossMoves.inside(z, Vector3(p.x, f.pos.y, p.y), 0.7)):
				return [pos.direction_to(p), float(step)]
	return [-pos.normalized(), 9.0]
