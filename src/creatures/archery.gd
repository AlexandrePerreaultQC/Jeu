extends RefCounted
## Les gardes armés à distance : qui le devient, et comment il vise et tire. Les valeurs
## sont dans creature_catalog.gd (ARCHERS, RANGED) ; les flèches suivent les règles des
## joueurs (MatchSim).

const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Leash := preload("res://src/creatures/leash.gd")

const CHEST_SHARE := 0.6 ## hauteur visée, en part de la taille
const LANE := 0.8        ## m : un passant si près de la trajectoire retient le tir


## Parmi ces gardes d'un même lieu, la part prévue prend l'arme du lieu (au moins un).
static func equip(guards: Array, place: Variant, rng: RandomNumberGenerator) -> void:
	if guards.is_empty() or not Catalog.ARCHERS.has(place):
		return
	var rule: Dictionary = Catalog.ARCHERS[place]
	var left := guards.duplicate()
	for n in mini(maxi(roundi(guards.size() * float(rule.share)), 1), left.size()):
		arm(left.pop_at(rng.randi_range(0, left.size() - 1)), rule.weapon)


## Remplace son arme et son bouclier ; ses réglages sont une copie de sa ligne du catalogue.
static func arm(c: Creature, weapon: String) -> void:
	var gear: Dictionary = Catalog.RANGED[weapon]
	var stats := c.stats.duplicate()
	stats.merge(gear.stats, true)
	stats.merge(c.stats.get("aim", {}), true)
	var drops: Array = c.stats.drops.filter(func(d: Array) -> bool:
		return d[0] != "weapon" and d[0] != "shield")
	drops.push_front(["weapon", weapon, Rules.WEAPON_ARROWS, float(gear.drop)])
	stats["drops"] = drops
	stats["weapon"] = weapon
	stats["archery"] = gear
	c.stats = stats
	c.weapons[0] = weapon
	c.strength = stats.strength
	c.tempo = stats.swing
	c.shield = 0
	c.arrows = Rules.MAX_ARROWS


## A-t-il le droit de tirer sur celui-là ? Un garde : un hors-la-loi ou qui vient de le
## frapper. La garnison : qui est dans sa cour (« domain »). Un chasseur : tout le monde.
static func may_hit(sim: RefCounted, c: Creature, f: Fighter, grudge: float) -> bool:
	var hit_back: bool = c.last_hurt_by == f.id and sim.time - c.last_hurt_time <= grudge
	if not Leash.allows(c, f, hit_back):
		return false
	if hit_back:
		return true
	if c.stats.has("domain"):
		return sim.ground.gates_open \
				and maxf(absf(f.pos.x), absf(f.pos.z)) <= float(c.stats.domain)
	return f.wanted or c.stats.temper == "hunter"


## À portée, en vue, et personne d'autre que des cibles permises sur le trajet.
static func can_shoot(sim: RefCounted, c: Creature, foe: Fighter, grudge: float) -> bool:
	var gap := c.pos.distance_to(foe.pos)
	if gap > float(c.stats.archery.range):
		return false
	var from := c.pos + Vector3.UP * Rules.SHOT_HEIGHT
	var to := foe.pos + Vector3.UP * (foe.height() * CHEST_SHARE + foe.lift)
	if not sim.ground.line_clear(from, to):
		return false
	for f: Fighter in sim.fighters_near(from.lerp(to, 0.5), gap * 0.5 + LANE):
		if f == foe or may_hit(sim, c, f, grudge):
			continue
		var chest := f.pos + Vector3.UP * (f.height() * CHEST_SHARE + f.lift)
		if Geometry3D.get_closest_point_to_segment(chest, from, to).distance_to(chest) < LANE + f.girth:
			return false
	return true


## L'écart de son prochain tir (radians : de côté, en hauteur), tiré avant de bander.
static func miss(c: Creature, rng: RandomNumberGenerator) -> Vector2:
	var spread := deg_to_rad(float(c.stats.archery.spread))
	return Vector2(rng.randf_range(-spread, spread), rng.randf_range(-spread, spread) * 0.5)


## La ligne de visée à donner à MatchSim : chute et déplacement de la cible compris, à
## l'écart près.
static func aim(c: Creature, foe: Fighter) -> Vector3:
	var gear: Dictionary = c.stats.archery
	var speed: float = Rules.shot(c.weapons[0], Rules.draw_power(float(gear.draw))).speed
	var from := c.pos + Vector3.UP * Rules.SHOT_HEIGHT
	var to := foe.pos + Vector3.UP * (foe.height() * CHEST_SHARE + foe.lift)
	var move := foe.intent.move_dir
	if move.length_squared() > 0.0001:
		to += move.normalized() * foe.speed * float(gear.lead) * from.distance_to(to) / speed
	var flat := Vector2(to.x - from.x, to.z - from.z)
	if flat.length_squared() < 0.01:
		return (to - from).normalized()
	var pitch := Rules.launch_pitch(flat.length(), to.y - from.y, speed) + c.aim_error.y
	var level := flat.normalized().rotated(c.aim_error.x) * cos(pitch)
	return Rules.unzeroed(Vector3(level.x, sin(pitch), level.y), speed)
