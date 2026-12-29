extends RefCounted
## Décisions des animaux et des habitants. Un seul cerveau pour tous : ce qui change
## d'une créature à l'autre est dans sa ligne du catalogue, sa mémoire dans Creature.

const Rules := preload("res://src/game/rules.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")
const Weather := preload("res://src/world/weather.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Music := preload("res://src/game/music.gd")
const Tunes := preload("res://src/audio/tunes.gd")
const Trading := preload("res://src/game/trading.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const ThroneHall := preload("res://src/world/throne_hall.gd")
const Archery := preload("res://src/creatures/archery.gd")
const Routine := preload("res://src/creatures/routine_catalog.gd")
const Leash := preload("res://src/creatures/leash.gd")
const ConvoyData := preload("res://src/creatures/convoy_catalog.gd")
const Patrol := preload("res://src/world/cave_catalog.gd").PATROL

const FLEE_STEP := 12.0       ## longueur d'une course de fuite
const FLEE_SECONDS := 4.0
const REST_MIN := 2.0         ## pause entre deux promenades
const REST_MAX := 9.0
const LOSE_FACTOR := 1.8      ## il perd de vue à `notice` fois ceci
const GIVE_UP_SECONDS := 8.0  ## après avoir abandonné, il laisse tranquille
const HIDDEN_SIGHT := 4.0     ## quelqu'un de caché n'est vu que de tout près
const BLOCK_SECONDS := 0.6
const KEEP_MIN := 12.0        ## portée de vue au moins aussi grande pour garder un adversaire
const GRUDGE_SECONDS := 6.0   ## temps pendant lequel un coup reçu appelle une riposte
const BLOCK_REACH := 4.0      ## il lève sa garde contre un coup parti de moins loin
const STRAY_FACTOR := 1.5     ## à plus de `roam` fois ceci de chez lui, il rentre
const HOP := 15.0             ## bond vers la maison quand aucun chemin court n'y mène
const CLIMB_SLACK := 0.1       ## sur les marches, un point n'est atteint que de tout près
const CLIMB_JOIN := 2.0        ## à cette distance d'un escalier, on le vise précisément
const PATH_REFRESH := 4.0     ## la cible a bougé d'autant : nouveau chemin
const POST_SLACK := 0.5        ## à cette distance de sa place, il y est
const WORK_SLACK := 0.05       ## à son poste (enclume, canne à pêche), il va jusqu'au bout : ses outils touchent l'ouvrage
const SCARE_SECONDS := 1.5     ## un coup reçu près de lui l'effraie s'il date d'aussi peu
const TRAVEL_RETRY := 4.0      ## sans chemin vers sa place, il réessaie après ce temps
const STUCK_TIME := 4.0        ## moins de STUCK_DIST en ce temps avec un chemin : coincé
const STUCK_DIST := 0.6

var paths_left := 0
var any_wanted := true ## un hors-la-loi quelque part ? Sinon, inutile d'en chercher un

var _sim: MatchSim
var _nav: NavGrid
var _rng: RandomNumberGenerator


func setup(sim: MatchSim, nav: NavGrid) -> void:
	_sim = sim
	_nav = nav
	_rng = sim.population.rng


static func _flat(p: Vector3) -> Vector2:
	return Vector2(p.x, p.z)


# --- Réflexion ---------------------------------------------------------------

func think(c: Creature) -> void:
	if c.round.has("raid"): # à l'affût il se tapit ; tout le reste le relève
		c.cowering = false
		c.intent.crouch = false
	_unstick(c)
	_mend(c)
	var foe := _keep_foe(c)
	if c.stats.has("reset"):
		if c.foe != 0:
			c.fought_at = _sim.time
		elif _sim.time - c.fought_at > float(c.stats.reset):
			c.hp = c.stats.hp
	if foe == null and _sim.time >= _sim.truce:
		foe = _find_foe(c)
		if foe != null:
			_attack(c, foe)
			_call_help(c, foe)
	if foe != null:
		c.lie(false)
		c.cowering = false
		_chase(c, foe)
		return
	if c.asleep:
		if _recent_hitter(c) == null:
			return # il dort : il ne voit rien
		c.lie(false)
	var threat := _find_threat(c)
	if threat != null:
		c.fear = _flat(threat.pos)
		c.fear_until = _sim.time + FLEE_SECONDS
	if c.stats.has("post"):
		_watch_room(c, threat)
	if _sim.time < c.fear_until:
		c.cowering = false
		if c.stats.has("post"):
			_shelter(c)
		else:
			_flee(c)
	elif c.duty != "":
		_alert(c)
	else:
		c.cowering = false
		_stroll(c)


## Un chemin qui n'avance plus (poussé contre un mur ou un meuble) est abandonné : le
## prochain part d'où il est. Sans cela, l'habitant restait contre le mur toute la partie.
func _unstick(c: Creature) -> void:
	var pos := _flat(c.pos)
	if c.path_at >= c.path.size() or pos.distance_to(c.anchor) > STUCK_DIST:
		c.anchor = pos
		c.anchor_at = _sim.time
	elif _sim.time - c.anchor_at > STUCK_TIME:
		c.anchor_at = _sim.time
		c.path = PackedVector2Array()
		c.rest_until = 0.0


# --- Alerte au village (alarm.gd) ---------------------------------------------

func _alert(c: Creature) -> void:
	c.hurry = true
	var pos := _flat(c.pos)
	var near: float = Routine.ALARM.look_near if c.duty == "look" else Routine.ARRIVE
	# La cloche : la corde pend du puits, on la tire de n'importe quel côté.
	var at_bell: bool = c.duty == "ring" and pos.distance_to(
			IslandData.well_of(_sim.data.villages[c.village])) <= float(Routine.BELL.reach)
	if pos.distance_to(c.duty_at) > near and not at_bell:
		c.cowering = false
		if c.path_at >= c.path.size() and _sim.time >= c.rest_until:
			c.rest_until = _sim.time + 0.5
			if not _go(c, c.duty_at):
				c.rest_until = _sim.time + TRAVEL_RETRY
		return
	_stop(c)
	match c.duty:
		"hide":
			c.cowering = true
		"ring":
			_sim.population.alarm.ring(_sim, c)
		"look":
			var to := c.duty_at - pos
			if to.length() > 0.2:
				c.heading = atan2(-to.x, -to.y)


## L'adversaire en cours, ou null s'il est mort, perdu de vue ou trop loin de chez soi.
func _keep_foe(c: Creature) -> Fighter:
	if c.foe == 0:
		return null
	var foe := _sim.being(c.foe)
	# Un garde ne poursuit que les hors-la-loi et qui vient de le frapper.
	var just: bool = c.stats.temper != "guard" or foe.wanted or _is_monster(foe) \
			or _recent_hitter(c) == foe
	# Au-delà de la laisse, il abandonne sans rancune : il reprendra s'il le revoit près.
	if foe.alive and just and Leash.allows(c, foe, _recent_hitter(c) == foe):
		var gap := c.pos.distance_to(foe.pos)
		var pursuit: float = c.stats.get("pursuit", 0.0)
		var sight: float = maxf(maxf(_notice(c), KEEP_MIN) * LOSE_FACTOR, pursuit)
		var leash: float = maxf(float(c.stats.leash), pursuit)
		if _seeks(c, foe):
			sight = maxf(sight, Catalog.ALARM_RADIUS)
			leash *= Catalog.SEEK_LEASH
		# Même loin de chez lui, on rend les coups.
		var near_home := _flat(c.pos).distance_to(c.home) < leash or _recent_hitter(c) == foe
		if gap < sight and near_home and _engages(c, foe) \
				and not (gap > HIDDEN_SIGHT and _sim.unseen_from(_eye(c), foe)):
			return foe
		c.given_up[c.foe] = _sim.time + GIVE_UP_SECONDS
	_calm(c)
	return null


## La garnison ne s'en prend qu'à qui est entré dans la salle du trône, et ne lâche pas
## sa cible quand elle recule dans l'embrasure.
func _engages(c: Creature, f: Fighter) -> bool:
	if not Leash.allows(c, f, _recent_hitter(c) == f):
		return false
	if not c.stats.has("domain"):
		return true
	return _sim.ground.gates_open and (maxf(absf(f.pos.x), absf(f.pos.z)) <= float(c.stats.domain)
			or (c.foe == f.id and ThroneHall.in_doorway(f.pos.x, f.pos.z)))


## Plus personne de nettement entré dans la salle depuis « heal_after » s : la garnison se
## soigne vite (« heal » : part de sa vie par seconde). Qui frappe puis ressort perd tout.
func _mend(c: Creature) -> void:
	if not c.stats.has("entry"):
		return
	var since := minf(_sim.time - c.mended_at, 1.0)
	c.mended_at = _sim.time
	var depth: float = c.stats.entry
	if _sim.fighters_near(Vector3(0.0, c.pos.y, 0.0), float(c.stats.domain) * 1.5).any(
			func(f: Fighter) -> bool: return ThroneHall.entered(f.pos.x, f.pos.z, depth)):
		c.held_at = _sim.time
	elif _sim.time - c.held_at > float(c.stats.heal_after):
		c.hp = minf(c.hp + float(c.stats.hp) * float(c.stats.heal) * since, float(c.stats.hp))


## Un garde et un hors-la-loi : il le cherche sans avoir besoin de le voir.
func _seeks(c: Creature, f: Fighter) -> bool:
	return f.wanted and c.stats.temper == "guard"


func _calm(c: Creature) -> void:
	c.foe = 0
	c.in_reach_since = -1.0
	c.returning = c.ward != Vector2.INF
	_stop(c)
	c.rest_until = 0.0


func _attack(c: Creature, foe: Fighter) -> void:
	c.foe = foe.id
	c.in_reach_since = -1.0
	c.path = PackedVector2Array()


## Distance où il remarque, selon l'heure et le temps.
func _notice(c: Creature) -> float:
	var reach: float = c.stats.notice
	if c.stats.temper == "hunter":
		return reach * (1.0 + Catalog.NIGHT_NOTICE * float(_sim.sky.night))
	return reach * Weather.sight(_sim.sky) if c.is_resident() else reach


## Celui qu'il faut attaquer maintenant, ou null.
func _find_foe(c: Creature) -> Fighter:
	var temper: String = c.stats.temper
	if temper in ["shy", "tame", "meek"]:
		return null
	var hitter := _recent_hitter(c)
	if hitter != null and _engages(c, hitter):
		return hitter
	if temper == "guard":
		var beast := _monster_near(c)
		return beast if beast != null else _nearest(c, Catalog.SEEK_RADIUS, true)
	if temper == "escort":
		return _nearest(c, _notice(c), false, _sim.population.convoy.culprits)
	return _nearest(c, c.stats.close if temper == "defend" else _notice(c))


static func _is_monster(f: Fighter) -> bool:
	return f.kind != "" and f.stats.get("monster", false)


## Un monstre (le golem de magma) près de ce garde, ou null.
func _monster_near(c: Creature) -> Fighter:
	for other in _sim.population.near(c.pos, Catalog.MONSTER_SIGHT):
		if _is_monster(other) and Leash.allows(c, other, false) \
				and c.given_up.get(other.id, 0.0) <= _sim.time \
				and _sim.ground.line_clear(_eye(c), other.pos + Vector3.UP * Rules.SHOT_HEIGHT):
			return other
	return null


## Celui qui vient de le frapper.
func _recent_hitter(c: Creature) -> Fighter:
	if c.last_hurt_by == 0 or _sim.time - c.last_hurt_time > GRUDGE_SECONDS:
		return null
	var by := _sim.being(c.last_hurt_by)
	return by if by.alive else null


## Le combattant le plus proche qu'il remarque.
func _nearest(c: Creature, reach: float, only_wanted := false, among: Variant = null) -> Fighter:
	if only_wanted and not any_wanted:
		return null
	var found: Fighter = null
	var best := INF
	for f in _sim.fighters_near(c.pos, reach):
		var gap := c.pos.distance_to(f.pos)
		if not _engages(c, f) or (among != null and not among.has(f.id)):
			continue
		if gap >= best or (only_wanted and not f.wanted) or c.given_up.get(f.id, 0.0) > _sim.time:
			continue
		if gap > HIDDEN_SIGHT and _sim.unseen_from(_eye(c), f):
			continue
		if _seeks(c, f):
			best = gap
			found = f
			continue
		var share := _sim.sight_factor(f) # 1 debout : la portée seule compte
		if f.speed < Rules.walk_speed(f.boots) + 0.5 and f.tune < 0:
			share *= Catalog.SNEAK_NOTICE
		if share < 1.0 and gap > reach * share:
			continue
		if not _sim.ground.line_clear(_eye(c),
				f.pos + Vector3.UP * Rules.SHOT_HEIGHT):
			continue
		best = gap
		found = f
	return found


static func _eye(c: Creature) -> Vector3:
	return c.pos + Vector3.UP * minf(c.tall, Rules.SHOT_HEIGHT)


## Les semblables tout proches s'en prennent au même adversaire.
func _call_help(c: Creature, foe: Fighter) -> void:
	for other in _sim.population.near(c.pos, Catalog.HELP_RADIUS):
		if other.foe == 0 and other.group == c.group and other.stats.temper == c.stats.temper \
				and Leash.allows(other, foe, false):
			_attack(other, foe)


## Ce qui fait fuir un craintif : tout passant pour une bête ; pour un habitant, celui
## qui le frappe ou un hors-la-loi.
func _find_threat(c: Creature) -> Fighter:
	match c.stats.temper:
		"shy":
			var hitter := _recent_hitter(c)
			return hitter if hitter != null else _nearest(c, _notice(c))
		"tame":
			return _recent_hitter(c)
		"meek":
			var hitter := _recent_hitter(c)
			return hitter if hitter != null else _nearest(c, _notice(c), true)
	return null


# --- La taverne ---------------------------------------------------------------

## Menacé, frappé, ou des coups tout près : la musique s'arrête, il s'écarte, et elle ne
## reprendra qu'après « calm » secondes sans rien de tel.
func _watch_room(c: Creature, threat: Fighter) -> void:
	var source := Vector2.INF
	if threat != null:
		source = _flat(threat.pos)
	else:
		var reach: float = c.stats.earshot
		var around: Array = _sim.fighters_near(c.pos, reach)
		around.append_array(_sim.population.near(c.pos, reach))
		for other: Fighter in around:
			if other.last_hurt_by != 0 and _sim.time - other.last_hurt_time < SCARE_SECONDS:
				source = _flat(other.pos)
				break
	if source == Vector2.INF:
		return
	if _sim.time >= c.fear_until:
		c.path = PackedVector2Array()
	c.fear = source
	c.fear_until = _sim.time + FLEE_SECONDS
	c.quiet_until = _sim.time + float(c.stats.calm)
	c.lift = 0.0
	Music.stop(c)


## Dans une salle, pas de longue course : il gagne le coin le plus éloigné du danger qu'il
## peut atteindre tout droit, et s'y tient.
func _shelter(c: Creature) -> void:
	c.hurry = true
	var pos := _flat(c.pos)
	var best := pos
	for spot in c.refuges:
		if spot.distance_to(c.fear) > best.distance_to(c.fear) + 0.5 \
				and _sim.ground.homes.walk_clear(pos, spot):
			best = spot
	if best != pos:
		_set_path(c, PackedVector2Array([best]))


## Revient à sa place, se tourne vers la salle et, au calme, joue : un air, « loops » fois,
## puis le suivant.
func _keep_post(c: Creature) -> void:
	if _flat(c.pos).distance_to(c.home) > POST_SLACK:
		c.lift = 0.0
		Music.stop(c)
		if c.path_at >= c.path.size() and _sim.time >= c.rest_until:
			c.rest_until = _sim.time + 0.5
			_go(c, c.home)
		return
	c.path = PackedVector2Array()
	c.heading = c.post_heading
	c.lift = c.perch
	if not c.stats.has("plays") or _sim.time < c.quiet_until:
		return
	if c.tune >= 0 and _sim.time - c.tune_since < Tunes.seconds(c.tune) * float(c.stats.loops):
		return
	var songs := Tunes.of(c.stats.plays)
	c.tune_next += 1
	Music.start(_sim, c, songs[c.tune_next % songs.size()])


# --- Déplacements ------------------------------------------------------------

func _chase(c: Creature, foe: Fighter) -> void:
	c.hurry = true
	c.fear_until = 0.0
	if c.shield > 0 or c.stats.has("block"):
		if foe.swing != "" and c.pos.distance_to(foe.pos) < BLOCK_REACH and _sim.time >= c.block_until \
				and _rng.randf() < float(c.stats.get("block", 0.0)):
			c.block_until = _sim.time + BLOCK_SECONDS
	if _can_strike(c, foe) or Leash.beyond(c, foe): # au-delà : il riposte sans avancer
		_stop(c)
	elif not _go(c, _within(c, _flat(foe.pos)), foe.pos.y):
		c.given_up[foe.id] = _sim.time + GIVE_UP_SECONDS
		_calm(c)


## La garnison ne passe pas la porte.
func _within(c: Creature, p: Vector2) -> Vector2:
	if not c.stats.has("domain"):
		return p
	var edge: float = float(c.stats.domain) - 0.5
	return p.clamp(Vector2(-edge, -edge), Vector2(edge, edge))


## Un garde retient son coup tant que son maître arme le sien (« defers »).
func _holds_back(c: Creature) -> bool:
	return c.stats.has("defers") and _sim.population.casters.any(func(o: Creature) -> bool:
			return o.alive and o.kind == c.stats.defers and o.boss.has("cast"))


## Distance d'où il frappe.
func _reach(c: Creature, foe: Fighter) -> float:
	if c.stats.has("archery"):
		return float(c.stats.archery.range) * 0.85
	return float(Rules.WEAPONS[c.weapon()].range) * 0.85 + foe.girth


## À portée, et sans mur entre les deux : sinon il faut passer par la porte.
func _can_strike(c: Creature, foe: Fighter) -> bool:
	if c.stats.has("archery"):
		return Archery.can_shoot(_sim, c, foe, GRUDGE_SECONDS)
	return c.pos.distance_to(foe.pos) <= _reach(c, foe) \
			and absf(foe.pos.y - c.pos.y) < Rules.MELEE_HEIGHT and _sim.ground.line_clear(
			c.pos + Vector3.UP * MatchSim.CHEST, foe.pos + Vector3.UP * MatchSim.CHEST)


func _flee(c: Creature) -> void:
	c.hurry = true
	var pos := _flat(c.pos)
	if c.path_at < c.path.size() and c.path[c.path_at].distance_to(c.fear) > pos.distance_to(c.fear):
		return # déjà lancé dans une bonne direction
	var away := c.fear.direction_to(pos)
	if away == Vector2.ZERO:
		away = Vector2.from_angle(_rng.randf() * TAU)
	# Trop loin de chez lui, il oblique vers la maison.
	if pos.distance_to(c.home) > float(c.stats.leash):
		away = (away + pos.direction_to(c.home)).normalized()
	var tilt := _rng.randf_range(-0.4, 0.4)
	for turn: float in [0.0, 0.7, -0.7, 1.4, -1.4, 2.1, -2.1]:
		var target := pos + away.rotated(turn + tilt) * FLEE_STEP
		if _nav.straight_clear(pos, target):
			_set_path(c, PackedVector2Array([target]))
			return
	# Coincé, dans une maison par exemple : un vrai chemin.
	if not _go(c, pos + away * FLEE_STEP):
		c.path = PackedVector2Array()


## Se promène autour de chez lui, avec des pauses.
func _stroll(c: Creature) -> void:
	c.hurry = false
	if not c.deals.is_empty() and _serve(c):
		return
	if c.stats.has("still"):
		_stand_guard(c)
		return
	if c.stats.has("post"):
		_keep_post(c)
		return
	# Resté en haut : il redescend sans attendre.
	if c.climbs and (c.climb_goal != Vector3.INF or _nav.decks.raised(c.pos)):
		if c.climb_goal == Vector3.INF:
			_go(c, c.home)
		return
	if c.stats.has("escort"):
		_march(c)
		return
	if c.returning:
		_return_to_post(c)
		return
	if not c.round.is_empty():
		_patrol(c)
		return
	if not c.day.is_empty() and _follow_day(c):
		return
	if c.path_at < c.path.size() or _sim.time < c.rest_until:
		return
	c.rest_until = _sim.time + _rng.randf_range(REST_MIN, REST_MAX)
	var pos := _flat(c.pos)
	var roam: float = c.roam_now if c.roam_now >= 0.0 else float(c.stats.roam)
	if pos.distance_to(c.home) > maxf(roam * STRAY_FACTOR, Routine.ARRIVE):
		if not _go(c, c.home):
			# Aucun chemin court : par bonds, sinon il s'installe ici.
			var hop := pos + pos.direction_to(c.home) * HOP
			if _nav.straight_clear(pos, hop):
				_set_path(c, PackedVector2Array([hop]))
			else:
				c.home = pos
		c.rest_until = _sim.time + 0.5
		return
	for attempt in 4:
		var target := c.home + Vector2.from_angle(_rng.randf() * TAU) \
				* _rng.randf_range(minf(2.0, roam), roam)
		if _nav.straight_clear(pos, target):
			_set_path(c, PackedVector2Array([target]))
			return


## La patrouille : toute la bande va d'une étape à l'autre. Le premier arrivé donne le temps de
## la pause ; ensuite l'étape change pour tous. « home » suit : la laisse part de là.
func _patrol(c: Creature) -> void:
	var stops: PackedVector2Array = c.round.stops
	var at := int(c.round.at) % stops.size()
	var stop := stops[at]
	var spot := stop + Vector2.from_angle(c.id * 2.4) * float(Patrol.spread)
	var rest: Array = Patrol.rest
	var arrive: float = Patrol.arrive
	var raid: Dictionary = c.round.get("raid", {}) # sortie d'une bande de camp (camp_raids.gd)
	if not raid.is_empty():
		rest = raid.rest if at == 0 else raid.wait
		if at == 0:
			spot = c.round.posts[c.id] # chacun reprend sa place au camp
			stop = spot
		arrive = Routine.ARRIVE
		stop = spot
	c.home = stop
	if _flat(c.pos).distance_to(stop) <= arrive:
		if float(c.round.until) < 0.0:
			var draw: RandomNumberGenerator = c.round.get("rng", _rng)
			c.round.until = _sim.time + draw.randf_range(rest[0], rest[1])
		elif _sim.time >= float(c.round.until):
			c.round.at = (at + 1) % stops.size()
			c.round.until = -1.0
			c.rest_until = 0.0
			return
		if not raid.is_empty() and at == 1: # à l'affût, tourné vers le chemin
			_stop(c)
			c.cowering = true
			c.intent.crouch = true
			var to: Vector2 = c.round.watch - _flat(c.pos)
			if c.round.watch != Vector2.INF and to.length() > 0.2:
				c.heading = atan2(-to.x, -to.y)
		if c.path_at >= c.path.size():
			return
	if c.path_at < c.path.size() or _sim.time < c.rest_until:
		return
	c.rest_until = _sim.time + 0.5
	if not _go(c, spot):
		c.rest_until = _sim.time + TRAVEL_RETRY


## Un garde du convoi suit sa place à côté de la charrette (convoy.gd la déplace).
func _march(c: Creature) -> void:
	if _flat(c.pos).distance_to(c.home) > ConvoyData.SLOT_SLACK:
		_go(c, c.home)
		return
	_stop(c)
	var cart: Creature = _sim.population.convoy.cart
	if cart != null:
		c.heading = cart.heading


## Un garde qui a lâché prise regagne son poste, au pas, sans en changer.
func _return_to_post(c: Creature) -> void:
	var pos := _flat(c.pos)
	if pos.distance_to(c.home) <= Routine.ARRIVE:
		c.returning = false
		return
	if c.path_at < c.path.size() or _sim.time < c.rest_until:
		return
	c.rest_until = _sim.time + 0.5
	if _go(c, c.home):
		return
	# Aucun chemin court : par bonds, au besoin de biais.
	for turn: float in [0.0, 0.7, -0.7, 1.4, -1.4]:
		var hop := pos + pos.direction_to(c.home).rotated(turn) * HOP
		if _nav.straight_clear(pos, hop):
			_set_path(c, PackedVector2Array([hop]))
			return
	c.rest_until = _sim.time + TRAVEL_RETRY


## Sa journée : va à sa place du moment, sans courir ; le soir, s'y couche. Faux quand il y
## est et peut flâner comme d'ordinaire.
func _follow_day(c: Creature) -> bool:
	var pos := _flat(c.pos)
	var in_bed: bool = c.day.get(c.place, {}).get("place", "") == "bed"
	var roam: float = c.roam_now if c.roam_now >= 0.0 else float(c.stats.roam)
	var near := Routine.ARRIVE if in_bed else maxf(roam * STRAY_FACTOR, Routine.ARRIVE)
	if pos.distance_to(c.home) <= near:
		if not in_bed:
			return false
		_stop(c)
		c.lie(true)
		return true
	if c.path_at >= c.path.size() and _sim.time >= c.rest_until:
		c.rest_until = _sim.time + 0.5
		if not _go(c, c.home):
			c.rest_until = _sim.time + TRAVEL_RETRY
	return true


## Regagne sa place et y attend, tourné vers la porte (+z).
func _stand_guard(c: Creature) -> void:
	if _flat(c.pos).distance_to(c.home) > POST_SLACK:
		if c.path_at >= c.path.size():
			_go(c, c.home)
		return
	_stop(c)
	c.heading = PI


## Un marchand s'arrête et se tourne vers qui s'approche à pied.
func _serve(c: Creature) -> bool:
	var client: Fighter = null
	for f in _sim.fighters_near(c.pos, Trading.REACH):
		if f.mount == null and not f.wanted \
				and (client == null or c.pos.distance_to(f.pos) < c.pos.distance_to(client.pos)):
			client = f
	if client == null:
		return false
	c.path = PackedVector2Array()
	c.rest_until = _sim.time + Trading.PATIENCE
	var to := client.pos - c.pos
	c.heading = atan2(-to.x, -to.z)
	return true


func _set_path(c: Creature, points: PackedVector2Array) -> void:
	c.path = points
	c.path_at = 0


func _stop(c: Creature) -> void:
	c.path = PackedVector2Array()
	c.climb_goal = Vector3.INF


## En ligne droite si possible, sinon par un chemin court. Faux s'il n'y en a pas.
## height : hauteur du but (NAN : au sol) ; qui sait monter y va par les escaliers.
func _go(c: Creature, target: Vector2, height := NAN) -> bool:
	var pos := _flat(c.pos)
	c.climb_goal = Vector3.INF
	if c.climbs:
		if is_nan(height):
			height = _sim.data.height_at(target.x, target.y)
		var goal := Vector3(target.x, height, target.y)
		var way := _nav.decks.route(c.pos, goal)
		if way.has("step"): # sur les marches, la grille n'y connaît rien
			c.climb_goal = goal
			_set_path(c, PackedVector2Array([way.step]))
			return true
		if way.has("to"):
			target = way.to
			# Tout près du pied : de même, sinon un grand pas s'arrête à côté et y reste.
			if pos.distance_to(target) < CLIMB_JOIN and _nav.straight_clear(pos, target):
				c.climb_goal = goal
	if _nav.straight_clear(pos, target):
		_set_path(c, PackedVector2Array([target]))
		return true
	if c.path.size() > 1 and c.path_at < c.path.size() \
			and c.path[-1].distance_to(target) < PATH_REFRESH:
		return true
	if paths_left <= 0:
		return true
	paths_left -= 1
	var found := _nav.path(pos, target)
	if found.is_empty():
		return false
	_set_path(c, found)
	return true


# --- Conduite ----------------------------------------------------------------

func steer(c: Creature, dt: float) -> void:
	var intent := c.intent
	var pos := _flat(c.pos)
	var pace := (Rules.RUN_SPEED if c.hurry else Rules.WALK_SPEED) * c.pace * dt
	# Escaliers : le prochain point de passage est repris à chaque pas, sans à-coups.
	if c.climb_goal != Vector3.INF:
		var way := _nav.decks.route(c.pos, c.climb_goal)
		if way.is_empty():
			c.climb_goal = Vector3.INF
		else:
			_set_path(c, PackedVector2Array([way.get("step", way.get("to"))]))
	var slack := maxf(pace * 0.6, 0.3) if c.climb_goal == Vector3.INF else CLIMB_SLACK
	if c.roam_now == 0.0 and c.path_at == c.path.size() - 1 and c.path[-1] == c.home:
		slack = WORK_SLACK
	while c.path_at < c.path.size() and (pos.distance_to(c.path[c.path_at]) <= slack
			or _sim.ground.obstacles.hides(pos, c.path[c.path_at], c.girth)):
		c.path_at += 1
	var dir := Vector2.ZERO
	if c.path_at < c.path.size():
		var to := c.path[c.path_at] - pos
		dir = to.normalized() * minf(1.0, to.length() / maxf(pace, 0.01))
	intent.run = c.hurry
	intent.attack = false
	intent.block = false
	if dir != Vector2.ZERO:
		intent.aim = Vector3(dir.x, 0.0, dir.y).normalized()
	if c.stats.has("archery") and _shooting(c, dir):
		return
	if c.foe != 0:
		var foe := _sim.being(c.foe)
		var to := foe.pos - c.pos
		if foe.alive and to.length() > 0.05:
			var ready := _can_strike(c, foe)
			if ready:
				dir = Vector2.ZERO
				intent.aim = Vector3(to.x, 0.0, to.z).normalized()
				if c.in_reach_since < 0.0:
					c.in_reach_since = _sim.time
			elif to.length() > _reach(c, foe) + 2.0:
				c.in_reach_since = -1.0
			intent.block = _sim.time < c.block_until
			intent.attack = ready and not intent.block and not _holds_back(c) \
					and _sim.time - c.in_reach_since >= float(c.stats.get("grace", 0.4))
	intent.move_dir = Vector3(dir.x, 0.0, dir.y)


## Conduite d'un tireur face à son adversaire. Faux s'il n'en a pas : la conduite
## ordinaire s'applique, arme abaissée.
func _shooting(c: Creature, dir: Vector2) -> bool:
	var intent := c.intent
	var loaded := c.draw >= 0.0 or c.swing != "" # arc bandé ou arbalète en joue
	var foe := _sim.being(c.foe) if c.foe != 0 else null
	if foe == null or not foe.alive:
		intent.lower = c.draw >= 0.0
		if c.swing != "":
			intent.aim = Vector3.DOWN
		return false
	var ready := _can_strike(c, foe)
	if ready:
		dir = Vector2.ZERO
		if c.in_reach_since < 0.0:
			c.in_reach_since = _sim.time
	elif c.pos.distance_to(foe.pos) > _reach(c, foe) + 2.0:
		c.in_reach_since = -1.0
	c.arrows = Rules.MAX_ARROWS # son carquois ne se vide pas
	if not loaded:
		c.aim_error = Archery.miss(c, _rng)
	if ready:
		intent.aim = Archery.aim(c, foe)
	elif loaded:
		intent.aim = Vector3.DOWN # un mur ou un passant : il retient son trait
	intent.lower = c.draw >= 0.0 and not ready
	if c.draw >= 0.0:
		intent.attack = ready and c.draw < float(c.stats.archery.draw)
	else:
		intent.attack = ready and _sim.time - c.in_reach_since >= float(c.stats.grace)
	intent.move_dir = Vector3(dir.x, 0.0, dir.y)
	return true
