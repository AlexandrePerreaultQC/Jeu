extends "res://src/creatures/creature_brain.gd"
## Décisions d'un boss : qui viser, quelle attaque lancer, où se placer. Les attaques
## elles-mêmes sont appliquées par boss_moves.gd, dans la simulation.

const Moves := preload("res://src/creatures/boss_catalog.gd")
const Cast := preload("res://src/creatures/boss_moves.gd")
const BossWake := preload("res://src/creatures/boss_wake.gd")

const SWITCH := 0.75   ## il change de cible si l'autre est à moins de cette part de la distance
const SLACK := 1.5     ## marge autour de la distance qu'il garde


func think(c: Creature) -> void:
	var m := c.boss
	if m.get("aloft", false) or BossWake.busy(c): # en vol (dragon_quest.gd) ou endormi
		return
	_mend(c)
	if c.stats.has("roams"):
		c.home = _flat(c.pos)
		_unstick(c)
	var foe := _pick_target(c)
	if foe == null:
		c.foe = 0
		m.want = ""
		# Un coup reçu de loin compte aussi : ses blessures ne s'effacent pas sous les tirs.
		# Sauf celles de la garnison, que rien ne blesse de dehors.
		var last := float(m.get("fought", -1000.0))
		if c.last_hurt_by > 0 and not c.stats.has("domain"):
			last = maxf(last, c.last_hurt_time)
		if _sim.time - last > float(c.stats.get("reset", Moves.RESET_SECONDS)):
			c.hp = c.stats.hp
		c.hurry = false
		m.erase("close_since")
		if _flat(c.pos).distance_to(c.home) > 2.0:
			_go(c, c.home)
		elif c.stats.has("still"):
			_stop(c)
			c.heading = PI
		elif c.stats.has("hunt"):
			_prowl(c)
		return
	c.foe = foe.id
	m.fought = _sim.time
	var gap := _flat(c.pos).distance_to(_flat(foe.pos))
	if c.stats.has("fierce"):
		c.pace = float(c.stats.pace) * (Moves.RAGE_PACE if Cast.enraged(c) else 1.0)
	if m.has("cast") or _sim.time < float(m.get("busy_until", 0.0)):
		return
	var ready: Array = []
	var waits: Dictionary = m.get("ready", {})
	for key: String in Catalog.moves_of(c.stats):
		var move: Dictionary = Moves.MOVES[key]
		if move.has("chain"):
			continue
		# Contre qui reste collé : au bout d'un moment, celle-là passe avant.
		if move.has("cling"):
			if gap > float(move.far):
				m.erase("close_since")
			elif not m.has("close_since"):
				m.close_since = _sim.time
		if float(waits.get(key, 0.0)) <= _sim.time and gap >= float(move.near) and gap <= float(move.far) \
				and (not move.get("sight", false) or _sim.ground.line_clear(c.pos + Vector3.UP, foe.pos + Vector3.UP)) \
				and (move.get("effect", "") != "leap" or Cast.leaps_at(c, _flat(foe.pos)).distance_to(_flat(foe.pos)) <= float(move.radius)):
			ready.append(key)
	if not ready.is_empty() and _sim.time >= _sim.truce:
		var first := ""
		for key: String in ready:
			var move: Dictionary = Moves.MOVES[key]
			if move.has("cling") and _sim.time - float(m.get("close_since", INF)) >= float(move.cling):
				first = key
			elif first == "" and move.has("first"):
				first = key
		# Au sort, sans reprendre ses dernières attaques tant qu'il en a d'autres.
		var recent: Array = m.get("recent", [])
		var fresh: Array = ready.filter(func(k: String) -> bool: return not k in recent)
		var pool: Array = ready if fresh.is_empty() else fresh
		m.want = first if first != "" else _draw(_favour(pool, c.stats.get("own", [])), m)


## Sans personne en vue, il marche vers le combattant le plus proche, qu'il sent de loin.
func _prowl(c: Creature) -> void:
	var near: Fighter = null
	for f in _sim.fighters_near(c.pos, float(c.stats.hunt)):
		if not _sim.is_hidden(f) and (near == null or c.pos.distance_to(f.pos) < c.pos.distance_to(near.pos)):
			near = f
	if near == null:
		_stop(c)
		return
	c.hurry = false
	if c.path_at >= c.path.size():
		var pos := _flat(c.pos)
		_go(c, pos + (_flat(near.pos) - pos).limit_length(float(c.stats.arena)))


