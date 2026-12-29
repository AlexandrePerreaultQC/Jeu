extends RefCounted
## Le Dragon de brume dans la partie : l'énigme des trois échos, la porte du sentier, le
## vent de la montée, l'œuf, puis le dragon lui-même, son arrivée du ciel et ses envols. Le reste de
## son combat est celui d'un boss (creatures/boss_brain.gd, boss_moves.gd). Réglages :
## world/dragon_catalog.gd. Aucun nœud de scène.
##
## Interface : setup, step et hold (une fois par tic), struck (un coup de mêlée vient de partir),
## claim_ok et run_bonus (positions des joueurs), carry (le vent sur les bots et les bêtes),
## mark (ce qu'un joueur en reçoit), et pour les essais : open, hatch.

const Catalog := preload("res://src/world/dragon_catalog.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const DragonWind := preload("res://src/world/dragon_wind.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Creatures := preload("res://src/creatures/creature_catalog.gd")

enum {SEALED, OPEN, AWAKE, DONE}

var active := false          ## l'île a sa montagne
var state := SEALED
var order: Array[int] = []   ## les statues (rang dans ECHOES) dans l'ordre à frapper
var lit := 0                 ## échos justes déjà donnés
var egg_hits := 0
var beast: Creature = null   ## le dragon, une fois l'œuf brisé

var _site := {}              ## IslandData.dragon
var _struck_at := -1000.0
var _woke_at := -1000.0
var _wakes := 0               ## réveils déjà faits (Catalog.WAKE_MAX)
var _woken: Array = []        ## les derniers réveillés
var _roared_at := -1000.0
var _flights := 0            ## envols déjà faits depuis qu'il a toute sa vie
var _flight := {}            ## vol en cours : {since, seconds, from (angle), arrive}
var _rain_at := 0.0
var _drift := {}             ## id humain -> mètres remontés contre la rafale
var _topped := {}            ## id humain -> heure où il était au sommet


func setup(sim: RefCounted) -> void:
	_site = sim.data.dragon
	active = not _site.is_empty()
	state = SEALED
	lit = 0
	egg_hits = 0
	beast = null
	_struck_at = -1000.0
	_woke_at = -1000.0
	_roared_at = -1000.0
	_flights = 0
	_flight = {}
	_drift.clear()
	_topped.clear()
	# L'ordre change à chaque partie ; son propre hasard : rien d'autre n'en dépend.
	var rng := RandomNumberGenerator.new()
	rng.seed = sim.seed_for("echoes")
	order.clear()
	for k in Catalog.ECHOES.size():
		order.insert(rng.randi_range(0, order.size()), k)


# --- L'énigme et l'œuf --------------------------------------------------------

## Un coup de mêlée de ce combattant vient de partir vers « aim » (à plat) : touche-t-il une
## statue ou l'œuf ? reach, angle : ceux de son arme. Les flèches ne comptent pas.
func struck(sim: RefCounted, f: Fighter, aim: Vector2, reach: float, angle: float) -> void:
	if not active or f.kind != "" or state > OPEN or sim.time - _struck_at < Catalog.STRIKE_PAUSE:
		return
	if state == SEALED:
		for k in _site.statues.size():
			var at: Vector2 = _site.statues[k]
			if _reaches(f, Vector3(at.x, _site.court_y, at.y), Catalog.STATUE_RADIUS, aim, reach, angle):
				_echo(sim, f, k)
				return
	elif _reaches(f, _site.egg, Catalog.EGG_RADIUS, aim, reach, angle):
		_struck_at = sim.time
		egg_hits += 1
		sim.events.append({"t": "egg", "id": f.id, "n": egg_hits, "pos": _site.egg, "reach": Catalog.ECHO_HEAR})
		if egg_hits >= Catalog.EGG_HITS:
			hatch(sim)


static func _reaches(f: Fighter, target: Vector3, radius: float, aim: Vector2, reach: float,
		angle: float) -> bool:
	var to := Vector2(target.x - f.pos.x, target.z - f.pos.z)
	var dist := maxf(to.length() - radius, 0.0)
	return dist <= reach and absf(target.y - f.pos.y) < Rules.MELEE_HEIGHT \
			and (dist < 0.05 or absf(aim.angle_to(to)) <= deg_to_rad(angle) + 0.001)


func _echo(sim: RefCounted, f: Fighter, k: int) -> void:
	_struck_at = sim.time
	var right := k == order[lit]
	lit = lit + 1 if right else 0
	var at: Vector2 = _site.statues[k]
	sim.events.append({"t": "echo", "id": f.id, "k": k, "ok": right, "n": lit,
			"pos": Vector3(at.x, _site.court_y, at.y), "reach": Catalog.ECHO_HEAR})
	if lit >= order.size():
		open(sim)
	elif not right:
		_wake(sim)


## Une erreur réveille ce qui dort sous la placette.
func _wake(sim: RefCounted) -> void:
	if sim.time - _woke_at < Catalog.WAKE_PAUSE or _wakes >= Catalog.WAKE_MAX \
			or _woken.any(func(c: RefCounted) -> bool: return c.alive):
		return
	_woke_at = sim.time
	_wakes += 1
	_woken.clear()
	var court: Vector2 = _site.court
	var count := 0
	for attempt in Catalog.WAKE_COUNT * 6:
		var p := court + Vector2.from_angle(sim.population.rng.randf() * TAU) * (DragonPlan.COURT - 2.0)
		if sim.ground.is_free(p.x, p.y):
			_woken.append(sim.population.add(sim, Catalog.WAKE_KIND, p, Catalog.WAKE_GROUP, -1))
			count += 1
			if count >= Catalog.WAKE_COUNT:
				break
	sim.events.append({"t": "echo_wake", "pos": Vector3(court.x, _site.court_y, court.y),
			"reach": Catalog.ECHO_HEAR})


## Ouvre la porte du sentier.
func open(sim: RefCounted) -> void:
	if not active or state != SEALED:
		return
	state = OPEN
	lit = order.size()
	sim.ground.dragon_open = true
	var gate: Vector2 = _site.gate
	sim.events.append({"t": "dragon_gate", "pos": Vector3(gate.x, _site.court_y, gate.y),
			"reach": Catalog.GATE_HEAR})


## L'œuf est brisé : le dragon paraît dans le ciel en criant, et toute l'île l'entend.
func hatch(sim: RefCounted) -> void:
	if not active or state >= AWAKE:
		return
	if state == SEALED:
		open(sim)
	state = AWAKE
	egg_hits = Catalog.EGG_HITS
	beast = sim.population.add(sim, _site.kind, _site.pos, Catalog.GROUP, -1)
	beast.steady_until = INF # rien ne le fait vaciller : ses coups vont au bout
	sim.population.casters.append(beast)
	_flights = 0
	_take_off(sim, Catalog.ARRIVE_SECONDS, true)
	sim.events.append({"t": "dragon_cry", "pos": beast.pos})


# --- Le dragon ---------------------------------------------------------------

func step(sim: RefCounted) -> void:
	if state != AWAKE:
		return
	if not beast.alive:
		state = DONE
		return
	var m := beast.boss
	if m.get("aloft", false):
		_fly(sim)
	else:
		var full: float = beast.stats.hp
		if beast.hp >= full:
			_flights = 0 # reposé : le combat reprend du début
		if _flights < Catalog.TAKEOFF_AT.size() and beast.hp <= full * float(Catalog.TAKEOFF_AT[_flights]) \
				and not m.has("cast") and sim.time >= float(m.get("busy_until", 0.0)):
			_flights += 1
			_take_off(sim, Catalog.FLIGHT_SECONDS, false)
	if beast.foe != 0 and sim.time - _roared_at >= Catalog.ROAR_EVERY:
		_roared_at = sim.time
		sim.events.append({"t": "dragon_roar", "pos": beast.pos, "reach": Catalog.ROAR_HEAR})


func _take_off(sim: RefCounted, seconds: float, arrive: bool) -> void:
	var m := beast.boss
	m.aloft = true
	m.want = ""
	var from := Vector2(beast.pos.x - _site.pos.x, beast.pos.z - _site.pos.y)
	_flight = {"since": sim.time, "seconds": seconds, "arrive": arrive,
			"from": from.angle() if from.length() > 0.5 else float(_site.turn0) + PI}
	_rain_at = sim.time + Catalog.FLIGHT_RISE
	_fly(sim)


## Où il est en vol à cet instant : [position, cap]. Son arrivée : une descente en spirale
## depuis le lointain ; ses envols : des cercles au-dessus du plateau.
func _aloft(time: float) -> Array:
	var t: float = time - float(_flight.since)
	var seconds: float = _flight.seconds
	var centre := Vector3(_site.pos.x, _site.y, _site.pos.y)
	var a: float = _flight.from
	var radius: float
	var height: float
	if _flight.arrive:
		var left := clampf(1.0 - t / seconds, 0.0, 1.0)
		radius = Catalog.ARRIVE_FAR * pow(left, 1.3)
		height = Catalog.ARRIVE_HEIGHT * left * left
		a += Catalog.ARRIVE_TURNS * TAU * (1.0 - left)
	else:
		var way: Dictionary = Catalog.FLIGHT_AROUND.get(_site.layout, {})
		var k := smoothstep(0.0, 1.0, clampf(minf(t, seconds - t) / Catalog.FLIGHT_RISE, 0.0, 1.0))
		radius = float(way.get("circle", Catalog.FLIGHT_CIRCLE)) * k
		height = float(way.get("height", Catalog.FLIGHT_HEIGHT)) * k
		a += float(way.get("spin", Catalog.FLIGHT_SPIN)) * t
	var pos := centre + Vector3(cos(a) * radius, height, sin(a) * radius)
	return [pos, a]


func _fly(sim: RefCounted) -> void:
	var m := beast.boss
	var t: float = sim.time - float(_flight.since)
	if t >= float(_flight.seconds):
		# Il se pose au milieu du plateau, et y reste un long moment : c'est l'heure de frapper.
		m.erase("aloft")
		beast.pos = Vector3(_site.pos.x, _site.y, _site.pos.y)
		beast.speed = 0.0
		sim.population.moved(beast)
		_cast(sim, Catalog.LANDING)
		return
	var now := _aloft(sim.time)
	var before: Vector3 = beast.pos
	beast.pos = now[0]
	var moved := beast.pos - before
	beast.speed = Vector2(moved.x, moved.z).length() / Rules.TICK
	if Vector2(moved.x, moved.z).length() > 0.01:
		beast.heading = atan2(-moved.x, -moved.z)
	sim.population.moved(beast)
	if not _flight.arrive and sim.time >= _rain_at and not m.has("cast") \
			and t < float(_flight.seconds) - Catalog.FLIGHT_RISE:
		_rain_at = sim.time + Catalog.RAIN_EVERY
		_cast(sim, Catalog.RAIN)


## Lance une de ses attaques sur le combattant du plateau le plus proche.
func _cast(sim: RefCounted, move: String) -> void:
	var best: Fighter = null
	for f: Fighter in sim.fighters_near(Vector3(_site.pos.x, _site.y, _site.pos.y), float(beast.stats.leash)):
		if DragonPlan.on_plateau(_site, f.pos) \
				and (best == null or f.pos.distance_squared_to(beast.pos) < best.pos.distance_squared_to(beast.pos)):
			best = f
	if best != null:
		beast.foe = best.id
		beast.boss.want = move


## Après les déplacements et les attaques (match_sim.gd) : au sol, il reste sur son plateau.
func hold(sim: RefCounted) -> void:
	if state != AWAKE or not beast.alive or beast.boss.get("aloft", false):
		return
	var off := Vector2(beast.pos.x, beast.pos.z) - (_site.pos as Vector2)
	var at: Vector2 = (_site.pos as Vector2) + off.limit_length(Catalog.HOLD_RADIUS)
	var held := Vector3(at.x, _site.y, at.y)
	if off.length() > Catalog.HOLD_RADIUS or absf(beast.pos.y - held.y) > 0.5:
		beast.pos = held
		sim.population.moved(beast)


# --- Les joueurs et le sentier -------------------------------------------------

## La position qu'annonce un joueur est-elle permise ? Refusées : franchir la porte close,
## une fois ouverte gagner le sommet par la falaise (sauf si l'on vient d'en tomber), et remonter contre la rafale loin de tout abri
## (un jeu honnête y est emporté vers le bas).
func claim_ok(sim: RefCounted, f: Fighter, claim: Vector3) -> bool:
	if not active:
		return true
	if state == SEALED and DragonPlan.beyond_gate(_site, claim) != DragonPlan.beyond_gate(_site, f.pos):
		return false
	if state != SEALED and DragonPlan.at_top(_site, claim):
		var fresh: bool = sim.time - float(_topped.get(f.id, -INF)) <= Catalog.TOP_AGAIN
		var over := _over_top(sim, claim)
		if over and not fresh and not _over_top(sim, f.pos) and not DragonPlan.beyond_gate(_site, f.pos):
			return false
		if over or fresh:
			_topped[f.id] = sim.time
	# Son jeu apprend l'heure un peu tard : la rafale ne compte qu'une fois bien levée ici.
	var push := DragonWind.push(_site, f.pos, sim.time)
	if push == Vector3.ZERO or DragonWind.push(_site, f.pos, sim.time - float(DragonWind.WIND.late)) == Vector3.ZERO:
		_drift.erase(f.id)
		return true
	var up := -(claim - f.pos).dot(push.normalized())
	var drift: float = maxf(float(_drift.get(f.id, 0.0)) + up, 0.0)
	if drift > float(DragonWind.WIND.slack):
		return false
	_drift[f.id] = drift
	return true


## Au-dessus du sol du sommet ? Au pied de sa falaise, un saut monte à sa hauteur : il retombe, sans qu'on l'y retienne.
func _over_top(sim: RefCounted, p: Vector3) -> bool:
	return DragonPlan.at_top(_site, p) and sim.data.surface_at(p.x, p.z) > float(_site.y) - DragonPlan.TOP_DROP


## Vitesse de plus (m/s) accordée à un joueur que la rafale emporte, ou vient d'emporter.
func run_bonus(sim: RefCounted, f: Fighter) -> float:
	if not active or (DragonWind.push(_site, f.pos, sim.time) == Vector3.ZERO
			and DragonWind.push(_site, f.pos, sim.time - float(DragonWind.WIND.late)) == Vector3.ZERO):
		return 0.0
	return DragonWind.WIND.push


## La rafale emporte un bot ou une bête : son pas de ce tic, parti de « before », ne la remonte pas.
func carry(sim: RefCounted, f: Fighter, before: Vector3, dt: float) -> void:
	# Demandé pour chaque être à chaque tic : presque tous sont loin de la montagne.
	if not active:
		return
	var push := DragonWind.push(_site, before, sim.time)
	if push == Vector3.ZERO:
		return
	var pace := DragonWind.blown(push, Vector2(f.pos.x - before.x, f.pos.z - before.z) / dt)
	var to := before + Vector3(pace.x, 0.0, pace.y) * dt
	if sim.ground.can_move(before, to):
		to.y = sim.ground.walk_y(before, to)
		f.pos = to
	else: # contre une colonne ou un rocher : elle l'y plaque
		f.pos = before


## Ce qu'un joueur qui regarde de « eye » reçoit. L'avancement de l'énigme ne part qu'à qui peut
## le percevoir : la porte d'aussi loin qu'on l'entend (ou depuis la montagne), les échos près de
## la placette ou de la stèle, l'œuf près de lui, l'ordre devant la stèle. {} : rien à savoir
## d'ici. Une fois le dragon éveillé, tout est public, et il se voit de partout.
func mark(sim: RefCounted, eye: Vector3) -> Dictionary:
	if not active:
		return {}
	var public := state >= AWAKE
	var at := Vector2(eye.x, eye.z)
	if not public and at.distance_to(_site.gate) > Catalog.GATE_HEAR \
			and not DragonPlan.beyond_gate(_site, eye):
		return {}
	var reads := at.distance_to(_site.stele) <= Catalog.FRESCO_SIGHT
	var hears := at.distance_to(_site.court) <= Catalog.ECHO_HEAR
	var egg: Vector3 = _site.egg
	# Les clés sont toujours là (0 : pas perçu d'ici) : la porte ouverte compte tous les échos.
	var out := {"s": state, "lit": lit if public or hears or reads else 0,
			"egg": egg_hits if public or at.distance_to(Vector2(egg.x, egg.z)) <= Catalog.ECHO_HEAR else 0}
	if state == SEALED and reads:
		out["order"] = order
	if state == AWAKE and beast.alive:
		out["c"] = {"id": beast.id, "kind": beast.kind, "pos": beast.pos, "heading": beast.heading,
				"speed": beast.speed, "weapon": "", "armor": beast.armor, "shield": 0, "guard": false,
				"stagger": false, "rider": 0, "health": beast.hp / float(beast.stats.hp),
				"aloft": beast.boss.get("aloft", false)}
		if beast.foe != 0:
			out.c["fight"] = true # sa musique (audio/music_director.gd)
	return out
