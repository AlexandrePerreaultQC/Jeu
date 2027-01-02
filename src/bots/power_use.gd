extends RefCounted
## Ce qu'un bot fait des autels et des pouvoirs : aller en chercher un quand rien ne
## presse, puis s'en servir. Le Dash n'a rien à demander : il remplace la roulade.

const Rules := preload("res://src/game/rules.gd")
const PowerRules := preload("res://src/powers/power_rules.gd")

const SEEK := 70.0              ## il ne fait pas un plus grand détour pour un autel
## Une fois parti vers un autel, il le garde jusque-là : le chemin peut d'abord l'en éloigner,
## et l'abandonner à 70 m le ferait aller et venir sur place.
const KEEP := 140.0
const CHANCE := 0.04            ## par tic, quand l'occasion est là
const FIRE_NEAR := 7.0
const FIRE_FAR := 28.0
const FIRE_KEEP := 20.0         ## endurance gardée après l'incantation
const FIRE_ERROR := 0.06        ## erreur de visée (radians) du bot le moins habile
const ESCAPE_GAP := 10.0        ## en fuite, ennemi plus près : grand saut pour s'en défaire
const CHASE_GAP := Vector2(9.0, 16.0) ## grand saut pour fondre sur l'ennemi
const JUMP_CHANCE := 0.006      ## par tic, quand l'occasion est là
const JUMP_KEEP := 40.0         ## endurance gardée après le saut
const SPRINT_GAP := 18.0

var _altar := -1                ## autel visé


## Aller prier à un autel voisin ? Vrai si le bot s'en occupe à ce tour.
func seek(sim: RefCounted, brain: RefCounted, nav: RefCounted, pos: Vector2, safe: float) -> bool:
	var f: RefCounted = brain.f
	if f.power != "" or f.mount != null or brain.team.leader != null:
		_altar = -1
		return false
	var chosen := _altar
	_altar = -1
	var best := SEEK
	for k in sim.powers.altars.size():
		var at: Vector3 = sim.powers.altars[k].pos
		var spot := Vector2(at.x, at.z)
		if sim.time < sim.powers.rest_until[k] or spot.length() >= safe:
			continue
		if k == chosen and pos.distance_to(spot) < KEEP:
			_altar = k
			break
		if pos.distance_to(spot) < best:
			best = pos.distance_to(spot)
			_altar = k
	if _altar < 0:
		return false
	var at: Vector3 = sim.powers.altars[_altar].pos
	if sim.powers.altar_near(sim, f) == _altar:
		brain.halt()
		f.intent.pickup = Rules.PICK_NEAREST
		return true
	if brain.walk_to(nav, pos, Vector2(at.x, at.z), false):
		return true
	_altar = -1 # injoignable d'ici : il ne doit pas en masquer un autre
	return false


## À chaque tic, après la conduite : prier sans bouger, sauter, ou lancer son pouvoir.
func steer(sim: RefCounted, brain: RefCounted, enemy: RefCounted, fleeing: bool,
		skill: float) -> void:
	var f: RefCounted = brain.f
	var intent: RefCounted = f.intent
	if f.channel >= 0.0:
		intent.move_dir = Vector3.ZERO
		intent.run = false
		return
	if enemy == null or not enemy.alive:
		return
	var to: Vector3 = enemy.pos - f.pos
	var gap := Vector2(to.x, to.z).length()
	# Pas face à un monstre : l'élan du saut l'emporterait à travers les zones annoncées.
	if enemy.get("stats") == null:
		_jump(sim, f, gap, Vector3(to.x, 0.0, to.z).normalized(), fleeing)
	if f.power == "":
		return
	if f.cast_left > 0.0: # il suit sa cible jusqu'au lancer
		var chest: Vector3 = enemy.pos + Vector3.UP * 1.0 - (f.pos + Vector3.UP * Rules.SHOT_HEIGHT)
		intent.aim = chest.normalized().rotated(Vector3.UP,
				sin(f.id + floorf(sim.time)) * FIRE_ERROR * (1.0 - skill))
		return
	if f.power_cd > 0.0 or f.busy():
		return
	var dir := Vector3(to.x, 0.0, to.z).normalized()
	match f.power:
		"fire":
			if gap >= FIRE_NEAR and gap <= FIRE_FAR \
					and f.stamina >= PowerRules.POWERS.fire.cost + FIRE_KEEP \
					and sim.rng.randf() < CHANCE \
					and sim.ground.line_clear(f.pos + Vector3.UP * 1.4, enemy.pos + Vector3.UP):
				_use(intent, dir)
		"sprint":
			if (fleeing or gap > SPRINT_GAP) and intent.run:
				_use(intent, dir)


## Le grand saut de tous : pour s'enfuir ou pour fondre sur l'ennemi.
static func _jump(sim: RefCounted, f: RefCounted, gap: float, toward: Vector3,
		fleeing: bool) -> void:
	if f.mount != null or f.busy() or f.leap_left > 0.0 or f.stamina < Rules.JUMP.cost + JUMP_KEEP:
		return
	var wanted := gap < ESCAPE_GAP if fleeing else gap > CHASE_GAP.x and gap < CHASE_GAP.y
	if wanted and sim.rng.randf() < JUMP_CHANCE:
		f.intent.jump = true
		f.intent.jump_dir = -toward if fleeing else toward


static func _use(intent: RefCounted, dir: Vector3) -> void:
	intent.power = true
	intent.power_dir = dir
