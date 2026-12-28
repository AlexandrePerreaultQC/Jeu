extends RefCounted
## Autels et pouvoirs, côté serveur (docs/pouvoirs.md). Un combattant a au plus un
## pouvoir. MatchSim appelle : setup, count_down, act, step ; le serveur lit rested_mask.

const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const PowerRules := preload("res://src/powers/power_rules.gd")
const AltarPlan := preload("res://src/world/altar_plan.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")

const BLAST_REACH := 120.0 ## une boule de feu se voit et s'entend jusque-là

var altars: Array[Dictionary] = []   ## {power, pos}
var rest_until := PackedFloat32Array()
var fireballs: Array[Dictionary] = [] ## {shot, by, pos, dir, done}
var counts := {"gained": 0, "dash": 0, "sprint": 0, "leap": 0, "fire": 0}
var _next_shot := 1


func setup(sim: RefCounted) -> void:
	altars = []
	if MatchSettings.value(sim.data.settings, "powers") != 0:
		altars = AltarPlan.make(sim.data)
	rest_until = PackedFloat32Array()
	rest_until.resize(altars.size())
	fireballs.clear()
	_next_shot = 1
	for key: String in counts:
		counts[key] = 0


# --- Chiffres qui dépendent du pouvoir porté ---------------------------------

static func roll_cost(f: Fighter) -> float:
	return PowerRules.POWERS.dash.cost if f.power == "dash" else Rules.ROLL_COST


static func roll_seconds(f: Fighter) -> float:
	return PowerRules.POWERS.dash.seconds if f.dashing else Rules.ROLL_SECONDS


static func roll_speed(f: Fighter) -> float:
	return PowerRules.POWERS.dash.speed if f.dashing else Rules.ROLL_SPEED


static func roll_safe(f: Fighter) -> float:
	return PowerRules.POWERS.dash.safe if f.dashing else Rules.ROLL_SAFE


static func sprinting(f: Fighter) -> bool:
	return f.sprint_left > 0.0


static func run_pace(f: Fighter) -> float:
	return PowerRules.POWERS.sprint.pace if f.sprint_left > 0.0 else 1.0


# --- Tour d'un combattant ----------------------------------------------------

func count_down(f: Fighter, dt: float) -> void:
	if f.power_cd != 0.0:
		f.power_cd = maxf(f.power_cd - dt, 0.0)
	if f.sprint_left != 0.0:
		f.sprint_left = maxf(f.sprint_left - dt, 0.0)
	if f.sprint_grace != 0.0:
		f.sprint_grace = maxf(f.sprint_grace - dt, 0.0)
	if f.leap_left != 0.0:
		f.leap_left = maxf(f.leap_left - dt, 0.0)


## Geste « pouvoir » demandé. « dir » : direction voulue (bond).
func act(sim: RefCounted, f: Fighter) -> void:
	if not f.intent.power:
		return
	f.intent.power = false
	if f.power == "" or f.kind != "":
		return
	if f.power == "dash": # la touche du pouvoir fait la même chose que celle de la roulade
		f.intent.roll = true
		f.intent.roll_dir = f.intent.power_dir
		return
	if f.power_cd > 0.001 or f.busy() or f.mount != null:
		return
	var stats: Dictionary = PowerRules.POWERS[f.power]
	if f.power == "leap" and not sim.has_footing(f):
		return
	if not sim.spend(f, stats.cost):
		return
	f.power_cd = stats.cooldown
	f.heal_left = 0.0
	f.draw = -1.0
	f.guard = false
	f.crouched = false
	f.channel = -1.0
	match f.power:
		"sprint":
			f.sprint_left = stats.seconds
			f.sprint_grace = float(stats.seconds) + PowerRules.LAG
		"leap":
			var dir := Vector3(f.intent.power_dir.x, 0.0, f.intent.power_dir.z)
			if dir.length_squared() < 0.0001:
				dir = Vector3.FORWARD.rotated(Vector3.UP, f.heading)
			f.leap_dir = dir.normalized()
			f.leap_left = PowerRules.leap_seconds()
			f.leap_base = f.pos.y
		"fire":
			f.cast_left = stats.cast
	counts[f.power] += 1
	sim.events.append({"t": "power_use", "id": f.id, "power": f.power})


## Après les déplacements et les coups : prières, incantations et boules de feu.
func step(sim: RefCounted, turns: Array, spans: PackedFloat32Array) -> void:
	for k in turns.size():
		var f: Fighter = turns[k]
		if f.channel >= 0.0:
			_channel(sim, f, spans[k])
		if f.cast_left > 0.0:
			f.cast_left -= spans[k]
			if f.cast_left < 0.001:
				f.cast_left = 0.0
				_launch(sim, f)
	_fly(sim)


# --- Autels ------------------------------------------------------------------

## Indice de l'autel éveillé à portée, ou -1.
func altar_near(sim: RefCounted, f: Fighter) -> int:
	if f.kind != "" or not f.alive:
		return -1
	for k in altars.size():
		var at: Vector3 = altars[k].pos
		if sim.time >= rest_until[k] and Vector2(at.x - f.pos.x, at.z - f.pos.z).length() \
				<= float(PowerRules.ALTAR.reach) and absf(at.y - f.pos.y) < 2.5:
			return k
	return -1


