extends RefCounted
## La quête du Dragon de brume pour un bot : lire la stèle, frapper les statues, gravir la
## corniche d'une colonne à l'autre entre deux rafales (world/dragon_wind.gd), briser l'œuf, puis
## redescendre. La grille des chemins ne connaît pas la corniche :
## le bot la suit point par point (world/dragon_plan.gd). Le combat lui-même est celui de
## bot_brain.gd. N'écrit que fighter.intent.
##
## Interface : setup, descend, go, steer, friend, hunting.

const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const DragonWind := preload("res://src/world/dragon_wind.gd")
const Layouts := preload("res://src/world/dragon_layouts.gd")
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
const COVER := 1.2           ## m derrière un rocher (de son bord le plus loin : rock_reach, dragon_plan.gd)
const ROCK_GAP := 0.8        ## m entre un rocher et lui quand il en fait le tour
const ROCK_SLACK := 0.2      ## m de moins : son trajet passe assez loin, il file droit
const ROCK_TURN := 0.6       ## radians gagnés à chaque pas autour du rocher
const ROCK_BACK := 1.3       ## radians de part et d'autre du bord où un rocher fermé (rock_closed) ne cache personne
const ARMOR := 1
const PATIENCE := 200.0      ## s pour arriver au bout, avant de renoncer
const MARGIN := 60.0         ## la brume doit laisser la placette d'au moins autant
## --- Gestes ---
const READ_SECONDS := 4.0    ## le temps de comprendre la stèle
const READ_FROM := 6.0       ## m de son milieu : elle est large, la grille s'arrête avant
const STRIKE_GAP := 1.8      ## distance au bord d'une statue ou de l'œuf
const STRIKE_EVERY := 1.6    ## s entre deux coups sur la pierre
const LOOK := 9.0            ## m visés en avant sur la corniche
const HOP := 32.0            ## m : pas plus de deux colonnes d'un coup
const CARE := 0.35           ## s gardées avant que la rafale y soit
const DETOUR := 1.5          ## m de plus : contourner la colonne qu'on quitte
const BREATH := 12.0         ## sous ce souffle, il compte à la marche
const ELBOW := 0.7           ## m entre lui et une colonne qu'il longe
const SPREAD := 0.8          ## m entre deux bots derrière la même
const ARRIVED := 0.5         ## m : plus près, il attend sur place
const CREST := 1.0           ## m du haut de la pente : là seulement, il entre sur le plateau
const LOOT_SECONDS := 25.0   ## au sommet, après la chute du dragon
const FOOT_STAND := 4.0      ## au pied du sentier : on le prend ou on le quitte là

enum Step {NONE, READ, ECHOES, CLIMB, NEST, DOWN}

var step := Step.NONE
var _bound := INF            ## l'abri vers lequel il est parti (m du plateau) ; INF : il attend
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
	var site: Dictionary = sim.data.dragon
	for k: int in site.rocks.size():
		var spot := cover(site, k, beast)
		if open_at(site, k, spot) and pos.distance_squared_to(spot) < pos.distance_squared_to(best):
			best = spot
	if best == Vector2.INF:
		return false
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
		if pos.distance_to(stele) > READ_FROM:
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
	brain.quest_direct(around(sim.data.dragon, _flat(brain.f.pos), target))


static func around(site: Dictionary, pos: Vector2, target: Vector2) -> Vector2:
	for k: int in site.rocks.size():
		var rock: Vector2 = site.rocks[k]
		var clear: float = float(site.rock_reach[k]) + ROCK_GAP
		if Geometry2D.get_closest_point_to_segment(rock, pos, target).distance_to(rock) >= clear - ROCK_SLACK:
			continue
		var from := (pos - rock).angle()
		var turn := angle_difference(from, (target - rock).angle())
		if site.rock_closed[k]: # entre lui et le bord, on ne passe pas : l'autre côté, même plus long
			var back := angle_difference(from, (rock - (site.pos as Vector2)).angle())
			if back * turn > 0.0 and absf(back) < absf(turn):
				turn -= signf(turn) * TAU
		var step := minf(absf(turn), ROCK_TURN)
		# Vers ce point-là, on tourne à « clear » du rocher : plus près, chaque pas y ramenait.
		return rock + Vector2.from_angle(from + signf(turn) * step) * (clear / cos(step))
	return target


## Peut-on se tenir là, contre ce rocher ? Pas entre lui et la pierre du bord qui le touche presque.
static func open_at(site: Dictionary, k: int, spot: Vector2) -> bool:
	var rock: Vector2 = site.rocks[k]
	return not site.rock_closed[k] or absf((rock - (site.pos as Vector2)).angle_to(spot - rock)) > ROCK_BACK


## Où se cacher d'une bête derrière ce rocher du sommet.
static func cover(site: Dictionary, k: int, beast: Vector2) -> Vector2:
	var rock: Vector2 = site.rocks[k]
	return rock + beast.direction_to(rock) * (float(site.rock_reach[k]) + COVER)


## Loin : par un chemin court, sinon par le champ partagé.
func _walk(brain: RefCounted, nav: NavGrid, pos: Vector2, target: Vector2) -> void:
	if brain.walk_to(nav, pos, target, true):
		brain.mode = brain.Mode.QUEST
	else:
		brain.walk_field(target, true)
		brain.mode = brain.Mode.QUEST


