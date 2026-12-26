extends RefCounted
## Les attaques des mini-boss dans la simulation : lancement (annonce aux joueurs), puis
## impact sur ceux qui sont encore dans la zone. boss_brain.gd demande (`boss.want`).

const Catalog := preload("res://src/creatures/boss_catalog.gd")
const Rules := preload("res://src/game/rules.gd")
const Riding := preload("res://src/game/riding.gd")
const ThroneHall := preload("res://src/world/throne_hall.gd")

const CHEST := 1.0
const MARGIN := 0.3      ## un combattant touché à moitié dans la zone l'est
const LEVEL := 3.0       ## au-dessus ou au-dessous de cela, la zone ne touche pas
const DASH_STEP := 0.5


## Part des dégâts d'un coup porté depuis « from » : réduite hors de son repaire. origin :
## d'où il est parti (élan ou tir), INF si c'est le même endroit.
static func ward(c: RefCounted, from: Vector3, origin := Vector3.INF) -> float:
	if c.stats.has("domain"): # la salle du trône : il faut y être nettement entré
		var depth: float = c.stats.get("entry", 0.0)
		for p: Vector3 in [from, from if origin == Vector3.INF else origin]:
			if not ThroneHall.entered(p.x, p.z, depth):
				return 0.0
		return 1.0
	if not c.stats.has("den") or Vector2(from.x, from.z).distance_to(c.home) <= float(c.stats.den):
		return 1.0
	return Catalog.OUTSIDE_FACTOR


static func enraged(c: RefCounted) -> bool:
	return c.hp < float(c.stats.hp) * Catalog.RAGE_UNDER


static func step(sim: RefCounted) -> void:
	for c: RefCounted in sim.population.casters:
		if not c.alive:
			continue
		var m: Dictionary = c.boss
		if m.has("cast"):
			if sim.time >= float(m.cast.at) - 0.001:
				var done: Dictionary = m.cast
				m.erase("cast")
				_resolve(sim, c, done)
				_chain(sim, c, done)
		elif m.get("want", "") != "":
			_start(sim, c, m.want)
			m.want = ""


## locked : direction gardée d'un coup à l'autre d'un enchaînement (ZERO : vers la cible).
## Un pas de côté sort ainsi de tout l'enchaînement ; reculer tout droit, non.
static func _start(sim: RefCounted, c: RefCounted, key: String, locked := Vector2.ZERO) -> void:
	var move: Dictionary = Catalog.MOVES[key]
	var target: RefCounted = sim.being(c.foe) if c.foe != 0 else null
	if target == null or not target.alive:
		return
	var m: Dictionary = c.boss
	var flat := Vector2(target.pos.x - c.pos.x, target.pos.z - c.pos.z)
	var dir: Vector2 = flat.normalized() if flat.length() > 0.05 else Vector2(0, -1).rotated(-c.heading)
	if locked != Vector2.ZERO:
		dir = locked
	c.heading = atan2(-dir.x, -dir.y)
	if move.has("lunge"):
		_dash(sim, c, dir, clampf(flat.length() - float(c.stats.keep), 0.0, float(move.lunge)))
	var zones: Array = zones_for(sim, c, move, target, dir)
	var rage: float = Catalog.RAGE_COOLDOWN if enraged(c) else 1.0
	var windup: float = float(move.windup) * (Catalog.RAGE_WINDUP
			if c.stats.has("fierce") and enraged(c) else 1.0)
	m.cast = {"key": key, "at": sim.time + windup, "zones": zones, "dir": dir}
	m.busy_until = sim.time + windup + float(move.recover)
	if not m.has("ready"):
		m.ready = {}
	m.ready[key] = m.busy_until + float(move.cooldown) * rage
	c.engaged_until = m.busy_until
	sim.events.append({"t": "warn", "id": c.id, "move": key, "zones": zones, "seconds": windup})
	if c.stats.get("din", true) and sim.time - float(m.get("din", -1000.0)) >= Catalog.DIN_EVERY:
		m.din = sim.time
		sim.events.append({"t": "din", "id": c.id, "pos": c.pos, "kind": c.kind})


## L'attaque enchaînée, contre le même adversaire.
static func _chain(sim: RefCounted, c: RefCounted, done: Dictionary) -> void:
	var move: Dictionary = Catalog.MOVES[done.key]
	var next: String = move.get("then", "")
	if next != "":
		_start(sim, c, next, done.dir if Catalog.MOVES[next].has("chain") else Vector2.ZERO)


