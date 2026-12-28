extends RefCounted
## Un boss n'est pas là à attendre : il dort, il est sous terre, il n'est pas encore apparu
## ou il siège, jusqu'à ce qu'on l'approche (accroupi, il faut venir bien plus près) ou qu'on
## le frappe. Réveillé, il ne se rendort jamais. Réglages : « sleep » dans
## creature_catalog.gd {how, range, sneak (accroupi), rise (secondes pour se lever), seat}.
## how : « lying » ou « seated » (on le voit) ; « buried » ou « vanished » (absent).

const HIDDEN := ["buried", "vanished"]
const LEVEL := 6.0 ## au-dessus ou au-dessous de cela, on ne le réveille pas


## À sa naissance.
static func start(sim: RefCounted, c: RefCounted) -> void:
	var sleep: Dictionary = c.stats.get("sleep", {})
	if sleep.is_empty():
		return
	c.boss.asleep = true
	if sleep.has("seat"):
		var seat: Vector2 = sleep.seat
		c.pos = Vector3(seat.x, sim.ground.ground_y(seat.x, seat.y), seat.y)
		sim.population.moved(c)
	if sleep.how in HIDDEN:
		sim.population.hide(c)


## Vrai tant qu'il dort ou se lève : il ne décide rien.
static func busy(c: RefCounted) -> bool:
	return c.boss.has("asleep") or c.boss.has("risen")


## Part faite de son lever : 0 endormi, 1 debout.
static func progress(sim: RefCounted, c: RefCounted) -> float:
	if c.boss.has("asleep"):
		return 0.0
	if not c.boss.has("risen"):
		return 1.0
	return clampf(1.0 - (float(c.boss.risen) - sim.time) / float(c.stats.sleep.rise), 0.01, 0.99)


static func step(sim: RefCounted, c: RefCounted) -> void:
	var m: Dictionary = c.boss
	if m.has("asleep"):
		if c.last_hurt_by > 0 or _disturbed(sim, c):
			_wake(sim, c)
	elif m.has("risen"):
		var sleep: Dictionary = c.stats.sleep
		if sleep.has("seat"): # il descend de son siège jusqu'à sa place
			var at: Vector2 = (sleep.seat as Vector2).lerp(c.home, progress(sim, c))
			c.pos = Vector3(at.x, sim.ground.ground_y(at.x, at.y), at.y)
			sim.population.moved(c)
		if sim.time >= float(m.risen):
			m.erase("risen")


static func _disturbed(sim: RefCounted, c: RefCounted) -> bool:
	var sleep: Dictionary = c.stats.sleep
	for f: RefCounted in sim.fighters_near(c.pos, float(sleep.range)):
		if f.kind != "" or absf(f.pos.y - c.pos.y) > LEVEL:
			continue
		var gap := Vector2(f.pos.x - c.pos.x, f.pos.z - c.pos.z).length()
		if gap <= float(sleep.sneak if f.crouched else sleep.range) \
				and sim.ground.line_clear(c.pos + Vector3.UP, f.pos + Vector3.UP):
			return true
	return false


static func _wake(sim: RefCounted, c: RefCounted) -> void:
	var sleep: Dictionary = c.stats.sleep
	c.boss.erase("asleep")
	c.boss.risen = sim.time + float(sleep.rise)
	if sleep.how in HIDDEN:
		sim.population.show(c)
	if c.stats.get("din", true):
		sim.events.append({"t": "din", "id": c.id, "pos": c.pos, "kind": c.kind})
