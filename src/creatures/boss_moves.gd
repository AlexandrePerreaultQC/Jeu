extends RefCounted
## Les attaques des mini-boss dans la simulation : lancement (annonce aux joueurs), puis
## impact sur ceux qui sont encore dans la zone. boss_brain.gd demande (`boss.want`).

const Catalog := preload("res://src/creatures/boss_catalog.gd")
const Rules := preload("res://src/game/rules.gd")
const Riding := preload("res://src/game/riding.gd")
const BossWake := preload("res://src/creatures/boss_wake.gd")
const ThroneHall := preload("res://src/world/throne_hall.gd")

const CHEST := 1.0
const MARGIN := 0.3      ## un combattant touché à moitié dans la zone l'est
const LEVEL := 3.0       ## au-dessus ou au-dessous de cela, la zone ne touche pas
const DASH_STEP := 0.5
const SCATTER_NEAR := 9.0  ## « scatter » : les zones tombent à au plus cette distance de la cible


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
		if BossWake.busy(c):
			BossWake.step(sim, c)
		elif m.has("cast"):
			if sim.time >= float(m.cast.at) - 0.001 and _strike(sim, c, m.cast):
				var done: Dictionary = m.cast
				m.erase("cast")
				_after(sim, c, done)
				if not _chain(sim, c, done):
					_rest(sim, c)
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
			if c.stats.has("fierce") and enraged(c) else 1.0) \
			* (1.0 + sim.population.rng.randf() * Catalog.WINDUP_JITTER)
	# « from » : d'où l'on juge les murs, même si on le bouscule pendant son élan.
	m.cast = {"key": key, "at": sim.time + windup, "zones": zones, "dir": dir, "from": c.pos,
			"struck": {}, "done": {}}
	# Des vagues : il reste pris jusqu'à la dernière.
	m.busy_until = sim.time + windup + last_delay(zones) + float(move.recover)
	if not m.has("ready"):
		m.ready = {}
	m.ready[key] = m.busy_until + float(move.cooldown) * rage
	c.engaged_until = m.busy_until
	m.count = int(m.get("count", 0)) + 1
	var recent: Array = m.get("recent", [])
	recent.append(key)
	if recent.size() > Catalog.MEMORY:
		recent.pop_front()
	m.recent = recent
	var seen: Dictionary = m.get("seen", {})
	seen[key] = m.get("casts", 0)
	m.seen = seen
	m.casts = int(m.get("casts", 0)) + 1
	sim.events.append({"t": "warn", "id": c.id, "move": key, "zones": zones, "seconds": windup})
	if c.stats.get("din", true) and sim.time - float(m.get("din", -1000.0)) >= Catalog.DIN_EVERY:
		m.din = sim.time
		sim.events.append({"t": "din", "id": c.id, "pos": c.pos, "kind": c.kind})


## L'attaque enchaînée, contre le même adversaire. Faux : aucune cette fois.
static func _chain(sim: RefCounted, c: RefCounted, done: Dictionary) -> bool:
	var next := follow_up(Catalog.MOVES[done.key].get("then", ""), sim.population.rng.randf(),
			c.boss.get("seen", {}))
	if next == "":
		return false
	_start(sim, c, next, done.dir if Catalog.MOVES[next].has("chain") else Vector2.ZERO)
	return c.boss.has("cast")


## « then » : un nom, ou {nom: chance}. roll : tirage de 0 à 1. seen : les attaques déjà
## montrées ; quand il enchaîne, il préfère une qu'on n'a pas encore vue.
static func follow_up(then: Variant, roll: float, seen := {}) -> String:
	if then is String:
		return then
	for key: String in then:
		roll -= float(then[key])
		if roll < 0.0:
			for other: String in then:
				if not seen.has(other):
					return other
			return key
	return ""


## Le répit après une attaque : on le voit haleter. Fatigué (assez d'attaques), il s'arrête
## plus longtemps encore.
static func _rest(sim: RefCounted, c: RefCounted) -> void:
	var m: Dictionary = c.boss
	if m.get("aloft", false):
		return
	if not m.has("limit"):
		m.limit = sim.population.rng.randi_range(Catalog.TIRED_AFTER[0], Catalog.TIRED_AFTER[1])
	var spent: bool = int(m.get("count", 0)) >= int(m.limit)
	var until: float = float(m.get("busy_until", sim.time))
	if spent:
		until = maxf(until, sim.time) + sim.population.rng.randf_range(
				Catalog.TIRED_SECONDS[0], Catalog.TIRED_SECONDS[1])
		m.busy_until = until
		c.engaged_until = until
		m.count = 0
		m.erase("limit")
	if spent or until - sim.time >= Catalog.PANT_FROM:
		sim.events.append({"t": "rest", "id": c.id, "seconds": until - sim.time, "spent": spent})


