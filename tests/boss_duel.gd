extends RefCounted
## Joueurs simulés contre la garnison de la salle du trône, pour mesurer sa difficulté :
## « recul » frappe puis recule sans rien lire au sol ; « esquive » sort des zones
## annoncées (ou roule à travers) et frappe quand le boss reste planté.

const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const Creature := preload("res://src/creatures/creature.gd")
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
static func fight(server: MatchServer, dodges: bool, guards: bool, limit := 170.0, trace := false) -> Dictionary:
	var sim := server.sim
	var f := sim.fighters[0]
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
			if foe == null or f.pos.distance_to(c.pos) < f.pos.distance_to(foe.pos):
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
			if dodges and not caught and c.swing != "" and c.pos.distance_to(f.pos) < 3.2 \
					and f.stamina > 10.0 and not f.busy():
				intent.block = true
				intent.attack = false
				intent.aim = Vector3(c.pos.x - f.pos.x, 0.0, c.pos.z - f.pos.z).normalized()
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
			"left": maxf(lord.hp, 0.0) / float(lord.stats.hp), "hp": f.hp}


static func _room(p: Vector2) -> bool:
	return ThroneHall.inside(p.x, p.y, 0.8)


## [direction, distance] qui sort le plus vite de toutes les zones sans quitter la salle.
static func _way_out(zones: Array, f: Fighter, pos: Vector2) -> Array:
	for step in range(1, 10):
		for k in 16:
			var p := pos + Vector2.from_angle(k * TAU / 16.0) * step
			if _room(p) and not zones.any(func(z: Dictionary) -> bool:
					return BossMoves.inside(z, Vector3(p.x, f.pos.y, p.y), 0.7)):
				return [pos.direction_to(p), float(step)]
	return [-pos.normalized(), 9.0]