## Les zones annoncées : {shape, pos (Vector3 au sol), dir (Vector2), radius, inner, angle,
## length, width}. « target » ne bouge plus une fois annoncée : on l'esquive.
static func zones_for(sim: RefCounted, c: RefCounted, move: Dictionary, target: RefCounted,
		dir: Vector2) -> Array:
	var zones := []
	if move.shape == "":
		return zones
	var centres: Array[Vector3] = []
	match move.at:
		"self":
			centres.append(c.pos)
		"front":
			var p: Vector2 = Vector2(c.pos.x, c.pos.z) + dir * float(move.offset)
			centres.append(Vector3(p.x, c.pos.y, p.y))
		"target":
			centres.append(target.pos)
			for f: RefCounted in sim.fighters_near(target.pos, float(c.stats.pursuit)):
				if centres.size() >= int(move.count):
					break
				if f != target and c.pos.distance_to(f.pos) <= float(move.far):
					centres.append(f.pos)
			# Faute de cibles, le reste tombe autour de la première.
			while centres.size() < int(move.count):
				var side := Vector2.from_angle(sim.population.rng.randf() * TAU) * float(move.radius) * 1.8
				centres.append(target.pos + Vector3(side.x, 0.0, side.y))
	for p in centres:
		zones.append({"shape": move.shape, "pos": p, "dir": dir, "radius": move.get("radius", 0.0),
				"inner": move.get("inner", 0.0), "angle": move.get("angle", 0.0),
				"length": move.get("length", 0.0), "width": move.get("width", 0.0)})
	return zones


## Ce point est-il dans la zone, à « margin » près ?
static func inside(zone: Dictionary, p: Vector3, margin := MARGIN) -> bool:
	var origin: Vector3 = zone.pos
	if absf(p.y - origin.y) > LEVEL:
		return false
	var to := Vector2(p.x - origin.x, p.z - origin.z)
	var dir: Vector2 = zone.dir
	match zone.shape:
		"circle":
			return to.length() <= float(zone.radius) + margin
		"ring":
			return to.length() <= float(zone.radius) + margin and to.length() >= float(zone.inner) - margin
		"cone":
			return to.length() <= float(zone.radius) + margin and (to.length() < 1.2
					or absf(dir.angle_to(to)) <= deg_to_rad(zone.angle))
		"line":
			var along := to.dot(dir)
			return along >= -margin and along <= float(zone.length) + margin \
					and absf(to.cross(dir)) <= float(zone.width) * 0.5 + margin
	return false


static func _resolve(sim: RefCounted, c: RefCounted, cast: Dictionary) -> void:
	var move: Dictionary = Catalog.MOVES[cast.key]
	var damage: float = Rules.cause(move.cause).damage
	var struck := {}
	for zone: Dictionary in cast.zones:
		var reach: float = maxf(zone.radius, zone.length) + 2.0
		for f: RefCounted in sim.fighters_near(zone.pos, reach):
			if struck.has(f.id) or f.rolling_safe() or not inside(zone, f.pos):
				continue
			if move.get("sight", false) and not sim.ground.line_clear(c.pos + Vector3.UP * CHEST,
					f.pos + Vector3.UP * CHEST):
				continue
			struck[f.id] = true
			f.engaged_until = sim.time + Rules.ENGAGED_SECONDS
			var from := Vector2(c.pos.x - f.pos.x, c.pos.z - f.pos.z)
			sim._hit(Riding.part(sim, f, CHEST * 0.6), c.id, damage, move.cause, from)
	match move.get("effect", ""):
		"dash":
			_dash(sim, c, cast.dir, float(move.length))
		"blink":
			_blink(sim, c)
		"leap":
			_leap(sim, c, cast.zones[0].pos)


static func _dash(sim: RefCounted, c: RefCounted, dir: Vector2, length: float) -> void:
	var home: Vector2 = c.home
	var reach: float = c.stats.arena
	var at := Vector2(c.pos.x, c.pos.z)
	for k in int(length / DASH_STEP):
		var next: Vector2 = at + dir * DASH_STEP
		if not _may_stand(sim, c, next) or next.distance_to(home) > maxf(reach, at.distance_to(home)):
			break
		at = next
	c.pos = Vector3(at.x, sim.ground.ground_y(at.x, at.y), at.y)
	sim.population.moved(c)


static func _may_stand(sim: RefCounted, c: RefCounted, p: Vector2) -> bool:
	if c.stats.has("domain") and maxf(absf(p.x), absf(p.y)) > float(c.stats.domain) - 0.5:
		return false
	return sim.ground.is_free(p.x, p.y)


## Il retombe là où il a visé, ou au plus près sur la même droite.
static func _leap(sim: RefCounted, c: RefCounted, target: Vector3) -> void:
	var from := Vector2(c.pos.x, c.pos.z)
	var to := Vector2(target.x, target.z)
	for k in 10:
		var p := from.lerp(to, 1.0 - k * 0.1)
		if _may_stand(sim, c, p):
			c.pos = Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y)
			sim.population.moved(c)
			return


## Il reparaît là où ses adversaires sont le plus loin, dans son repaire.
static func _blink(sim: RefCounted, c: RefCounted) -> void:
	var best := Vector2(c.pos.x, c.pos.z)
	var best_gap := -1.0
	var foes: Array = sim.fighters_near(c.pos, float(c.stats.pursuit))
	for k in 24:
		var p: Vector2 = c.home + Vector2.from_angle(k * TAU / 12.0) * float(c.stats.arena) * (1.0 if k < 12 else 0.6)
		if not sim.ground.is_free(p.x, p.y):
			continue
		var gap := INF
		for f: RefCounted in foes:
			gap = minf(gap, p.distance_to(Vector2(f.pos.x, f.pos.z)))
		if gap > best_gap:
			best_gap = gap
			best = p
	c.pos = Vector3(best.x, sim.ground.ground_y(best.x, best.y), best.y)
	sim.population.moved(c)
