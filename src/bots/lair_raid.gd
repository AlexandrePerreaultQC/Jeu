extends RefCounted
## Expéditions des bots contre les mini-boss : qui part, se regrouper, attaquer, renoncer,
## ramasser, et qui vient au fracas. Une instance par bot ; « parties » est partagé par
## tous les bots d'une partie (bot_director.gd).
##
## Interface, appelée par bot_brain.gd : update, quarry, friend, masks, go, heeds.
## Aux abords du repaire, pendant la chasse, les membres d'une même troupe ne se cherchent
## pas querelle ; plus loin, ou le boss tombé, chacun pour soi.

const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const BossStrength := preload("res://src/creatures/boss_strength.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")

# --- Réglages (vie, mètres et secondes) ---
const HP := 60.0              ## sous cette vie, on fuit un mini-boss
const RETREAT_HP := 45.0      ## le chasseur venu pour lui tient jusque-là
const ARMOR := 1              ## cuirasse qu'il faut pour s'y frotter
## Partir en expédition.
const START := 45.0           ## pas avant, le temps de s'équiper
const MIN_ALIVE := 14         ## on ne part plus si peu de vivants
const STAY_ALIVE := 12        ## et l'on abandonne : on se garde pour la finale
const SKILL := 0.15           ## niveau : les plus prudents n'y vont pas
const LEAVE_HP := 75.0        ## vie au départ, ou HP avec de quoi se soigner en route
const LEAVE_ARMOR := 1
const REACH := 320.0          ## repaire aussi loin au plus
const PARTY := 4              ## membres d'une troupe, au plus
const PATIENCE := 160.0       ## trajet et combat ; ensuite on renonce
## Se regrouper avant d'attaquer.
const RALLY_DIST := 29.0      ## attente à cette distance du milieu du repaire
const RALLY_NEAR := 40.0      ## compté présent à cette distance
const RALLY_SIZE := 2         ## assez pour attaquer
## En équipe le boss est bien plus fort (boss_strength.gd) : on y va plus nombreux et plus
## longtemps.
const PATIENCE_PER := 0.4     ## par place d'équipe en plus
const RALLY_SECONDS := 25.0   ## seul depuis si longtemps : on y va quand même
const TRUCE_NEAR := 100.0       ## la trêve entre compagnons vaut jusqu'à cette distance
const HEAL_UNDER := 75.0      ## entre deux assauts, on se soigne sous cette vie
const LOOT_SECONDS := 35.0    ## après la chute et le combat qui suit, pour revenir au butin (on se poursuit loin)
const LOOT_STAND := 4.0
## Venir au fracas d'un combat (participer ou contester).
const DIN_REACH := 350.0       ## aussi loin que les joueurs entendent le fracas
const DIN_HP := 60.0
const DIN_SKILL := 0.3
## Marge autour de l'arc d'un coup, pour ne pas toucher un compagnon qui bouge.
const MASK_ANGLE := 20.0      ## degrés
const MASK_REACH := 0.6
const SPACE := 2.6              ## écart voulu entre compagnons autour du boss
const SPACE_PULL := 2.0         ## force avec laquelle on s'écarte
const SAME_LAIR := 30.0        ## un fracas aussi près de son repaire est celui de sa chasse

var parties := {}             ## numéro du boss -> {id d'un membre: true}

var _boss: Fighter = null
var _since := 0.0
var _arrived := -1.0
var _fell := -1.0             ## instant où le boss est tombé
var _given_up := {}           ## numéro du boss -> true : on n'y retourne pas


## Entre dans une troupe, ou la quitte. « fit » : ce bot est armé et libre de ses pas ;
## qui ne l'est plus renonce tant que le boss est debout.
## « busy » : il se bat ou fuit.
func update(sim: MatchSim, f: Fighter, skill: float, fit: bool, safe: float, busy := false) -> void:
	if _boss != null:
		if not fit and _boss.alive:
			_leave(f)
		else:
			_check(sim, f, safe, busy)
		return
	if not fit or skill < SKILL or sim.time < START or sim.gate_time >= 0.0 \
			or sim.alive_count < MIN_ALIVE or f.armor < LEAVE_ARMOR \
			or (f.hp < LEAVE_HP and (f.hp < HP or Rules.bag_count(f.supplies) == 0)):
		return
	var best := REACH
	var found: Fighter = null
	for boss: Fighter in sim.population.bosses:
		var home: Vector2 = boss.home
		var gap := Vector2(f.pos.x, f.pos.z).distance_to(home)
		if not boss.alive or _given_up.has(boss.id) or home.length() > safe or gap >= REACH:
			continue
		var size := _size(sim, boss.id)
		if size >= PARTY + _extra(sim):
			continue
		# Une troupe déjà formée attire davantage.
		var score := gap / (1.0 + size)
		if found == null or score < best:
			best = score
			found = boss
	if found == null:
		return
	_boss = found
	_since = sim.time
	_arrived = -1.0
	_fell = -1.0
	if not parties.has(found.id):
		parties[found.id] = {}
	parties[found.id][f.id] = true


