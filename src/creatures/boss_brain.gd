extends "res://src/creatures/creature_brain.gd"
## Décisions d'un mini-boss : qui viser, quelle attaque lancer, où se placer. Les attaques
## elles-mêmes sont appliquées par boss_moves.gd, dans la simulation.

const Moves := preload("res://src/creatures/boss_catalog.gd")

const SWITCH := 0.75   ## il change de cible si l'autre est à moins de cette part de la distance
const SLACK := 1.5     ## marge autour de la distance qu'il garde


func think(c: Creature) -> void:
	var m := c.boss
	var foe := _pick_target(c)
	if foe == null:
		c.foe = 0
		m.want = ""
		# Un coup reçu de loin compte aussi : ses blessures ne s'effacent pas sous les tirs.
		var last := float(m.get("fought", -1000.0))
		if c.last_hurt_by > 0:
			last = maxf(last, c.last_hurt_time)
		if _sim.time - last > Moves.RESET_SECONDS:
			c.hp = c.stats.hp
		c.hurry = false
		if _flat(c.pos).distance_to(c.home) > 2.0:
			_go(c, c.home)
		return
	c.foe = foe.id
	m.fought = _sim.time
	if m.has("cast") or _sim.time < float(m.get("busy_until", 0.0)):
		return
	var gap := _flat(c.pos).distance_to(_flat(foe.pos))
	var ready: Array = []
	var waits: Dictionary = m.get("ready", {})
	for key: String in c.stats.moves:
		var move: Dictionary = Moves.MOVES[key]
		if float(waits.get(key, 0.0)) <= _sim.time and gap >= float(move.near) and gap <= float(move.far) \
				and (not move.get("sight", false) or _sim.ground.line_clear(c.pos + Vector3.UP, foe.pos + Vector3.UP)):
			ready.append(key)
	if not ready.is_empty() and _sim.time >= Rules.TRUCE:
		# La disparition passe avant tout : sinon il ne s'en servirait jamais à temps.
		m.want = "mage_blink" if "mage_blink" in ready else ready[_rng.randi_range(0, ready.size() - 1)]


## Le plus proche des intrus, ou qui le frappe ; l'adversaire en cours garde l'avantage.
func _pick_target(c: Creature) -> Fighter:
	var home := Vector3(c.home.x, c.pos.y, c.home.y)
	var best: Fighter = null
	var best_score := INF
	var hitter := _recent_hitter(c)
	for f in _sim.fighters_near(home, float(c.stats.pursuit)):
		var from_home := _flat(f.pos).distance_to(c.home)
		if from_home > float(c.stats.leash) and f != hitter and f.id != c.foe:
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
	if m.has("cast") or _sim.time < float(m.get("busy_until", 0.0)) or m.get("want", "") != "":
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
		elif pos.distance_to(there) <= keep:
			goal = pos
		# Il ne quitte pas son repaire.
		goal = c.home + (goal - c.home).limit_length(float(c.stats.arena))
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