## Une fois sur OWN_SHARE, seulement ses attaques à lui : on le reconnaît vite des autres
## versions du même boss.
func _favour(pool: Array, own: Array) -> Array:
	var mine := pool.filter(func(k: String) -> bool: return k in own)
	return mine if not mine.is_empty() and _rng.randf() < Moves.OWN_SHARE else pool


## Au sort, les attaques pas encore montrées d'abord ; ensuite, plus une n'a pas servi depuis
## longtemps, plus elle a de chances.
func _draw(pool: Array, m: Dictionary) -> String:
	var seen: Dictionary = m.get("seen", {})
	var never: Array = pool.filter(func(k: String) -> bool: return not seen.has(k))
	if not never.is_empty():
		return never[_rng.randi_range(0, never.size() - 1)]
	var total := int(m.get("casts", 0))
	var weights := PackedFloat32Array()
	for key: String in pool:
		var age := mini(total - int(seen.get(key, -Moves.STALE)), Moves.STALE)
		weights.append(float(age * age * age) + 1.0)
	return pool[_rng.rand_weighted(weights)]


## Le plus proche des intrus, ou qui le frappe ; l'adversaire en cours garde l'avantage.
func _pick_target(c: Creature) -> Fighter:
	var home := Vector3(c.home.x, c.pos.y, c.home.y)
	var best: Fighter = null
	var best_score := INF
	var hitter := _recent_hitter(c)
	var around := _sim.fighters_near(home, float(c.stats.pursuit))
	if c.stats.get("monster", false): # les gardes qui viennent à lui
		for other in _sim.population.near(home, float(c.stats.pursuit)):
			if other.stats.temper == "guard" and (other.foe == c.id or other == hitter):
				around.append(other)
	for f in around:
		var from_home := _flat(f.pos).distance_to(c.home)
		if not _engages(c, f) or (from_home > float(c.stats.leash) and f != hitter and f.id != c.foe):
			continue
		var gap := _flat(c.pos).distance_to(_flat(f.pos))
		if gap > HIDDEN_SIGHT and _sim.is_hidden(f):
			continue
		var score := gap * (SWITCH if f.id == c.foe else 1.0) * (SWITCH if f == hitter else 1.0)
		if score < best_score:
			best_score = score
			best = f
	return best


func steer(c: Creature, dt: float) -> void:
	var m := c.boss
	var intent := c.intent
	var foe: Fighter = _sim.being(c.foe) if c.foe != 0 else null
	if m.has("cast") or _sim.time < float(m.get("busy_until", 0.0)) or m.get("want", "") != "" \
			or m.get("aloft", false) or BossWake.busy(c):
		intent.move_dir = Vector3.ZERO
		intent.attack = false
		intent.block = false
		return
	if foe != null:
		c.hurry = true
		var pos := _flat(c.pos)
		var there := _flat(foe.pos)
		var keep: float = c.stats.keep
		var goal := there
		if pos.distance_to(there) < keep - SLACK and keep > 5.0:
			goal = pos + there.direction_to(pos) * 4.0
		elif pos.distance_to(there) <= keep \
				and _sim.ground.line_clear(c.pos + Vector3.UP, foe.pos + Vector3.UP):
			goal = pos # un rocher entre eux : il ne reste pas planté derrière, il le contourne
		# Il ne quitte pas son repaire.
		goal = c.home + (goal - c.home).limit_length(float(c.stats.arena))
		if c.stats.has("domain"):
			var edge: float = float(c.stats.domain) - 1.0
			goal = goal.clamp(Vector2(-edge, -edge), Vector2(edge, edge))
		if goal.distance_to(pos) < 0.5:
			_stop(c)
		else:
			_go(c, goal)
	var kept := c.foe
	c.foe = 0 # la conduite ordinaire ne frappe pas : ses coups sont ses attaques
	super.steer(c, dt)
	c.foe = kept
	if foe != null:
		var to := foe.pos - c.pos
		if Vector2(to.x, to.z).length() > 0.05:
			intent.aim = Vector3(to.x, 0.0, to.z).normalized()