func _check(sim: MatchSim, f: Fighter, safe: float, busy: bool) -> void:
	var home: Vector2 = _boss.get("home")
	if not _boss.alive:
		# Le compte ne court pas pendant qu'on se dispute le butin.
		if _fell < 0.0 or busy:
			_fell = sim.time
		if sim.time - _fell > LOOT_SECONDS or sim.gate_time >= 0.0:
			_leave(f)
	elif (sim.team_size > 1 and _arrived >= 0.0 and sim.time - _arrived > RALLY_SECONDS
			and int(_boss.get("foe")) == 0 and _gathered(sim) < _needed(sim)):
		_leave(f) # trop peu pour un boss taillé pour une équipe
	elif sim.gate_time >= 0.0 or sim.alive_count < STAY_ALIVE or home.length() > safe \
			or sim.time - _since > PATIENCE * (1.0 + PATIENCE_PER * _extra(sim)) or f.armor < ARMOR \
			or (f.hp < RETREAT_HP and Rules.bag_count(f.supplies) == 0):
		_leave(f)


func _leave(f: Fighter) -> void:
	_given_up[_boss.id] = true
	parties[_boss.id].erase(f.id)
	_boss = null


## Places d'équipe en plus de la première, à concurrence de ce qui renforce le boss.
func _extra(sim: MatchSim) -> int:
	return clampi(sim.team_size, 1, BossStrength.CREW_MAX) - 1


## Debout dans cette troupe, coéquipiers des membres compris ; à moins de « near » de « at ».
func _size(sim: MatchSim, boss: int, at := Vector2.ZERO, near := INF) -> int:
	var found := {}
	for id: int in parties.get(boss, {}):
		for mate: int in sim.team_ids(sim.being(id)):
			var f := sim.being(mate)
			if f.alive and Vector2(f.pos.x, f.pos.z).distance_to(at) <= near:
				found[mate] = true
	return found.size()


## Le boss à attaquer maintenant : la troupe est là, ou il se bat déjà.
func quarry(sim: MatchSim, f: Fighter) -> Fighter:
	# Un boss absent ne se vise pas : on marche d'abord sur son repaire (voir « go »).
	return null if _boss != null and _unseen() else _ready_for(sim, f)


func _unseen() -> bool:
	return _boss.get("unseen") == true


## Le boss dès que la troupe est prête à s'y frotter, même s'il n'a pas encore paru.
func _ready_for(sim: MatchSim, f: Fighter) -> Fighter:
	if _boss == null or not _boss.alive or f.hp < RETREAT_HP:
		return null
	var home: Vector2 = _boss.get("home")
	if Vector2(f.pos.x, f.pos.z).distance_to(home) > RALLY_NEAR:
		return null
	if _arrived < 0.0:
		_arrived = sim.time
	# En équipe on n'y va jamais trop peu (voir « _check ») : le boss est taillé pour une équipe.
	if int(_boss.get("foe")) != 0 or (sim.team_size == 1 and sim.time - _arrived > RALLY_SECONDS):
		return _boss
	return _boss if _gathered(sim) >= _needed(sim) else null


## Présents devant le repaire : les membres de la troupe et leurs coéquipiers.
func _gathered(sim: MatchSim) -> int:
	return _size(sim, _boss.id, _boss.get("home"), RALLY_NEAR)


## Présents qu'il faut pour attaquer.
func _needed(sim: MatchSim) -> int:
	return maxi(RALLY_SIZE, _extra(sim) + 1)


## Sous cette vie, on fuit ce mini-boss.
func floor_hp(boss: Fighter) -> float:
	return RETREAT_HP if boss == _boss else HP


## Compagnon de chasse : on ne s'en prend pas à lui tant qu'il n'a pas frappé.
func friend(f: Fighter, other: Fighter) -> bool:
	return _boss != null and _boss.alive and parties[_boss.id].has(other.id) \
			and _near_lair(f) and _near_lair(other) and f.last_hurt_by != other.id


