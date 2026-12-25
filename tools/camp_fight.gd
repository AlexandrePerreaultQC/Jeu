extends RefCounted
## Un combat simulé : un joueur simple, seul contre un camp de bandits. Sert à
## tools/bench_camps.gd et à tests/places_test.gd.
##
## Au corps à corps, il marche sur le plus proche, frappe à portée et lève sa garde vers qui
## arme un coup, REACTION secondes après. À l'arc, il tire de loin et s'enfuit en courant
## quand on approche. Sans soin. Une victoire : tous les bandits morts, lui debout.

const IslandData := preload("res://src/world/island_data.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Fighter := preload("res://src/game/fighter.gd")

const PROFILES := {
	"moyen": {"weapon": "sword", "armor": 1, "shield": 1, "arrows": 0},
	"equipe": {"weapon": "sword", "armor": 2, "shield": 2, "arrows": 0},
	"archer": {"weapon": "bow", "armor": 1, "shield": 0, "arrows": Rules.MAX_ARROWS},
}
const START := 100.0      ## secondes : la trêve est finie, il fait jour
const REACTION := 0.2     ## secondes avant de lever la garde
const LIMIT := 90.0       ## au-delà, ni gagné ni perdu
const START_OUT := 22.0   ## départ devant le camp
const ARCHER_OUT := 45.0
const FLEE_UNDER := 18.0  ## l'archer détale quand on approche plus près...
const FLEE_UNTIL := 30.0  ## ... et s'arrête à cette distance pour tirer


## Un combat : {won, lost, killed, crew, harm}.
static func fight(data: IslandData, place: Dictionary, match_seed: int, kit: Dictionary,
		overrides := {}) -> Dictionary:
	var server := MatchServer.new()
	server.start(data, match_seed, 1)
	var sim := server.sim
	var crew: Array = []
	for c in sim.population.list:
		if c.stats.get("outlaw", false) and c.home.distance_to(place.pos) < 16.0:
			crew.append(c)
			var changes: Dictionary = overrides.get(c.kind, {})
			if not changes.is_empty():
				c.stats = c.stats.duplicate(true)
				for path: String in changes:
					var at: Dictionary = c.stats
					var keys := path.split(".")
					for k in keys.size() - 1:
						at = at.get_or_add(keys[k], {})
					at[keys[-1]] = changes[path]
				c.hp = c.stats.hp
				c.pace = c.stats.pace
				c.strength = c.stats.strength
				c.tempo = c.stats.get("swing", {})
		else:
			sim.population.remove(c)
	for other in sim.fighters:
		other.alive = other.id <= 2
	sim.fighters[1].pos = Vector3(-place.pos.x, 0, -place.pos.y).limit_length(500.0)
	sim.tick = roundi(START / Rules.TICK)
	sim.time = START
	var home: Dictionary = {}
	for candidate: Dictionary in sim.ground.homes.list:
		if candidate.index == place.building:
			home = candidate
	var f := sim.fighters[0]
	f.weapons = [kit.weapon, ""]
	f.armor = kit.armor
	f.shield = kit.shield
	f.arrows = kit.arrows
	var archer: bool = Rules.WEAPONS[kit.weapon].speed > 0.0
	var front: Vector2 = ((home.outside as Vector2) - (home.inside as Vector2)).normalized()
	var out := ARCHER_OUT if archer else START_OUT
	var start: Vector2 = home.outside + front * out
	f.pos = Vector3(start.x, sim.ground.ground_y(start.x, start.y), start.y)
	var seen_swing := {} ## bandit -> instant où son élan a commencé
	var fleeing := false
	var harm := 0.0
	var end := START + LIMIT
	while sim.time < end and f.alive and crew.any(func(c: Fighter) -> bool: return c.alive):
		var target: Fighter = null
		var near := INF
		var threat: Fighter = null
		for c: Fighter in crew:
			if not c.alive:
				seen_swing.erase(c.id)
				continue
			var gap := f.pos.distance_to(c.pos)
			if gap < near:
				target = c
				near = gap
			if c.swing == "":
				seen_swing.erase(c.id)
			else:
				if not seen_swing.has(c.id):
					seen_swing[c.id] = sim.time
				if gap < 3.5 and sim.time - float(seen_swing[c.id]) >= REACTION and (threat == null
						or c.windup_left < threat.windup_left):
					threat = c
		var to := target.pos - f.pos
		var aim := to.normalized()
		var goal := Vector2.INF
		var attack := false
		var block := false
		var run := false
		var here := Vector2(f.pos.x, f.pos.z)
		if archer:
			if near < FLEE_UNDER:
				fleeing = true
			elif near > FLEE_UNTIL:
				fleeing = false
			if fleeing:
				run = true
				var away := (here - Vector2(target.pos.x, target.pos.z)).normalized()
				goal = here + away * 6.0
				aim = Vector3(away.x, 0, away.y)
			else:
				var speed: float = Rules.WEAPONS[kit.weapon].speed
				var flat := Vector2(to.x, to.z)
				var pitch := Rules.launch_pitch(flat.length(), to.y + 1.0 - Rules.SHOT_HEIGHT, speed)
				var level := flat.normalized()
				aim = Rules.unzeroed(Vector3(level.x * cos(pitch), sin(pitch), level.y * cos(pitch)), speed)
				attack = f.draw < Rules.DRAW_FULL and sim.ground.line_clear(f.pos + Vector3.UP * 1.4,
						target.pos + Vector3.UP * 1.0)
				if not attack and f.draw < 0.0:
					goal = home.outside # un mur gêne : se replacer devant l'entrée
		else:
			# Un clic par coup : tenir l'attaque chargerait le coup (plus lent, plus cher).
			attack = near <= float(Rules.WEAPONS[kit.weapon].range) and f.stamina > 20.0 \
					and f.swing == ""
			if near > 1.9:
				goal = Vector2(target.pos.x, target.pos.z)
				run = near > 8.0
				if not sim.ground.homes.walk_clear(here, goal):
					goal = home.outside if here.distance_to(home.outside) > 1.0 else home.inside
			if threat != null:
				block = true
				attack = false
				aim = (threat.pos - f.pos).normalized()
		var dir := Vector3.ZERO
		if goal != Vector2.INF and here.distance_to(goal) > 0.2:
			var d := (goal - here).normalized()
			dir = Vector3(d.x, 0, d.y)
		var step := dir * Rules.move_speed(run and not f.winded, false, block and f.stamina > 0.0, f.swing != "",
				f.stagger_left > 0.0, false, f.draw >= 0.0, false, f.hp) * Rules.pace_factor(dir, aim) * Rules.TICK
		var next := f.pos + step
		if not sim.ground.is_free(next.x, next.z) and sim.ground.is_free(f.pos.x, f.pos.z):
			if sim.ground.is_free(next.x, f.pos.z):
				next.z = f.pos.z
			elif sim.ground.is_free(f.pos.x, next.z):
				next.x = f.pos.x
			else:
				next = f.pos
		next.y = sim.ground.ground_y(next.x, next.z)
		server.receive(f.id, {"k": "move", "dir": dir, "run": run, "aim": aim, "attack": attack, "pos": next,
				"block": block})
		var hp := f.hp
		server.tick()
		server.take_messages(1)
		harm += maxf(hp - f.hp, 0.0)
	var killed := crew.filter(func(c: Fighter) -> bool: return not c.alive).size()
	return {"won": f.alive and killed == crew.size(), "lost": not f.alive, "killed": killed,
			"crew": crew.size(), "harm": harm}
