extends RefCounted
## La météorite du milieu de partie : elle vise une place vide près du plus grand tueur, tombe
## vite de très haut, écrase qui reste dessous, et il en sort le golem de magma. Aucun nœud.
## Interface : setup, step, mark (ce que voient les clients), threat (pour les bots).

const Rules := preload("res://src/game/rules.gd")
const Data := preload("res://src/game/meteor_rules.gd")
const IslandData := preload("res://src/world/island_data.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const Fighter := preload("res://src/game/fighter.gd")

const GROUP := 5000           ## bande du golem (population.gd)

enum Phase { OFF, WAITING, FALLING, LANDED }

var phase := Phase.OFF
var spot := Vector3.ZERO
var impact_at := 0.0
var hunter := 0               ## le plus grand tueur visé
var golem := 0                ## son numéro, une fois sorti du cratère

var _rng := RandomNumberGenerator.new()
var _retry_at := 0.0


func setup(sim: RefCounted) -> void:
	_rng.seed = sim.seed_for("meteor")
	phase = Phase.WAITING if MatchSettings.value(sim.data.settings, "golem") > 0 else Phase.OFF
	spot = Vector3.ZERO
	impact_at = 0.0
	hunter = 0
	golem = 0
	_retry_at = 0.0


## À appeler avant que les dégâts du tic soient appliqués.
func step(sim: RefCounted) -> void:
	if phase == Phase.WAITING and due(sim) and sim.time >= _retry_at:
		if not launch(sim):
			_retry_at = sim.time + Data.RETRY
	elif phase == Phase.FALLING and sim.time >= impact_at - 0.001:
		_land(sim)


## Le milieu de partie est-il venu ?
func due(sim: RefCounted) -> bool:
	return sim.gate_time < 0.0 and sim.time >= Data.EARLIEST and (sim.time >= Data.LATEST
			or sim.alive_count <= int(sim.fighters.size() * Data.ALIVE_SHARE))


## Lance la chute. Faux : aucune place libre pour l'instant.
func launch(sim: RefCounted) -> bool:
	var prey := _deadliest(sim)
	if prey == null:
		return false
	var at := _find_spot(sim, Vector2(prey.pos.x, prey.pos.z))
	if at == Vector2.INF:
		return false
	phase = Phase.FALLING
	hunter = prey.id
	spot = Vector3(at.x, sim.ground.ground_y(at.x, at.y), at.y)
	impact_at = sim.time + Data.FALL_SECONDS
	sim.events.append({"t": "meteor", "pos": spot, "seconds": Data.FALL_SECONDS, "hunter": hunter})
	return true


## Ce que voient les clients : {} avant la chute ; « left » à 0 une fois tombée.
func mark(time: float) -> Dictionary:
	if phase != Phase.FALLING and phase != Phase.LANDED:
		return {}
	return {"pos": spot, "left": maxf(impact_at - time, 0.0) if phase == Phase.FALLING else 0.0,
			"fall": Data.FALL_SECONDS, "radius": Data.RADIUS}


## Le point d'impact tant qu'elle tombe, INF sinon.
func threat() -> Vector3:
	return spot if phase == Phase.FALLING else Vector3.INF


## Le combattant debout qui en a éliminé le plus ; à égalité, au sort.
func _deadliest(sim: RefCounted) -> Fighter:
	var best: Array[Fighter] = []
	var most := -1
	for f: Fighter in sim.fighters:
		if not f.alive or f.kills < most:
			continue
		if f.kills > most:
			most = f.kills
			best.clear()
		best.append(f)
	return best[_rng.randi_range(0, best.size() - 1)] if not best.is_empty() else null


func _find_spot(sim: RefCounted, around: Vector2) -> Vector2:
	for attempt in Data.TRIES:
		# D'abord près de lui, puis de plus en plus loin.
		var reach := lerpf(Data.FAR, Data.FARTHEST, maxf(float(attempt) / Data.TRIES - 0.5, 0.0) * 2.0)
		var p := around + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(Data.NEAR, reach)
		if fits(sim, p):
			return p
	return Vector2.INF


## Une place vide : au sec, à plat, dégagée, personne dessus.
func fits(sim: RefCounted, p: Vector2) -> bool:
	var data: IslandData = sim.data
	var edge := IslandData.HALF - 20.0
	if absf(p.x) > edge or absf(p.y) > edge \
			or maxf(absf(p.x), absf(p.y)) < IslandData.CASTLE_HALF + Data.CASTLE_GAP:
		return false
	var safe := float(sim.mist.radius)
	if safe > 0.0:
		safe = minf(safe, float(sim.mist.get("next_radius", safe)))
		if p.length() > safe - Data.MIST_GAP:
			return false
	var base: float = data.height_at(p.x, p.y)
	if base < Data.DRY:
		return false
	for lair: Dictionary in data.lairs:
		if p.distance_to(lair.pos) < Data.LAIR_GAP:
			return false
	for v in data.villages:
		if p.distance_to(v.pos) < float(v.radius):
			return false
	for k in 17:
		var q := p if k == 16 else p + Vector2.from_angle(k * TAU / 8.0) * Data.CLEAR * (1.0 if k < 8 else 0.5)
		if not sim.ground.is_free(q.x, q.y) or not sim.ground.homes.at(q.x, q.y).is_empty() \
				or absf(data.height_at(q.x, q.y) - base) > Data.LEVEL \
				or sim.ground.in_cover(Vector3(q.x, data.height_at(q.x, q.y), q.y), true):
			return false
	for f: Fighter in sim.fighters:
		if f.alive and Vector2(f.pos.x, f.pos.z).distance_to(p) < Data.EMPTY:
			return false
	return true


func _land(sim: RefCounted) -> void:
	phase = Phase.LANDED
	sim.events.append({"t": "meteor_impact", "pos": spot})
	for f: Fighter in sim.fighters_near(spot, Data.RADIUS):
		sim.crush(f, "meteor")
	for c: Fighter in sim.population.near(spot, Data.RADIUS):
		sim.crush(c, "meteor")
	var c: Fighter = sim.population.add(sim, Data.BOSS, Vector2(spot.x, spot.z), GROUP, -1)
	golem = c.id
	c.steady_until = INF
	c.boss["busy_until"] = sim.time + Data.WAKE
	c.span_ticks = 1
	sim.population.bosses.append(c)
	sim.population.casters.append(c)
