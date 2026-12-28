extends RefCounted
## Esquive d'un bot face aux attaques annoncées d'un boss (creatures/boss_moves.gd) : sortir des
## zones avant l'impact, gagner l'abri d'une marée, ne pas marcher dans ce qui brûle encore
## (« linger »), s'écarter de la météorite. bot_brain.gd transmet les annonces (heed), puis
## appelle steer à chaque tic, après tous ses autres gestes.

const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const BossMoves := preload("res://src/creatures/boss_moves.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")

## Part des annonces remarquées selon le niveau, délai de réaction (s), marge visée hors de la
## zone (m), et roulade au dernier moment si l'on y est encore.
const SEEN_WEAK := 0.65
const SEEN_SKILLED := 0.95
const REACT_MIN := 0.18
const REACT_MAX := 0.45
const MARGIN := 0.8
const NEAR := 2.5            ## si près d'une zone annoncée, il s'en méfie et n'y entre pas
const ROLL := 0.22
const WAVE_AHEAD := 0.45     ## des vagues : il fuit ensemble celles qui portent à moins de cela
const WAYS := 16             ## directions essayées pour sortir…
const FAR := 12              ## … jusqu'à cette distance (m)
const HAZARD_SIGHT := 25.0   ## il retient ce qui brûle à moins de cela
const HAZARD_STEP := 1.1     ## il regarde aussi loin devant ses pas (m)
const HAZARD_TURNS: Array[float] = [0.7, -0.7, 1.4, -1.4, 2.1, -2.1] ## écarts essayés pour le contourner
const METEOR_BERTH := 14.0   ## si près du point d'impact, il s'écarte (MeteorRules.RADIUS et une marge)

var _zones: Array = []       ## attaque annoncée sur soi ; « at » : instant où chaque zone porte
var _act := 0.0              ## instant où il réagit
var _escape := Vector2.INF   ## point visé pour en sortir
var _heeded := 0.0           ## instant de la vague qu'il fuit en ce moment
var _hazards: Array = []     ## zones qui restent : « at » et « until »


## Une attaque s'annonce : s'il est dessous, il en sortira (ou pas, selon son niveau).
func heed(sim: RefCounted, f: Fighter, skill: float, zones: Array, seconds: float) -> void:
	for zone: Dictionary in zones:
		if zone.has("linger") and f.pos.distance_to(zone.pos) < HAZARD_SIGHT:
			var kept := _dated(zone, sim.time + seconds)
			kept.until = float(kept.at) + float(zone.linger)
			_hazards.append(kept)
	if not _under(zones, f.pos, NEAR) or sim.rng.randf() > lerpf(SEEN_WEAK, SEEN_SKILLED, skill):
		return
	_zones = zones.map(func(z: Dictionary) -> Dictionary: return _dated(z, sim.time + seconds))
	_heeded = 0.0
	_act = sim.time + sim.rng.randf_range(REACT_MIN, REACT_MAX)
	_escape = Vector2.INF


## Écrit la sortie dans f.intent. Vrai : elle passe avant le reste.
func steer(sim: RefCounted, nav: NavGrid, f: Fighter) -> bool:
	# La météorite se voit de loin : tout bot qui est dessous s'en écarte.
	var threat: Vector3 = sim.meteor.threat()
	if threat != Vector3.INF and _flat(f.pos).distance_to(_flat(threat)) < METEOR_BERTH:
		_flee(nav, f, _flat(threat))
		return true
	if not _hazards.is_empty():
		_hazards = _hazards.filter(func(h: Dictionary) -> bool: return sim.time < float(h.until))
	var lit := _hazards.filter(func(h: Dictionary) -> bool: return sim.time >= float(h.at))
	if _leave(sim, nav, f, lit):
		return true
	if not lit.is_empty():
		_skirt(f, lit)
	return false