## Les zones annoncées : {shape, pos (Vector3 au sol), dir (Vector2), radius, inner, angle,
## length, width}. « target » ne bouge plus une fois annoncée : on l'esquive.
static func zones_for(sim: RefCounted, c: RefCounted, move: Dictionary, target: RefCounted,
		dir: Vector2) -> Array:
	var zones := []
	if move.shape == "":
		return zones
	var centres: Array[Vector3] = []
	var dirs: Array[Vector2] = [] # la direction de chaque zone ; sinon « dir », tournée
	var bands: Array[float] = [] # anneaux : le bord intérieur de chaque zone
	dir = dir.rotated(deg_to_rad(float(move.get("turn", 0.0))))
	var here := Vector2(c.pos.x, c.pos.z)
	var aim := Vector2(target.pos.x, target.pos.z)
	var count := int(move.get("count", 1))
	var mid := (count - 1) * 0.5
	match move.at:
		"self":
			centres.append(c.pos)
		"front":
			centres.append(_floor(sim, here + dir * float(move.offset)))
		"fan":
			for k in count:
				centres.append(c.pos)
				dirs.append(dir.rotated(deg_to_rad((k - mid) * float(move.spread))))
		"path":
			for k in count:
				centres.append(_floor(sim, here + dir * (float(move.offset) + k * float(move.step))))
		"rings": # des bandes de « step » m qui s'emboîtent autour de lui
			for k in count:
				centres.append(c.pos)
				bands.append(float(move.inner) + k * float(move.step))
		"petals": # en couronne autour de lui
			for k in count:
				centres.append(_floor(sim, here + dir.rotated(TAU * k / count) * float(move.offset)))
		"around": # en couronne autour de la cible
			for k in count:
				centres.append(_floor(sim, aim + dir.rotated(TAU * k / count) * float(move.offset)))
			if move.get("middle", false):
				centres.append(target.pos)
		"wall": # en rang, en travers, à la hauteur de la cible
			for k in count:
				centres.append(_floor(sim, aim + dir.orthogonal() * (k - mid) * float(move.step)))
		"lanes": # des couloirs côte à côte, parallèles
			for k in count:
				centres.append(_floor(sim, here + dir.orthogonal() * (k - mid) * float(move.step)))
		"checker": # en damier autour de la cible : une case sur deux, « count » de côté
			for i in count:
				for j in count:
					if (i + j) % 2 == 0:
						centres.append(_floor(sim, aim + dir * (i - mid) * float(move.step)
								+ dir.orthogonal() * (j - mid) * float(move.step)))
		"spiral": # elle se resserre sur la cible, la dernière sous ses pieds
			for k in count:
				var out := (count - 1 - k) * float(move.step)
				centres.append(_floor(sim, aim + dir.rotated(deg_to_rad(k * float(move.spread))) * out))
		"scatter":
			centres.append(target.pos)
			var rng: RandomNumberGenerator = sim.population.rng
			while centres.size() < count:
				var p := aim + Vector2.from_angle(rng.randf() * TAU) * sqrt(rng.randf()) * SCATTER_NEAR
				centres.append(_floor(sim, p))
		"target":
			centres.append(target.pos)
			for f: RefCounted in sim.fighters_near(target.pos, float(c.stats.pursuit)):
				if centres.size() >= count:
					break
				if f != target and c.pos.distance_to(f.pos) <= float(move.far):
					centres.append(f.pos)
			# Faute de cibles, le reste tombe autour de la première.
			while centres.size() < count:
				var side := Vector2.from_angle(sim.population.rng.randf() * TAU) * float(move.radius) * 1.8
				centres.append(target.pos + Vector3(side.x, 0.0, side.y))
	var wave: float = move.get("wave", 0.0)
	for k in centres.size():
		var inner: float = move.get("inner", 0.0)
		var radius: float = move.get("radius", 0.0)
		if not bands.is_empty():
			inner = bands[k]
			radius = inner + float(move.step)
		# « inward » : la dernière part d'abord.
		var order := centres.size() - 1 - k if move.get("inward", false) else k
		zones.append({"shape": move.shape, "pos": centres[k], "dir": dirs[k] if k < dirs.size() else dir,
				"radius": radius, "inner": inner, "angle": move.get("angle", 0.0),
				"length": move.get("length", 0.0), "width": move.get("width", 0.0), "delay": order * wave})
	return zones


