extends RefCounted
## Motifs d'attaque faits de zones de tailles différentes (boss_catalog.gd, « at ») : marée,
## rangées, spirales à plusieurs bras, constellation, quadrillage. boss_moves.zones_for les
## appelle ; calcul seul, sans nœud. Tout hasard vient du rng de la population.

const FREE_TRIES := 32       ## places essayées pour un abri
const SHELTER_LEVEL := 1.6   ## un abri n'est pas plus haut ni plus bas que cela (m)
const SHELTER_GAP := 1.5     ## deux abris sont séparés d'au moins cela, bord à bord (m)

const KEYS: Array[String] = ["flood", "rows", "whorl", "stars", "grid"]


## Une zone annoncée. over : ce qui change par rapport à l'attaque (longueur, forme…).
static func zone(move: Dictionary, pos: Vector3, dir: Vector2, delay: float, over := {}) -> Dictionary:
	var out := {"shape": move.shape, "pos": pos, "dir": dir, "radius": move.get("radius", 0.0),
			"inner": move.get("inner", 0.0), "angle": move.get("angle", 0.0),
			"length": move.get("length", 0.0), "width": move.get("width", 0.0), "delay": delay}
	if move.has("linger"):
		out.linger = move.linger
	out.merge(over, true)
	return out


static func floor_at(sim: RefCounted, p: Vector2) -> Vector3:
	return Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y)


static func build(sim: RefCounted, c: RefCounted, move: Dictionary, target: RefCounted, dir: Vector2) -> Array:
	var here := Vector2(c.pos.x, c.pos.z)
	var aim := Vector2(target.pos.x, target.pos.z)
	match move.at:
		"flood":
			return [zone(move, c.pos, dir, 0.0, {"holes": _shelters(sim, c, move, target), "hole": move.hole})]
		"rows":
			return _rows(sim, move, here, dir)
		"whorl":
			return _whorl(sim, move, here, dir)
		"stars":
			return _stars(sim, move, aim, dir)
		"grid":
			return _grid(sim, move, aim, dir)
	return []


## Des rangées en travers, l'une après l'autre, chacune percée d'une ouverture de « gap » m qui
## se déplace d'au plus « shift » m à la suivante.
static func _rows(sim: RefCounted, move: Dictionary, here: Vector2, dir: Vector2) -> Array:
	var out := []
	var rng: RandomNumberGenerator = sim.population.rng
	var half := float(move.length) * 0.5
	var gap := float(move.gap) * 0.5
	var across := dir.orthogonal()
	var open := rng.randf_range(-1.0, 1.0) * float(move.shift) * 0.5
	for k in int(move.count):
		var middle := here + dir * (float(move.offset) + k * float(move.step))
		for side: float in [1.0, -1.0]:
			var from := open + side * gap
			out.append(zone(move, floor_at(sim, middle + across * from), across * side, k * float(move.wave),
					{"length": half - from * side}))
		open = clampf(open + rng.randf_range(-1.0, 1.0) * float(move.shift), -(half - gap) * 0.6, (half - gap) * 0.6)
	return out


## Des zones semées le long de « arms » bras qui tournent en s'éloignant de lui.
static func _whorl(sim: RefCounted, move: Dictionary, here: Vector2, dir: Vector2) -> Array:
	var out := []
	for k in int(move.count):
		for arm in int(move.arms):
			var way := dir.rotated(TAU * arm / float(move.arms) + deg_to_rad(k * float(move.spread)))
			out.append(zone(move, floor_at(sim, here + way * (float(move.offset) + k * float(move.step))), way,
					k * float(move.wave)))
	return out


## Des étoiles autour de la cible, la première sur elle, puis (« beat » s plus tard) les traits
## qui les relient dans l'ordre.
static func _stars(sim: RefCounted, move: Dictionary, aim: Vector2, dir: Vector2) -> Array:
	var out := []
	var rng: RandomNumberGenerator = sim.population.rng
	var count := int(move.count)
	var stars: Array[Vector2] = [aim]
	for k in count - 1:
		var turn := TAU * (k + rng.randf() * 0.6) / float(count - 1)
		stars.append(aim + dir.rotated(turn) * float(move.offset) * rng.randf_range(0.55, 1.0))
	for k in count:
		out.append(zone(move, floor_at(sim, stars[k]), dir, k * float(move.wave)))
	for k in count - 1:
		var link := stars[k + 1] - stars[k]
		out.append(zone(move, floor_at(sim, stars[k]), link.normalized(), (count - 1) * float(move.wave) + float(move.beat),
				{"shape": "line", "length": link.length(), "radius": 0.0}))
	return out


## Un quadrillage centré sur la cible : une série de couloirs, puis l'autre en travers.
static func _grid(sim: RefCounted, move: Dictionary, aim: Vector2, dir: Vector2) -> Array:
	var out := []
	var count := int(move.count)
	for series in 2:
		var way := dir if series == 0 else dir.orthogonal()
		for k in count:
			var from := aim + way.orthogonal() * (k - (count - 1) * 0.5) * float(move.step) - way * float(move.length) * 0.5
			out.append(zone(move, floor_at(sim, from), way, series * float(move.wave)))
	return out


## Les abris d'une marée : un à portée de chaque adversaire (« offset » à « reach » m de lui),
## puis d'autres au hasard, jusqu'à « count ».
static func _shelters(sim: RefCounted, c: RefCounted, move: Dictionary, target: RefCounted) -> Array:
	var out := []
	var foes: Array = [target]
	foes.append_array(sim.fighters_near(c.pos, float(move.radius)).filter(
			func(f: RefCounted) -> bool: return f != target))
	for f: RefCounted in foes:
		if out.size() >= int(move.count):
			break
		var from := Vector2(f.pos.x, f.pos.z)
		if out.any(func(h: Vector3) -> bool: return from.distance_to(Vector2(h.x, h.z)) <= float(move.reach)):
			continue
		var spot := _shelter(sim, c, move, from, f.pos.y, float(move.offset), float(move.reach), out)
		out.append(spot if spot != Vector3.INF else f.pos) # nulle part ailleurs : là où il est
	var here := Vector2(c.pos.x, c.pos.z)
	while out.size() < int(move.count):
		var more := _shelter(sim, c, move, here, c.pos.y, float(move.offset) + float(c.stats.get("girth", 0.0)),
				float(move.radius) * 0.85, out)
		if more == Vector3.INF:
			break
		out.append(more)
	return out


## Une place libre entre « near » et « far » m de « from », ou INF.
static func _shelter(sim: RefCounted, c: RefCounted, move: Dictionary, from: Vector2, level: float,
		near: float, far: float, taken: Array) -> Vector3:
	var rng: RandomNumberGenerator = sim.population.rng
	var here := Vector2(c.pos.x, c.pos.z)
	var hole := float(move.hole)
	for attempt in FREE_TRIES:
		var p := from + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(near, far)
		if p.distance_to(here) > float(move.radius) - hole or p.distance_to(here) < hole + float(c.stats.get("girth", 0.0)) \
				or not sim.ground.is_free(p.x, p.y):
			continue
		var at := floor_at(sim, p)
		if absf(at.y - level) <= SHELTER_LEVEL and not taken.any(func(h: Vector3) -> bool:
				return p.distance_to(Vector2(h.x, h.z)) < hole * 2.0 + SHELTER_GAP) \
				and sim.ground.line_clear(Vector3(from.x, level + 1.0, from.y), at + Vector3.UP):
			return at
	return Vector3.INF
