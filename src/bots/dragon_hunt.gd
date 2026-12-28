extends RefCounted
## La quête du Dragon de brume pour un bot : lire la stèle, frapper les statues, gravir la
## corniche, briser l'œuf, puis redescendre. La grille des chemins ne connaît pas la corniche :
## le bot la suit point par point (world/dragon_plan.gd). Le combat lui-même est celui de
## bot_brain.gd. N'écrit que fighter.intent.
##
## Interface : setup, descend, go, steer, friend, hunting.

const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const DragonQuest := preload("res://src/game/dragon_quest.gd")
const Catalog := preload("res://src/world/dragon_catalog.gd")

# --- Qui y va ---
const MATCH_CHANCE := 0.7    ## part des parties où des bots tentent la quête
const BOT_CHANCE := 0.9      ## chance, pour un bot en état et assez près, d'en être
const SKILL := 0.4           ## habileté des bots qui osent
const PARTY := 3             ## au plus
const START := 75.0          ## s : avant, la montagne reste aux joueurs
const MIN_ALIVE := 9
const REACH := 450.0         ## m de la placette
const HP := 70.0             ## pour partir ; sous LEAVE_HP sans bandage, on renonce
const LEAVE_HP := 35.0
const HEAL_UNDER := 55.0       ## blessé sous cela, avec un soin : derrière un rocher
const COVER := 2.6           ## m derrière le rocher
const ROCK_GAP := 2.1        ## un trajet qui passe plus près d'un rocher le contourne
const ROCK_TURN := 0.9       ## radians gagnés à chaque pas autour du rocher
const ARMOR := 1
const PATIENCE := 200.0      ## s pour arriver au bout, avant de renoncer
const MARGIN := 60.0         ## la brume doit laisser la placette d'au moins autant
## --- Gestes ---
const READ_SECONDS := 4.0    ## le temps de comprendre la stèle
const STRIKE_GAP := 1.8      ## distance au bord d'une statue ou de l'œuf
const STRIKE_EVERY := 1.6    ## s entre deux coups sur la pierre
const LOOK := 9.0            ## m visés en avant sur la corniche
const LANE := 3.5            ## écart au milieu pour contourner une petite plaque
const LOOT_SECONDS := 25.0   ## au sommet, après la chute du dragon
const FOOT_STAND := 4.0      ## au pied du sentier : on le prend ou on le quitte là

enum Step {NONE, READ, ECHOES, CLIMB, NEST, DOWN}

var step := Step.NONE
var _party := {}             ## id -> true, commun à tous les bots de la partie
var _asked := false          ## le tirage de ce bot est fait
var _since := 0.0
var _read_from := -1.0
var _strike_at := 0.0
var _fell := -1.0
var _aim := Vector3.ZERO
var _attack := false
var _ledge := 0              ## sens sur la corniche : -1 monte, 1 descend, 0 hors d'elle
var _rng := RandomNumberGenerator.new()


func setup(sim: MatchSim, f: Fighter, party: Dictionary) -> void:
	_party = party
	_rng.seed = hash([sim.rng.seed, f.id, "dragon"])


static func _flat(p: Vector3) -> Vector2:
	return Vector2(p.x, p.z)


static func _attempted(sim: MatchSim) -> bool:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([sim.rng.seed, "quest"])
	return rng.randf() < MATCH_CHANCE


## Sur la corniche ou au sommet sans plus rien à y faire : redescendre, avant tout le reste
## (la grille des chemins ne mène nulle part de là-haut). Vrai si le bot s'en occupe.
func descend(sim: MatchSim, brain: RefCounted) -> bool:
	_attack = false
	_ledge = 0
	var quest: DragonQuest = sim.dragon
	if not quest.active:
		return false
	var f: Fighter = brain.f
	if not DragonPlan.beyond_gate(sim.data.dragon, f.pos):
		if step == Step.DOWN:
			_leave(f)
		return false
	var on_top := DragonPlan.on_plateau(sim.data.dragon, f.pos)
	if step in [Step.CLIMB, Step.NEST] and not _done(sim, f):
		return on_top and _shelter(sim, brain)
	# Trop mal en point, il décroche même en plein combat.
	if brain.in_combat() and on_top and f.hp >= LEAVE_HP:
		return false
	step = Step.DOWN
	_ledge = 1
	brain.quest_walk()
	return true


## Blessé face au dragon, avec de quoi se soigner : derrière un rocher, hors de son souffle.
func _shelter(sim: MatchSim, brain: RefCounted) -> bool:
	var f: Fighter = brain.f
	var quest: DragonQuest = sim.dragon
	if quest.state != DragonQuest.AWAKE or (f.heal_left <= 0.0
			and (f.hp >= HEAL_UNDER or Rules.bag_count(f.supplies) == 0)):
		return false
	var pos := _flat(f.pos)
	var beast := _flat(quest.beast.pos)
	var best := Vector2.INF
	for rock: Vector2 in sim.data.dragon.rocks:
		var spot := rock + beast.direction_to(rock) * COVER
		if pos.distance_squared_to(spot) < pos.distance_squared_to(best):
			best = spot
	if pos.distance_to(best) > 1.5 and f.heal_left <= 0.0:
		_cross(sim, brain, best)
	else:
		brain.quest_halt()
		f.intent.heal = true
	return true