## Commence à prier à l'autel à portée. Faux s'il n'y a rien à y faire.
func start_channel(sim: RefCounted, f: Fighter) -> bool:
	if f.channel >= 0.0:
		return true
	var k := altar_near(sim, f)
	if k < 0 or f.mount != null or f.busy() or altars[k].power == f.power:
		return false
	f.channel = PowerRules.ALTAR.channel
	f.channel_altar = k
	f.channel_from = f.pos
	sim.events.append({"t": "channel", "id": f.id, "altar": k})
	return true


func _channel(sim: RefCounted, f: Fighter, dt: float) -> void:
	var k := f.channel_altar
	var moved := Vector2(f.pos.x - f.channel_from.x, f.pos.z - f.channel_from.z).length()
	if moved > float(PowerRules.ALTAR.still) or f.busy() or f.guard or f.draw >= 0.0 \
			or f.mount != null or sim.time < rest_until[k]:
		cancel_channel(f)
		return
	f.channel -= dt
	if f.channel > 0.001:
		return
	f.channel = -1.0
	rest_until[k] = sim.time + float(PowerRules.ALTAR.rest)
	grant(sim, f, altars[k].power)


static func cancel_channel(f: Fighter) -> void:
	f.channel = -1.0


## Donne un pouvoir, qui remplace l'ancien.
func grant(sim: RefCounted, f: Fighter, key: String) -> void:
	clear(f)
	f.power = key
	counts.gained += 1
	sim.events.append({"t": "power_gain", "id": f.id, "power": key})


## Plus de pouvoir ni d'effet en cours (mort, remplacement).
static func clear(f: Fighter) -> void:
	f.power = ""
	f.power_cd = 0.0
	f.sprint_left = 0.0
	f.sprint_grace = 0.0
	f.cast_left = 0.0
	f.leap_left = 0.0
	f.channel = -1.0


## Autels endormis, un bit chacun.
func rested_mask(time: float) -> int:
	var mask := 0
	for k in altars.size():
		if time < rest_until[k]:
			mask |= 1 << k
	return mask


# --- Boule de feu ------------------------------------------------------------

func _launch(sim: RefCounted, f: Fighter) -> void:
	var aim := f.intent.aim.normalized() if f.intent.aim.length_squared() > 0.0001 \
			else Vector3.FORWARD.rotated(Vector3.UP, f.heading)
	var from: Vector3 = f.pos + Vector3.UP * Rules.SHOT_HEIGHT
	fireballs.append({"shot": _next_shot, "by": f.id, "pos": from, "from": from, "dir": aim,
			"done": 0.0})
	sim.events.append({"t": "fireball", "id": f.id, "shot": _next_shot, "pos": from, "dir": aim,
			"reach": BLAST_REACH})
	f.engaged_until = sim.time + Rules.ENGAGED_SECONDS
	_next_shot += 1


func _fly(sim: RefCounted) -> void:
	var stats: Dictionary = PowerRules.POWERS.fire
	var kept: Array[Dictionary] = []
	for ball in fireballs:
		var from: Vector3 = ball.pos
		var to: Vector3 = from + ball.dir * float(stats.speed) * Rules.TICK
		var clear_share: float = sim.ground.ray_hit(from, to)
		var boom := clear_share < 1.0
		if boom:
			to = from.lerp(to, clear_share)
		var owner: Fighter = sim.being(ball.by)
		var direct: Fighter = null
		var at := INF
		for other: Fighter in sim.targets(owner, (from + to) * 0.5, from.distance_to(to) + 3.0):
			if other.id == ball.by or other.rolling_safe():
				continue
			var pair := Geometry3D.get_closest_points_between_segments(from, to,
					other.pos + Vector3.UP * 0.3, other.pos + Vector3.UP * maxf(other.height(), 0.3))
			if pair[0].distance_to(pair[1]) < 0.7 + other.girth and from.distance_to(pair[0]) < at:
				direct = other
				at = from.distance_to(pair[0])
		if direct != null:
			to = from.lerp(to, clampf(at / maxf(from.distance_to(to), 0.001), 0.0, 1.0))
			boom = true
		ball.done += from.distance_to(to)
		ball.pos = to
		if boom or ball.done >= float(stats.range):
			_explode(sim, ball, owner, direct)
		else:
			kept.append(ball)
	fireballs = kept


## « owner » n'est pas brûlé par son propre souffle, ni ses coéquipiers.
func _explode(sim: RefCounted, ball: Dictionary, owner: Fighter, direct: Fighter) -> void:
	var stats: Dictionary = PowerRules.POWERS.fire
	var at: Vector3 = ball.pos
	var back: Vector3 = at - ball.dir * 0.3 # le mur touché ne protège pas de son propre côté
	var radius: float = stats.radius
	for other: Fighter in sim.targets(owner, at, radius + 2.0):
		if other == owner or other.rolling_safe():
			continue
		var chest := other.pos + Vector3.UP * minf(1.0, other.height())
		var gap := maxf(chest.distance_to(at) - other.girth, 0.0)
		if other != direct and (gap > radius or not sim.ground.line_clear(back, chest)):
			continue
		var share := 1.0 if other == direct else lerpf(1.0, stats.edge, gap / radius)
		var from := Vector2(at.x - other.pos.x, at.z - other.pos.z)
		if other == direct:
			from = Vector2(-ball.dir.x, -ball.dir.z)
		sim.hit(other, ball.by, float(stats.damage) * share, "fireball", from, false, ball.from)
	sim.events.append({"t": "fireball_end", "id": ball.by, "shot": ball.shot, "pos": at,
			"reach": BLAST_REACH})