func _near_lair(f: Fighter) -> bool:
	return Vector2(f.pos.x, f.pos.z).distance_to(_boss.get("home")) <= TRUCE_NEAR


## Autour d'un gros boss, les compagnons gardent leurs distances : de quoi s'écarter de
## ceux qui sont trop près, nul si la place est libre.
func spacing(sim: MatchSim, f: Fighter) -> Vector3:
	var push := Vector3.ZERO
	if _boss == null or not _boss.alive or not _near_lair(f):
		return push
	for id: int in parties[_boss.id]:
		var mate := sim.being(id)
		if mate == null or mate == f or not mate.alive:
			continue
		var away := Vector3(f.pos.x - mate.pos.x, 0.0, f.pos.z - mate.pos.z)
		if away.length() > 0.01 and away.length() < SPACE:
			push += away.normalized() * (1.0 - away.length() / SPACE)
	return push * SPACE_PULL


## Un compagnon prendrait-il le coup destiné à « target » ? Le coup touche le plus proche
## dans son arc.
func masks(sim: MatchSim, f: Fighter, target: Fighter) -> bool:
	if _boss == null or not _boss.alive or not _near_lair(f):
		return false
	var stats: Dictionary = Rules.WEAPONS[f.weapon()]
	var ahead := Vector2(target.pos.x - f.pos.x, target.pos.z - f.pos.z)
	var reach := minf(float(stats.range) + MASK_REACH, ahead.length() - target.girth + MASK_REACH)
	for id: int in parties[_boss.id]:
		var mate := sim.being(id)
		if mate == f or mate == target or not mate.alive:
			continue
		# Là où il est, et là où son pas ou sa roulade le mènent quand le coup tombera.
		var drift := mate.roll_dir * Rules.ROLL_SPEED if mate.roll_left > 0.0 \
				else mate.intent.move_dir.limit_length() * mate.speed
		var lead := float(f.tempo.get("windup", stats.windup))
		for spot: Vector3 in [mate.pos, mate.pos + drift * lead]:
			var to := Vector2(spot.x - f.pos.x, spot.z - f.pos.z)
			if to.length() - mate.girth <= reach \
					and absf(ahead.angle_to(to)) <= deg_to_rad(float(stats.angle) + MASK_ANGLE):
				return true
	return false


## Marche de l'expédition, quand rien ne presse. Faux : ce bot n'a rien à y faire.
func go(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2) -> bool:
	if _boss == null:
		return false
	var f: Fighter = brain.f
	var home: Vector2 = _boss.get("home")
	if not _boss.alive:
		var spot := Vector2(_boss.pos.x, _boss.pos.z)
		if pos.distance_to(spot) < LOOT_STAND:
			_leave(f)
			return false
		_walk(brain, nav, pos, spot, home)
		return true
	if f.hp < HEAL_UNDER and Rules.bag_count(f.supplies) > 0:
		brain.halt()
		brain.mode = brain.Mode.HEAL
		f.intent.heal = true
		return true
	if pos.distance_to(home) > RALLY_NEAR:
		# Un même champ pour toute la troupe : il n'est calculé qu'une fois.
		brain.walk_field(home, true)
	elif _ready_for(sim, f) != null:
		_walk(brain, nav, pos, Vector2(_boss.pos.x, _boss.pos.z), home)
	elif pos.distance_to(home) < RALLY_DIST - 2.0:
		_walk(brain, nav, pos, home + home.direction_to(pos) * RALLY_DIST, home)
	else:
		brain.halt() # on attend la troupe
	brain.mode = brain.Mode.HUNT
	return true


func _walk(brain: RefCounted, nav: NavGrid, pos: Vector2, target: Vector2, home: Vector2) -> void:
	if not brain.walk_to(nav, pos, target, true):
		brain.walk_field(home, true)


## Ce bot vient-il au fracas entendu à « spot » ? Pas pendant la finale.
func heeds(sim: MatchSim, f: Fighter, skill: float, spot: Vector2) -> bool:
	if _boss != null and spot.distance_to(_boss.get("home")) > SAME_LAIR:
		return false # parti ailleurs
	return sim.gate_time < 0.0 and skill >= DIN_SKILL and f.hp >= DIN_HP \
			and f.armor >= ARMOR and Vector2(f.pos.x, f.pos.z).distance_to(spot) <= DIN_REACH