## Quand part la dernière vague, après la première.
static func last_delay(zones: Array) -> float:
	var last := 0.0
	for zone: Dictionary in zones:
		last = maxf(last, float(zone.get("delay", 0.0)))
	return last


static func _floor(sim: RefCounted, p: Vector2) -> Vector3:
	return Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y)


## Ce point est-il dans la zone, à « margin » près ? floor_y : le sol dessiné sous ce point,
## quand la zone suit une pente.
static func inside(zone: Dictionary, p: Vector3, margin := MARGIN, floor_y := NAN) -> bool:
	var origin: Vector3 = zone.pos
	if absf(p.y - origin.y) > LEVEL and (is_nan(floor_y) or absf(p.y - floor_y) > LEVEL):
		return false
	var to := Vector2(p.x - origin.x, p.z - origin.z)
	var dir: Vector2 = zone.dir
	match zone.shape:
		"circle":
			return to.length() <= float(zone.radius) + margin
		"ring":
			return to.length() <= float(zone.radius) + margin and to.length() >= float(zone.inner) - margin
		"cone":
			return to.length() <= float(zone.radius) + margin and (to.length() <= Catalog.CONE_NEAR
					or absf(dir.angle_to(to)) <= deg_to_rad(zone.angle))
		"line":
			var along := to.dot(dir)
			return along >= -margin and along <= float(zone.length) + margin \
					and absf(to.cross(dir)) <= float(zone.width) * 0.5 + margin
	return false


## Fait porter les zones dont l'heure est venue. Vrai quand toutes ont porté. Un combattant
## n'est touché qu'une fois par attaque, même par des zones qui se recouvrent.
static func _strike(sim: RefCounted, c: RefCounted, cast: Dictionary) -> bool:
	var move: Dictionary = Catalog.MOVES[cast.key]
	var damage: float = Rules.cause(move.cause).damage
	var struck: Dictionary = cast.struck
	for i in cast.zones.size():
		var zone: Dictionary = cast.zones[i]
		if cast.done.has(i) or sim.time < float(cast.at) + float(zone.delay) - 0.001:
			continue
		cast.done[i] = true
		var reach: float = maxf(zone.radius, zone.length) + 2.0
		var caught: Array = sim.fighters_near(zone.pos, reach)
		if c.stats.get("monster", false): # ses coups atteignent aussi les gardes
			caught.append_array(sim.population.near(zone.pos, reach).filter(
					func(o: RefCounted) -> bool: return o != c and o.stats.temper == "guard"))
		for f: RefCounted in caught:
			if struck.has(f.id) or f.rolling_safe() \
					or not inside(zone, f.pos, MARGIN, sim.ground.ground_y(f.pos.x, f.pos.z)):
				continue
			if move.get("sight", false) and not sim.ground.line_clear(cast.get("from", c.pos) + Vector3.UP * CHEST,
					f.pos + Vector3.UP * CHEST):
				continue
			struck[f.id] = true
			f.engaged_until = sim.time + Rules.ENGAGED_SECONDS
			var from := Vector2(c.pos.x - f.pos.x, c.pos.z - f.pos.z)
			sim._hit(Riding.part(sim, f, CHEST * 0.6), c.id, damage, move.cause, from)
	return cast.done.size() == cast.zones.size()


## Ce que fait le boss une fois l'attaque portée.
static func _after(sim: RefCounted, c: RefCounted, cast: Dictionary) -> void:
	var move: Dictionary = Catalog.MOVES[cast.key]
	match move.get("effect", ""):
		"dash":
			_dash(sim, c, cast.dir, float(move.length))
		"blink":
			_blink(sim, c)
		"leap":
			_leap(sim, c, cast.zones[0].pos)
		"retreat":
			var back: Vector2 = Vector2(c.pos.x, c.pos.z) - (cast.dir as Vector2) * float(move.back)
			back = c.home + (back - c.home).limit_length(float(c.stats.arena))
			_leap(sim, c, Vector3(back.x, c.pos.y, back.y))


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