## Est-ce le dragon de sa propre expédition ? Il ne le fuit pas comme un autre mini-boss.
func hunting(other: Fighter) -> bool:
	return step in [Step.CLIMB, Step.NEST] and other.kind in Catalog.KINDS


## Fin de l'expédition là-haut : butin pris, ou trop mal en point.
func _done(sim: MatchSim, f: Fighter) -> bool:
	if sim.dragon.state == DragonQuest.DONE:
		if _fell < 0.0:
			_fell = sim.time
		return sim.time - _fell > LOOT_SECONDS
	if f.hp < LEAVE_HP and Rules.bag_count(f.supplies) == 0:
		return true
	return (sim.dragon.state != DragonQuest.AWAKE and sim.time - _since > PATIENCE)


## Quand rien ne presse. Faux : ce bot n'a rien à y faire.
func go(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2, safe: float) -> bool:
	var quest: DragonQuest = sim.dragon
	if not quest.active:
		return false
	var f: Fighter = brain.f
	var site: Dictionary = sim.data.dragon
	var court: Vector2 = site.court
	if step == Step.NONE:
		return _join(sim, brain, nav, pos, court, safe)
	var up: bool = DragonPlan.beyond_gate(site, f.pos)
	if not up and (court.length() > safe or quest.state == DragonQuest.DONE or _done(sim, f)
			or sim.time - _since > PATIENCE):
		_leave(f)
		return false
	if quest.state == DragonQuest.SEALED:
		_riddle(sim, brain, nav, pos, site)
	elif not up:
		var foot := DragonPlan.point(site, float(site.foot) - 1.0, 0.0)
		if pos.distance_to(DragonPlan.point(site, float(site.foot) + FOOT_STAND, 0.0)) < FOOT_STAND \
				or (pos.distance_to(court) < DragonPlan.COURT and nav.straight_clear(pos, foot)):
			step = Step.CLIMB
			_ledge = -1
			brain.quest_walk()
		else:
			_walk(brain, nav, pos, DragonPlan.point(site, float(site.foot) + FOOT_STAND, 0.0))
	elif not DragonPlan.on_plateau(site, f.pos):
		step = Step.CLIMB
		_ledge = -1
		brain.quest_walk()
	else:
		step = Step.NEST
		_nest(sim, brain, pos, site)
	return true


func _join(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2, court: Vector2,
		safe: float) -> bool:
	var f: Fighter = brain.f
	if _asked or sim.dragon.state == DragonQuest.DONE or sim.time < START \
			or sim.alive_count < MIN_ALIVE or brain.team.leader != null or f.mount != null \
			or brain._skill < SKILL or f.hp < HP or f.armor < ARMOR or not brain._armed() \
			or pos.distance_to(court) > REACH or court.length() + MARGIN > safe:
		return false
	_asked = true
	var standing := 0
	for id: int in _party:
		standing += int(sim.being(id).alive)
	if standing >= PARTY or not _attempted(sim) or _rng.randf() >= BOT_CHANCE:
		return false
	_party[f.id] = true
	step = Step.READ
	_since = sim.time
	return false # il part à la réflexion suivante


func _riddle(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2, site: Dictionary) -> void:
	var f: Fighter = brain.f
	if step != Step.ECHOES:
		step = Step.READ
		var stele: Vector2 = site.stele
		if pos.distance_to(stele) > 4.0:
			_walk(brain, nav, pos, stele)
			return
		if _read_from < 0.0:
			_read_from = sim.time
		brain.quest_halt()
		if sim.time - _read_from >= READ_SECONDS:
			step = Step.ECHOES
		return
	var quest: DragonQuest = sim.dragon
	var statue: Vector2 = site.statues[quest.order[quest.lit]]
	var stand: Vector2 = statue + statue.direction_to(site.court) * (Catalog.STATUE_RADIUS + STRIKE_GAP)
	# Un seul frappe : les autres attendent, pour ne pas brouiller l'ordre.
	for id: int in _party:
		if id < f.id and sim.being(id).alive and _flat(sim.being(id).pos).distance_to(site.court) < DragonPlan.COURT:
			brain.quest_halt()
			return
	if pos.distance_to(stand) > 0.7:
		_walk(brain, nav, pos, stand)
		return
	_strike(sim, brain, pos, statue)


func _strike(sim: MatchSim, brain: RefCounted, pos: Vector2, target: Vector2) -> void:
	var f: Fighter = brain.f
	brain.quest_halt()
	var melee: int = brain._melee_slot()
	if melee >= 0 and f.active_slot != melee:
		f.intent.slot = melee
		return
	var to := pos.direction_to(target)
	_aim = Vector3(to.x, 0.0, to.y)
	if sim.time >= _strike_at and f.cooldown <= 0.0:
		_attack = true
		_strike_at = sim.time + STRIKE_EVERY