## À chaque tic : la corniche et son vent, les coups sur la pierre.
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
	var target: Vector2
	var arrived := false
	if DragonPlan.on_plateau(site, f.pos):
		if _ledge < 0:
			return
		# Gagner l'arrivée du sentier par le milieu du plateau.
		target = DragonPlan.point(site, 1.0, 0.0)
		if pos.distance_to(target) < 4.0:
			target = DragonPlan.point(site, LOOK, 0.0)
		target = around(site, pos, target) # sans buter sur un rocher du sommet
	else:
		var where := DragonPlan.locate(site, pos)
		if where.x < 0.0:
			where = Vector2(site.foot, 0.0)
		var goal := _climb(site, f, where, sim.time) if _ledge < 0 else Vector2(where.x + LOOK, 0.0)
		if goal.x <= 0.0:
			# Couper vers le milieu plus tôt buterait sur la falaise qui borde la pente.
			target = DragonPlan.point(site, 0.0, -2.0) if where.x > CREST else site.pos
		else:
			arrived = where.distance_to(goal) <= ARRIVED # du but : le pas de côté d'une colonne est parfois plus court
			var next := round_columns(where, goal)
			target = DragonPlan.point(site, minf(next.x, float(site.foot) + FOOT_STAND), next.y)
	f.intent.crouch = false
	f.intent.run = not arrived
	var to := pos.direction_to(target) if f.intent.run else Vector2.ZERO
	f.intent.move_dir = Vector3(to.x, 0.0, to.y)
	if f.intent.run:
		f.intent.aim = f.intent.move_dir


## En montée : jusqu'où aller maintenant, (s, across). De colonne en colonne : il ne quitte son abri que s'il
## peut atteindre le prochain, ou celui d'après, avant que la rafale y souffle. Pris dehors, il gagne le plus
## proche, même plus bas.
func _climb(site: Dictionary, f: Fighter, where: Vector2, time: float) -> Vector2:
	var wind := DragonWind.WIND
	if where.x <= float(wind.from):
		return Vector2(where.x - LOOK, 0.0)
	var aside := (f.id % 3 - 1) * SPREAD # à plusieurs derrière la même colonne
	# Elle retombe d'abord plus haut : tant qu'elle souffle ici, il ne lâche pas sa colonne.
	var held := DragonWind.sheltered(where) and DragonWind.wait(site, where.x, time) <= 0.0
	var best := Vector2.INF
	var near := Vector2(float(wind.to) + 1.5, where.y) # au pied, hors du vent
	for k in range(Layouts.COLUMNS.size() - 1, -2, -1):
		# Après la dernière colonne, le bord du plateau.
		var there := DragonWind.shelter(k) + Vector2(0.0, aside) if k >= 0 else Vector2(float(wind.from) - 2.0, 0.0)
		var far := where.distance_to(there)
		if far < where.distance_to(near):
			near = there
		# Une fois parti, il y va tant qu'il peut y arriver : hésiter en chemin le laisserait sur place.
		var needs := _seconds(f, far) if there.x == _bound else _seconds(f, far + DETOUR) + CARE
		# Au bord du plateau, elle n'emporte plus : c'est juste avant qu'il faut passer à temps.
		var until := DragonWind.wait(site, maxf(there.x, float(wind.from) + float(wind.soft)), time)
		if not held and there.x < where.x - 1.0 and there.x > where.x - HOP and until > needs:
			best = there
	_bound = best.x
	return best if best != Vector2.INF else near


## Le temps (s) de faire ce chemin (m) : à la course tant qu'il a du souffle, puis à la marche.
static func _seconds(f: Fighter, far: float) -> float:
	var running := 0.0 if f.winded else minf(far / Rules.RUN_SPEED, maxf(f.stamina - BREATH, 0.0) / Rules.RUN_DRAIN)
	return running + (far - running * Rules.RUN_SPEED) / Rules.walk_speed(f.boots)


## Le prochain pas vers « goal » le long du sentier, en passant à côté des colonnes. Tout en (s, across).
static func round_columns(where: Vector2, goal: Vector2) -> Vector2:
	var way := signf(goal.x - where.x)
	var clear := Layouts.COLUMN.x * 0.5 + ELBOW
	for column: Array in Layouts.COLUMNS:
		var ahead: float = (float(column[0]) - where.x) * way
		if way == 0.0 or ahead < -Layouts.COLUMN.z or ahead > minf(absf(goal.x - where.x), LOOK):
			continue
		var middle: float = column[1]
		var crossing := lerpf(where.y, goal.y, clampf(ahead / absf(goal.x - where.x), 0.0, 1.0))
		if absf(crossing - middle) >= clear and absf(where.y - middle) >= clear:
			continue
		var edge := middle - signf(middle) * (clear + 0.2) # du côté du milieu du sentier
		# Contre elle, d'abord de côté ; plus loin, en biais.
		var room := ahead > Layouts.COLUMN.z * 0.5 + ELBOW + absf(edge - where.y)
		return Vector2(where.x + way * (ahead if room else 0.0), edge) if absf(where.y - edge) > 0.4 \
				else Vector2(where.x + way * LOOK * 0.5, edge)
	return goal if absf(goal.x - where.x) <= LOOK else where + (goal - where) * (LOOK / absf(goal.x - where.x))


## Compagnon d'expédition : on ne s'en prend pas à lui là-haut tant qu'il n'a pas frappé.
func friend(f: Fighter, other: Fighter) -> bool:
	return step != Step.NONE and _party.has(other.id) and f.last_hurt_by != other.id


func _leave(f: Fighter) -> void:
	step = Step.NONE
	_ledge = 0
	_attack = false
	_aim = Vector3.ZERO
	_party.erase(f.id)