## Hors des zones qui vont porter, et de celles qui brûlent encore.
func _leave(sim: RefCounted, nav: NavGrid, f: Fighter, lit: Array) -> bool:
	var pos := _flat(f.pos)
	var soon := []
	var first := INF
	if not _zones.is_empty() and sim.time >= _act:
		_zones = _zones.filter(func(z: Dictionary) -> bool: return sim.time <= float(z.at) + Rules.TICK)
		# Des vagues : on fuit ce qui va porter, pas ce qui a porté ni ce qui viendra bien après.
		for zone: Dictionary in _zones:
			first = minf(first, float(zone.at))
		soon = _zones.filter(func(z: Dictionary) -> bool: return float(z.at) <= first + WAVE_AHEAD)
	if soon.is_empty() and not _under(lit, f.pos, 0.0):
		_escape = Vector2.INF if _zones.is_empty() else _escape
		return false
	var all := soon + lit
	var caught := _under(soon, f.pos, 0.3)
	if first != _heeded:
		_heeded = first
		_escape = Vector2.INF
	if _escape == Vector2.INF: # déjà dehors : il attend là que le coup passe
		_escape = _way_out(nav, f, pos, all, lit) if _under(all, f.pos, MARGIN) else pos
	var intent := f.intent
	var to := _escape - pos
	var dir := to.normalized() if to.length() > 0.3 else Vector2.ZERO
	intent.move_dir = Vector3(dir.x, 0, dir.y)
	intent.run = dir != Vector2.ZERO
	intent.crouch = false
	intent.block = false
	intent.hold = false # sortir passe avant de charger : le coup armé part tout de suite
	intent.attack = intent.attack and not caught
	if caught and dir != Vector2.ZERO and first - sim.time <= ROLL and f.stamina >= Rules.ROLL_COST:
		intent.roll = true
		intent.roll_dir = Vector3(dir.x, 0, dir.y)
	return true


## Le point le plus proche hors de toutes les zones, atteignable tout droit : un abri s'il y en
## a, sans traverser ce qui brûle (lit) si l'on peut.
func _way_out(nav: NavGrid, f: Fighter, pos: Vector2, zones: Array, lit: Array) -> Vector2:
	var spots: Array[Vector2] = []
	for zone: Dictionary in zones:
		for hole: Vector3 in zone.get("holes", []):
			spots.append(_flat(hole))
	spots.sort_custom(func(a: Vector2, b: Vector2) -> bool:
			return pos.distance_squared_to(a) < pos.distance_squared_to(b))
	for step in range(1, FAR + 1):
		for k in WAYS:
			spots.append(pos + Vector2.from_angle(k * TAU / WAYS) * step)
	var second := pos
	for p in spots:
		if _under(zones, _at(p, f), MARGIN) or not nav.straight_clear(pos, p):
			continue
		if not _crosses(pos, p, lit, f):
			return p
		if second == pos:
			second = p
	return second


## Le trajet passe-t-il dans ce qui brûle, là où l'on n'est pas déjà ?
static func _crosses(from: Vector2, to: Vector2, lit: Array, f: Fighter) -> bool:
	if lit.is_empty():
		return false
	var count := ceili(from.distance_to(to))
	for i in range(1, count):
		if _under(lit, _at(from.lerp(to, float(i) / count), f), 0.0):
			return true
	return false


## Ses pas le mèneraient dans ce qui brûle : il le contourne, ou s'arrête devant.
static func _skirt(f: Fighter, lit: Array) -> void:
	var way := _flat(f.intent.move_dir)
	if way.length() < 0.1:
		return
	var pos := _flat(f.pos)
	if not _under(lit, _at(pos + way.normalized() * HAZARD_STEP, f), 0.2):
		return
	for turn: float in HAZARD_TURNS:
		var other := way.rotated(turn)
		if not _under(lit, _at(pos + other.normalized() * HAZARD_STEP, f), 0.2):
			f.intent.move_dir = Vector3(other.x, 0.0, other.y)
			return
	f.intent.move_dir = Vector3.ZERO


func _flee(nav: NavGrid, f: Fighter, centre: Vector2) -> void:
	var pos := _flat(f.pos)
	var away := centre.direction_to(pos) if centre.distance_to(pos) > 0.1 else Vector2.RIGHT
	var dir := away
	for turn: float in [0.0, 0.8, -0.8, 1.6, -1.6]: # un mur devant : de biais
		if nav.straight_clear(pos, pos + away.rotated(turn) * 4.0):
			dir = away.rotated(turn)
			break
	var intent := f.intent
	intent.move_dir = Vector3(dir.x, 0, dir.y)
	intent.run = true
	intent.crouch = false
	intent.block = false
	intent.attack = false
	intent.hold = false


static func _dated(zone: Dictionary, impact: float) -> Dictionary:
	var copy := zone.duplicate()
	copy.at = impact + float(zone.get("delay", 0.0))
	return copy


static func _under(zones: Array, p: Vector3, margin: float) -> bool:
	for zone: Dictionary in zones:
		if BossMoves.inside(zone, p, margin):
			return true
	return false


static func _at(p: Vector2, f: Fighter) -> Vector3:
	return Vector3(p.x, f.pos.y, p.y)


static func _flat(p: Vector3) -> Vector2:
	return Vector2(p.x, p.z)