func _nest(sim: MatchSim, brain: RefCounted, pos: Vector2, site: Dictionary) -> void:
	var egg := _flat(site.egg)
	if sim.dragon.state == DragonQuest.OPEN:
		var stand := egg + egg.direction_to(pos) * (Catalog.EGG_RADIUS + STRIKE_GAP)
		if pos.distance_to(egg) > Catalog.EGG_RADIUS + STRIKE_GAP + 0.5:
			_cross(sim, brain, stand)
		else:
			_strike(sim, brain, pos, egg)
		return
	# Il est en l'air ou hors de vue : on attend près d'un rocher.
	var rocks: Array = site.rocks
	var rock: Vector2 = rocks[brain.f.id % rocks.size()]
	var spot := rock.lerp(egg, 0.3)
	if pos.distance_to(spot) > 1.5:
		_cross(sim, brain, spot)
	else:
		brain.quest_halt()


## Sur le plateau, hors de la grille des chemins : tout droit, en contournant le rocher qui
## barre la route. Sans cela, il poussait contre lui en voulant passer derrière.
func _cross(sim: MatchSim, brain: RefCounted, target: Vector2) -> void:
	brain.quest_direct(around(sim.data.dragon.rocks, _flat(brain.f.pos), target))


static func around(rocks: Array, pos: Vector2, target: Vector2) -> Vector2:
	for rock: Vector2 in rocks:
		if Geometry2D.get_closest_point_to_segment(rock, pos, target).distance_to(rock) >= ROCK_GAP:
			continue
		var from := (pos - rock).angle()
		var turn := angle_difference(from, (target - rock).angle())
		if absf(turn) > ROCK_TURN:
			return rock + Vector2.from_angle(from + signf(turn) * ROCK_TURN) * (COVER + 0.4)
	return target


## Loin : par un chemin court, sinon par le champ partagé.
func _walk(brain: RefCounted, nav: NavGrid, pos: Vector2, target: Vector2) -> void:
	if brain.walk_to(nav, pos, target, true):
		brain.mode = brain.Mode.QUEST
	else:
		brain.walk_field(target, true)
		brain.mode = brain.Mode.QUEST


## À chaque tic : la corniche, l'accroupissement sur le verglas, les coups sur la pierre.
func steer(sim: MatchSim, f: Fighter) -> void:
	if _attack:
		_attack = false
		f.intent.attack = true
		f.intent.aim = _aim
	elif _aim != Vector3.ZERO and step in [Step.ECHOES, Step.NEST]:
		f.intent.aim = _aim
	if _ledge == 0:
		return
	var site: Dictionary = sim.data.dragon
	var pos := _flat(f.pos)
	var foot: float = site.foot
	var where := DragonPlan.locate(site, pos)
	var target: Vector2
	if DragonPlan.on_plateau(site, f.pos):
		if _ledge < 0:
			return
		# Gagner l'arrivée du sentier par le milieu du plateau.
		target = DragonPlan.point(site, 1.0, 0.0)
		if pos.distance_to(target) < 4.0:
			target = DragonPlan.point(site, LOOK, 0.0)
	else:
		var s := where.x if where.x >= 0.0 else foot
		var aim_s := s + _ledge * LOOK
		if _ledge < 0 and aim_s <= 0.0:
			target = site.pos
		else:
			aim_s = clampf(aim_s, 0.0, foot + FOOT_STAND)
			target = DragonPlan.point(site, aim_s, _lane(site, s, aim_s))
	var to := pos.direction_to(target)
	f.intent.move_dir = Vector3(to.x, 0.0, to.y)
	f.intent.run = true
	f.intent.crouch = false
	for patch: Dictionary in site.ice:
		if patch.radius >= Catalog.RAMP_HALF and pos.distance_to(patch.pos) < float(patch.radius) + 2.0:
			f.intent.crouch = true
			f.intent.run = false
	f.intent.aim = f.intent.move_dir


## De quel côté passer entre « s » et « aim_s » : à l'opposé de la plus proche des petites
## plaques (une plus lointaine ne doit pas ramener le bot sur celle qu'il longe).
static func _lane(site: Dictionary, s: float, aim_s: float) -> float:
	var lane := 0.0
	var nearest := INF
	for patch: Dictionary in site.ice:
		if patch.radius >= Catalog.RAMP_HALF:
			continue
		var at := DragonPlan.locate(site, patch.pos)
		if absf(at.x - s) < nearest \
				and at.x >= minf(s, aim_s) - patch.radius - 2.0 and at.x <= maxf(s, aim_s) + patch.radius + 2.0:
			nearest = absf(at.x - s)
			lane = -signf(at.y) * LANE
	return lane


## Compagnon d'expédition : on ne s'en prend pas à lui là-haut tant qu'il n'a pas frappé.
func friend(f: Fighter, other: Fighter) -> bool:
	return step != Step.NONE and _party.has(other.id) and f.last_hurt_by != other.id


func _leave(f: Fighter) -> void:
	step = Step.NONE
	_ledge = 0
	_attack = false
	_aim = Vector3.ZERO
	_party.erase(f.id)
