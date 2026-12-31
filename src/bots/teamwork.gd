extends RefCounted
## Jeu d'équipe d'un bot : suivre le meneur, l'aider, lui laisser le butin, lui donner
## un soin. Le meneur est l'humain de l'équipe, sinon le plus petit numéro encore vivant.
## En solo, ou quand le bot est lui-même le meneur, « leader » reste null et bot_brain.gd
## joue comme d'habitude (le meneur aide seulement qui se bat contre son équipe).
##
## Interface, appelée par bot_brain.gd et bot_director.gd : update, track, hear, assist,
## accepts, strayed, safe_radius, may_take, may_open, give, follow, blocks_shot,
## around, shelter, wait, may_ride, crouches.
## Rien ici ne tire au sort, et aucun chemin n'est cherché hors du budget des bots.

const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")
const Riding := preload("res://src/game/riding.gd")
const PingRules := preload("res://src/game/ping_rules.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")

# --- Réglages (mètres et secondes) ---
const FOLLOW_NEAR := 5.0      ## assez près du meneur : on s'arrête
const FOLLOW_INDOORS := 3.0   ## de même dans une maison
const FOLLOW_UP_NEAR := 3.0   ## de même sur un rempart, une tour ou à l'étage
const LEVEL_GAP := 1.2        ## écart de hauteur au-delà duquel on n'est pas au même niveau
const TOO_CLOSE := 2.0        ## plus près : on s'écarte
const FOLLOW_RUN := 8.0       ## plus loin : on court
const LEASH := 30.0           ## plus loin, on rejoint le meneur avant de se battre
const FLEE_LEASH := 25.0      ## blessé et plus loin, on fuit vers le meneur
const FLEE_THROUGH := -0.8    ## cosinus : sauf si la menace est juste entre les deux
const ENGAGE_REACH := 20.0    ## on ne s'en prend de soi-même qu'à qui est aussi près du meneur
const ASSIST_REACH := 25.0    ## on aide contre un ennemi aussi près du meneur, au plus
const ASSIST_SECONDS := 6.0   ## durée pendant laquelle un coup échangé désigne un ennemi
## Créatures contre lesquelles on aide : gardes et bêtes dangereuses (caractères).
const HELP_AGAINST := ["guard", "hunter", "defend"]
const LOOT_LEASH := 15.0      ## butin fouillé aussi loin d'un meneur bot, au plus
const LOOT_MOVING := 8.0      ## de même quand il marche
## Meneur humain : ses alliés vont plus loin chercher leur équipement.
const HUMAN_LOOT_STILL := 20.0 ## meneur à l'arrêt
const HUMAN_LOOT_WALK := 16.0  ## meneur au pas
const HUMAN_LOOT_RUN := 10.0   ## meneur qui court
const MATE_CLAIM := 1.5        ## un allié qui en a besoin et plus près d'autant le prend
const STEAL_SHARE := 0.35      ## part des couples allié-village où il ose voler
const HUMAN_CLAIM := 6.0      ## ce qui est utile au meneur humain et si près de lui est à lui
## Formation à plus de deux : la place de chaque suiveur, à droite (x) et derrière (y)
## le meneur, d'après son sens de marche. Une place de plus est une entrée de plus.
const FORMATION: Array[Vector2] = [Vector2(-3.0, 1.5), Vector2(3.0, 1.5), Vector2(-5.5, 4.0),
		Vector2(5.5, 4.0), Vector2(-2.0, 5.0), Vector2(2.0, 5.0), Vector2(0.0, 7.5)]
const SLOT_REACH := 1.5       ## assez près de sa place
const SLOT_JOIN := 15.0       ## on la prend quand le meneur est aussi près
const ELBOW_ROOM := 2.2       ## écart voulu entre coéquipiers à l'arrêt
const GIFT_UNDER := 50.0      ## PV du meneur sous lesquels on lui donne un soin
const GIFT_REACH := 1.8       ## distance à laquelle on le dépose
const GIFT_PAUSE := 30.0      ## entre deux dons
const GIFT_SPOT := 3.0        ## on ne reprend pas son propre don
const GIFT_KINDS := ["bandage", "food"] ## soins qu'on donne, dans cet ordre
const LINE_CLEARANCE := 1.2   ## on ne tire pas si un allié est si près de la ligne de tir
const MIST_MARGIN := 15.0     ## bord de brume qu'on ne dépasse pas pour suivre
const HORSE_SIGHT := 25.0     ## détour accepté pour prendre un cheval comme le meneur
const DISMOUNT_NEAR := 10.0   ## le meneur à pied, on descend en le rejoignant
const CROUCH_NEAR := 12.0     ## le meneur accroupi si près, on s'accroupit aussi
const WAIT_GAP := 14.0        ## un meneur bot au pas quand un coéquipier est plus loin
const WAIT_STOP := 28.0       ## à l'arrêt au-delà
const WAIT_GIVE_UP := 200.0   ## perdu : on ne l'attend plus
const WAIT_PATIENCE := 20.0   ## jamais arrêté plus longtemps (coéquipier coincé)
const CRUMB_STEP := 2.0       ## écart entre deux repères de la trace du meneur
const CRUMB_STEP_INDOORS := 0.6
const CRUMBS := 250           ## longueur de la trace gardée
const CRUMB_LOOK := 8         ## repères examinés en avant, à chaque réflexion
const CRUMB_HERE := 4.0       ## repère à portée de main : le dernier posé l'emporte
const CRUMB_KEPT := 2         ## repères d'avance gardés quand on y va déjà
const CRUMB_LOST := 30.0      ## trace plus loin : on cherche un chemin droit au meneur
const PASS_WIDE := 1.8      ## écart pour contourner un coéquipier qui barre la route
const FOOT_WAIT := 10.0       ## meneur sur la montagne du dragon : attente à tant de m du sentier
const HOP := 30.0             ## bond vers le meneur quand aucun chemin court n'y mène

var leader: Fighter = null

var _crumbs := PackedVector2Array()
var _leader_up := false ## meneur sur un rempart, une tour ou à l'étage
var _followed := 0      ## numéro du meneur dont on a la trace
var _foe := 0           ## ennemi désigné par un coup
var _foe_until := 0.0
var _gift_at := 0.0
var _gift_spot := Vector2.INF
var _waiting_since := -1.0
var _heading := Vector2.ZERO ## sens de marche du meneur
var _me: Fighter = null
var _mates: Array[Fighter] = []


static func _flat(p: Vector3) -> Vector2:
	return Vector2(p.x, p.z)


## L'humain de l'équipe encore debout, sinon le plus petit numéro vivant (ou null).
static func leader_of(sim: MatchSim, f: Fighter) -> Fighter:
	var found: Fighter = null
	for mate in sim.members(f.team):
		if not mate.alive:
			continue
		if mate.human:
			return mate
		if found == null:
			found = mate
	return found


func update(sim: MatchSim, f: Fighter) -> void:
	if sim.team_size <= 1:
		return
	_me = f
	_mates = sim.members(f.team)
	leader = leader_of(sim, f)
	if leader == f:
		leader = null
	_leader_up = leader != null and sim.ground.decks.raised(leader.pos)
	track(sim)


## Retient où passe le meneur : là où il est passé, on peut passer. À chaque tic.
func track(sim: MatchSim) -> void:
	if leader == null:
		return
	if leader.id != _followed:
		_followed = leader.id
		_crumbs.clear()
		_heading = Vector2.ZERO
	var at := _flat(leader.pos)
	var indoors: bool = not sim.ground.homes.at(at.x, at.y).is_empty()
	var step := CRUMB_STEP_INDOORS if indoors else CRUMB_STEP
	if _crumbs.is_empty() or _crumbs[-1].distance_squared_to(at) >= step * step:
		if not _crumbs.is_empty():
			_heading = _crumbs[-1].direction_to(at)
		_crumbs.append(at)
		if _crumbs.size() > CRUMBS:
			_crumbs = _crumbs.slice(_crumbs.size() - CRUMBS)


## Événement « hurt » ou « blocked » du tic précédent : qui s'en prend à un coéquipier,
## ou que le meneur frappe, devient un ennemi.
func hear(sim: MatchSim, f: Fighter, victim: int, by: int) -> void:
	if by == 0:
		return
	var foe := 0
	var hit: Fighter = sim.being(victim)
	if Fighter.allied(f, hit):
		foe = by
	elif leader != null and by == leader.id:
		foe = victim
	if foe == 0 or foe == f.id:
		return
	var other: Fighter = sim.being(foe)
	if Fighter.allied(f, other) or (other.kind != "" and not other.stats.temper in HELP_AGAINST):
		return
	_foe = foe
	_foe_until = sim.time + ASSIST_SECONDS


## Se faire discret avec le meneur, tant qu'on est près de lui.
func crouches(f: Fighter) -> bool:
	return leader != null and leader.crouched \
			and _flat(leader.pos).distance_to(_flat(f.pos)) <= CROUCH_NEAR


## L'ennemi à combattre pour l'équipe, ou null.
func assist(sim: MatchSim, f: Fighter) -> Fighter:
	if _foe == 0 or sim.time > _foe_until:
		return null
	var other: Fighter = sim.being(_foe)
	var around := _flat(leader.pos if leader != null else f.pos)
	if not other.alive or _flat(other.pos).distance_to(around) > ASSIST_REACH:
		return null
	return other


## Peut-on s'en prendre de soi-même à cet ennemi sans abandonner le meneur ?
func accepts(f: Fighter, other: Fighter) -> bool:
	return leader == null or other.id == f.last_hurt_by \
			or _flat(other.pos).distance_to(_flat(leader.pos)) <= ENGAGE_REACH


## Se rendre au repère d'un coéquipier humain et l'y attendre. Vrai si l'on s'en occupe.
func go_ping(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2, safe: float) -> bool:
	if sim.team_size <= 1:
		return false
	var f: Fighter = brain.f
	var mark := sim.pings.latest(sim, f.team)
	if mark.is_empty():
		return false
	var at := _flat(mark.pos)
	if at.length() > safe or pos.distance_to(at) > PingRules.BOT_REACH:
		return false
	var offset := FORMATION[_rank_in_team(sim, f) % FORMATION.size()] * PingRules.BOT_SPREAD
	var high: bool = nav.decks.raised(mark.pos) or nav.decks.raised(f.pos)
	if not high and nav.straight_clear(at, at + offset):
		at += offset
	if pos.distance_to(at) <= PingRules.BOT_ARRIVE and (not high or _same_level(f.pos, mark.pos)):
		brain.halt()
	elif high:
		if not brain.climb_to(nav, pos, mark.pos, true):
			brain.walk_field(at, true)
	elif not brain.walk_to(nav, pos, at, true):
		brain.walk_field(at, true)
	return true


## Trop loin du meneur pour se battre, sauf si l'on vient d'être touché ou envoyé au loin.
func strayed(sim: MatchSim, f: Fighter) -> bool:
	return leader != null and sim.time - f.last_hurt_time > 3.0 \
			and sim.pings.latest(sim, f.team).is_empty() \
			and _flat(f.pos).distance_to(_flat(leader.pos)) > LEASH


## Tant que le meneur est hors de la brume, on reste avec lui ; s'il y reste, on le quitte.
func safe_radius(sim: MatchSim, safe: float) -> float:
	if leader == null:
		return safe
	var far := _flat(leader.pos).length()
	var edge: float = float(sim.mist.radius) - MIST_MARGIN
	return maxf(safe, minf(far + FOLLOW_RUN, edge)) if far < edge else safe


## Jusqu'où, autour du meneur, on va chercher du matériel.
func _leash() -> float:
	if not leader.human:
		return LOOT_MOVING if leader.speed > 1.0 else LOOT_LEASH
	var reach := HUMAN_LOOT_STILL
	if leader.speed > Rules.walk_speed(leader.boots) + 0.5:
		reach = HUMAN_LOOT_RUN
	elif leader.speed > 1.0:
		reach = HUMAN_LOOT_WALK
	return reach


## Avec un meneur humain, certains alliés osent voler, selon le village.
func _steals(village: int) -> bool:
	return absi(hash([_me.id, village, "vol"])) % 100 < int(STEAL_SHARE * 100.0)


## Cet objet est-il pour nous ? Ce qui sert au meneur humain tout près de lui reste à lui,
## et un allié plus près qui en a besoin passe avant.
func may_take(item: Dictionary) -> bool:
	if leader == null:
		return true
	if _elsewhere(item.pos):
		return false
	var at := _flat(item.pos)
	var far := at.distance_to(_flat(leader.pos))
	if far > _leash() or (Rules.CONSUMABLES.has(item.kind) and at.distance_to(_gift_spot) < GIFT_SPOT):
		return false
	if not leader.human:
		return true
	if item.owner >= 0 and not _steals(item.owner):
		return false
	return (far >= HUMAN_CLAIM or not _serves(item, leader)) and not _mate_first(item, at)


func _mate_first(item: Dictionary, at: Vector2) -> bool:
	var mine := at.distance_to(_flat(_me.pos))
	return _mates.any(func(m: Fighter) -> bool:
		return m != _me and m != leader and m.alive and not m.human \
				and at.distance_to(_flat(m.pos)) < mine - MATE_CLAIM \
				and _serves(item, m))


## L'objet améliorerait-il l'équipement de ce combattant ?
static func _serves(item: Dictionary, who: Fighter) -> bool:
	if not Rules.wants(item, who.armor, who.supplies, who.arrows, who.shield, who.boots):
		return false
	match item.kind:
		"weapon":
			var weakest: float = minf(Rules.weapon_value(who.weapons[0]),
					Rules.weapon_value(who.weapons[1]))
			return not item.item in who.weapons and Rules.weapon_value(item.item) > weakest
		"arrows":
			return who.weapons.any(func(w: String) -> bool:
				return w != "" and Rules.WEAPONS[w].speed > 0.0)
	return true


func may_open(chest: Dictionary) -> bool:
	if leader == null:
		return true
	if _elsewhere(chest.pos):
		return false
	return (chest.stand as Vector2).distance_to(_flat(leader.pos)) <= _leash() \
			and not (leader.human and chest.village >= 0 and not _steals(chest.village))


## Le meneur est monté et ceci est à un autre niveau : on ne le quitte pas pour ça.
func _elsewhere(at: Vector3) -> bool:
	return _leader_up and absf(at.y - leader.pos.y) > LEVEL_GAP


static func _same_level(a: Vector3, b: Vector3) -> bool:
	return absf(a.y - b.y) <= LEVEL_GAP


## Vue libre à hauteur de poitrine : en haut, la grille des chemins ne dit rien.
func _sees_leader(sim: MatchSim, f: Fighter) -> bool:
	return sim.ground.line_clear(f.pos + Vector3.UP * MatchSim.CHEST,
			leader.pos + Vector3.UP * MatchSim.CHEST)


## Le meneur est blessé et sans soin : lui en déposer un aux pieds. Vrai si on s'en occupe.
func give(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2) -> bool:
	if leader == null or leader.hp >= GIFT_UNDER or sim.time < _gift_at \
			or Rules.bag_count(leader.supplies) > 0:
		return false
	var f: Fighter = brain.f
	var kind := ""
	for wanted: String in GIFT_KINDS:
		if int(f.supplies.get(wanted, 0)) > 0:
			kind = wanted
			break
	var at := _flat(leader.pos)
	# Un autre allié a déjà déposé un soin à ses pieds.
	if sim.team_size > 2 and sim.loot_near(leader.pos, GIFT_SPOT).any(func(l: Dictionary) -> bool: return l.kind in GIFT_KINDS):
		return false
	if kind == "" or pos.distance_to(at) > LEASH:
		return false
	if pos.distance_to(at) <= GIFT_REACH and _same_level(f.pos, leader.pos) \
			and (nav.straight_clear(pos, at) or (_leader_up and _sees_leader(sim, f))):
		brain.halt()
		if not f.busy():
			f.intent.drop = 2 + Rules.CONSUMABLES.keys().find(kind)
			_gift_at = sim.time + GIFT_PAUSE
			_gift_spot = pos
	else:
		brain.climb_to(nav, pos, leader.pos, true)
	return true


## Rester près du meneur, sans le coller, sans s'enfoncer dans la brume (safe).
func follow(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2, safe: float) -> void:
	if _horse(sim, brain, nav, pos):
		return
	var f: Fighter = brain.f
	# Meneur sur la montagne du dragon : la grille des chemins n'y monte pas. Le suivre menait
	# au-delà de la porte, d'où l'on redescendait aussitôt, sans fin. On attend au pied.
	var site: Dictionary = sim.data.dragon
	if sim.dragon.active and DragonPlan.beyond_gate(site, leader.pos) \
			and not DragonPlan.beyond_gate(site, f.pos):
		var foot := DragonPlan.point(site, float(site.foot) + FOOT_WAIT, 0.0)
		if foot.length() > safe: # la brume passe avant l'attente
			foot = foot.limit_length(maxf(safe - 2.0, 0.0))
		var gap := pos.distance_to(foot)
		if gap <= FOLLOW_NEAR:
			brain.halt()
		elif not brain.walk_to(nav, pos, foot, gap > FOLLOW_RUN):
			_catch_up(sim, brain, nav, pos, foot, gap > FOLLOW_RUN)
		return
	var target := _flat(leader.pos)
	if target.length() > safe:
		target = target.limit_length(maxf(safe - 2.0, 0.0))
	var dist := pos.distance_to(target)
	var run := dist > FOLLOW_RUN or (dist > FOLLOW_NEAR and leader.speed > Rules.walk_speed(leader.boots) + 0.5)
	# Le meneur ou soi en hauteur : par les escaliers. Meneur dans la brume : on reste en deçà.
	var kept := target == _flat(leader.pos)
	if (_leader_up and kept) or nav.decks.raised(f.pos):
		var goal := leader.pos if kept \
				else Vector3(target.x, sim.data.height_at(target.x, target.y), target.y)
		if kept and _same_level(f.pos, goal) and dist <= FOLLOW_UP_NEAR and _sees_leader(sim, f):
			brain.halt()
		elif not brain.climb_to(nav, pos, goal, run):
			_catch_up(sim, brain, nav, pos, target, run)
		return
	var home: Dictionary = sim.ground.homes.at(target.x, target.y)
	var near := FOLLOW_NEAR
	if not home.is_empty():
		near = FOLLOW_INDOORS
		if sim.ground.homes.at(pos.x, pos.y).get("id", -1) != home.id:
			# Dehors alors qu'il est entré : entrer s'il reste de la place, sinon attendre
			# à côté de la porte.
			var spot := shelter(sim, home, target, _rank_in_team(sim, f))
			if spot == Vector2.INF:
				_wait_outside(brain, nav, pos, home, run, _rank_in_team(sim, f))
			else:
				brain.walk_to(nav, pos, spot, run)
			return
	if home.is_empty() and sim.team_size > 2 and dist <= SLOT_JOIN \
			and _take_place(sim, brain, nav, pos, target):
		return
	if dist <= near and nav.straight_clear(pos, target):
		var away := target.direction_to(pos)
		if away == Vector2.ZERO:
			away = Vector2.RIGHT.rotated(f.id)
		if dist < TOO_CLOSE and nav.straight_clear(pos, pos + away * 2.0):
			brain.walk_to(nav, pos, pos + away * 2.0, false)
		else:
			brain.halt()
		return
	_catch_up(sim, brain, nav, pos, target, run)


## La place de ce rang autour d'un meneur en « at » ; Vector2.INF si le décor n'en laisse pas.
func place_of(nav: NavGrid, rank: int, at: Vector2) -> Vector2:
	var ahead := _heading
	if ahead == Vector2.ZERO:
		ahead = Vector2(-sin(leader.heading), -cos(leader.heading))
	var offset := FORMATION[rank % FORMATION.size()]
	var right := Vector2(-ahead.y, ahead.x)
	for share: float in [1.0, 0.6]:
		var spot := at + (right * offset.x - ahead * offset.y) * share
		if nav.straight_clear(at, spot):
			return spot
	return Vector2.INF


## Rejoindre sa place puis s'y tenir, sans se coller aux autres. Faux : suivre comme à deux.
func _take_place(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2, at: Vector2) -> bool:
	var f: Fighter = brain.f
	var spot := place_of(nav, _rank_in_team(sim, f), at)
	if spot == Vector2.INF:
		return false
	var gap := pos.distance_to(spot)
	if gap > SLOT_REACH:
		if not nav.straight_clear(pos, spot):
			return false
		brain.walk_to(nav, pos, spot, gap > FOLLOW_NEAR or (leader.speed > 1.0 and gap > SLOT_REACH * 2.0))
		return true
	var push := _crowding(f, pos)
	if push != Vector2.ZERO and nav.straight_clear(pos, pos + push * 2.0):
		brain.walk_to(nav, pos, pos + push * 2.0, false)
	else:
		brain.halt()
	return true


## Direction qui éloigne des coéquipiers trop proches, nulle s'il n'y en a pas.
func _crowding(f: Fighter, pos: Vector2) -> Vector2:
	var push := Vector2.ZERO
	for mate in _mates:
		var at := _flat(mate.pos)
		var gap := pos.distance_to(at)
		if mate != f and mate.alive and gap < ELBOW_ROOM and _same_level(mate.pos, f.pos):
			var away := at.direction_to(pos) if gap > 0.01 else Vector2.RIGHT.rotated(f.id)
			push += away * (ELBOW_ROOM - gap)
	return push.normalized()


## Un point libre dans la maison, à l'écart du meneur ; Vector2.INF s'il n'y en a pas.
func shelter(sim: MatchSim, home: Dictionary, taken: Vector2, skip := 0) -> Vector2:
	var homes: RefCounted = sim.ground.homes
	var middle := NavGrid.home_middle(home)
	var inside: Vector2 = home.inside
	var places := PackedVector2Array([middle, middle.lerp(inside, 0.5), inside,
			middle + (inside - middle).orthogonal() * 0.6, middle - (inside - middle).orthogonal() * 0.6])
	places.append_array(home.nodes) # les grandes maisons ont d'autres pièces
	for p: Vector2 in places:
		if p.distance_to(taken) >= TOO_CLOSE and sim.ground.is_free(p.x, p.y) \
				and not homes.at(p.x, p.y).is_empty():
			if skip <= 0: # à plusieurs alliés, chacun le sien
				return p
			skip -= 1
	return Vector2.INF


## Rang de ce bot parmi les suiveurs : 0 le premier.
func _rank_in_team(sim: MatchSim, f: Fighter) -> int:
	var rank := 0
	for mate in sim.members(f.team):
		if mate == f:
			break
		rank += int(mate.alive and mate != leader)
	return rank


## À côté de la porte, jamais devant ; à plusieurs, de part et d'autre et en file.
func _wait_outside(brain: RefCounted, nav: NavGrid, pos: Vector2, home: Dictionary, run: bool,
		rank := 0) -> void:
	var door: Vector2 = home.outside
	var side: Vector2 = (door - (home.inside as Vector2)).normalized().orthogonal() * 2.0
	side *= (1.0 + floorf(rank * 0.5)) * (-1.0 if rank % 2 == 1 else 1.0)
	for spot: Vector2 in [door + side, door - side]:
		if nav.straight_clear(door, spot):
			if pos.distance_to(spot) < 0.8:
				brain.halt()
			else:
				brain.walk_to(nav, pos, spot, run)
			return
	brain.walk_to(nav, pos, door, run)


## En ligne droite si possible, sinon sur la trace du meneur, sinon par un chemin court.
func _catch_up(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2, target: Vector2,
		run: bool) -> void:
	if nav.straight_clear(pos, target):
		brain.walk_to(nav, pos, target, run)
		return
	# Bloqué il y a un instant : on laisse faire le détour de bot_brain.
	if sim.time < brain.detour_until():
		return
	# Le repère le plus récent tout près : le plus proche faisait tourner sans fin quand la
	# trace repasse sur elle-même (on revenait à son ancien passage, puis au nouveau).
	# Sur un talus trop raide pour la grille, aucun repère ne paraît en vue : sans cette exception,
	# l'allié revenait au plus ancien, puis repartait, sans fin.
	var nearest := -1
	var best := INF
	var astray := nav.off_grid(pos)
	for k in _crumbs.size():
		var d := pos.distance_squared_to(_crumbs[k])
		if d < CRUMB_HERE * CRUMB_HERE and (astray or nav.straight_clear(pos, _crumbs[k])):
			best = CRUMB_HERE * CRUMB_HERE
			nearest = k
		elif d <= best and (d >= CRUMB_HERE * CRUMB_HERE or best > CRUMB_HERE * CRUMB_HERE):
			best = d
			nearest = k
	if nearest >= 0 and best < CRUMB_LOST * CRUMB_LOST:
		for k in range(mini(nearest + CRUMB_LOOK, _crumbs.size() - 1), nearest - 1, -1):
			if nav.straight_clear(pos, _crumbs[k]):
				# Le long d'un mur, le repère suivant peut paraître caché tout près du but : on garde
				# celui où l'on va déjà, sinon on revient au précédent, puis on repart, sans fin.
				var headed := _crumbs.find(brain.heading())
				var points := _crumbs.slice(headed if headed > k and headed <= k + CRUMB_KEPT else k)
				points.append(target)
				brain.walk_path(points, run)
				return
		if brain.walk_to(nav, pos, _crumbs[mini(nearest + 1, _crumbs.size() - 1)], run):
			return
	if brain.walk_to(nav, pos, target, run):
		return
	if pos.distance_to(target) > HOP and brain.walk_to(nav, pos, pos + pos.direction_to(target) * HOP, run):
		return
	brain.walk_field(target, run)


## Le meneur à cheval : en prendre un proche, sinon courir. À pied : descendre près de lui.
func _horse(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2) -> bool:
	var f: Fighter = brain.f
	if f.aboard != null: # assis derrière le meneur : on se laisse porter (bot_brain.gd fait descendre)
		brain.halt()
		return true
	# Le meneur tient les rênes d'une charrette : on monte derrière lui.
	if leader.mount != null and int(Riding.stats(leader.mount.kind).get("seats", 0)) > 0:
		if f.mount == null and leader.mount.mate == 0 \
				and pos.distance_to(_flat(Riding.seat_place(leader.mount))) < Riding.REACH - 0.5:
			brain.halt()
			f.intent.mount = true
			return true
		return brain.walk_to(nav, pos, _flat(Riding.seat_place(leader.mount)), true)
	if leader.mount == null:
		if f.mount != null and pos.distance_to(_flat(leader.pos)) < DISMOUNT_NEAR:
			f.intent.mount = true
		return false
	if f.mount != null or nav.decks.raised(f.pos): # on ne monte pas en selle en hauteur
		return false
	var found: Fighter = null
	var best := HORSE_SIGHT
	for c in sim.population.near(f.pos, HORSE_SIGHT):
		var gap := pos.distance_to(_flat(c.pos))
		if gap < best and c.rider == 0 and not Riding.stats(c.kind).is_empty() and not c.stats.has("driven"):
			best = gap
			found = c
	if found == null:
		return false
	if best < Riding.REACH - 0.5:
		brain.halt()
		f.intent.mount = true
		return true
	return brain.walk_to(nav, pos, _flat(found.pos), true)


## Point à viser pour atteindre « target » : à côté d'un coéquipier qui barre la route
## (le serveur ne laisse pas un bot passer à travers un joueur).
func around(sim: MatchSim, f: Fighter, nav: NavGrid, target: Vector2) -> Vector2:
	if sim.team_size <= 1:
		return target
	var from := _flat(f.pos)
	for mate in sim.members(f.team):
		var at := _flat(mate.pos)
		if mate == f or not mate.alive or not _same_level(mate.pos, f.pos) \
				or from.distance_to(at) > PASS_WIDE \
				or at.distance_to(Geometry2D.get_closest_point_to_segment(at, from, target)) \
				>= Rules.MIN_SEPARATION or (at - from).dot(target - from) <= 0.0:
			continue
		var side := from.direction_to(target).orthogonal() * PASS_WIDE
		if side.dot(from - at) < 0.0:
			side = -side
		for spot: Vector2 in [at + side, at - side]:
			if nav.straight_clear(from, spot):
				return spot
	return target


## Meneur bot : distance du coéquipier bot à attendre, 0 si personne (un humain ne
## suit que lui-même, et un coéquipier trop loin est perdu).
func _straggler(sim: MatchSim, f: Fighter) -> float:
	var worst := 0.0
	if sim.team_size > 1 and leader == null:
		for mate in sim.members(f.team):
			var gap := _flat(mate.pos).distance_to(_flat(f.pos))
			if mate != f and mate.alive and not mate.human and gap < WAIT_GIVE_UP:
				worst = maxf(worst, gap)
	return worst


## En voyage, le meneur bot ralentit puis s'arrête pour ne pas semer les siens.
func wait(sim: MatchSim, brain: RefCounted) -> void:
	var gap := _straggler(sim, brain.f)
	if gap <= WAIT_STOP:
		_waiting_since = -1.0
		if gap > WAIT_GAP:
			brain.slow_down()
		return
	if _waiting_since < 0.0:
		_waiting_since = sim.time
	if sim.time - _waiting_since < WAIT_PATIENCE:
		brain.halt()


## Un meneur bot ne prend un cheval que s'il en reste un pour chaque coéquipier à pied.
func may_ride(sim: MatchSim, f: Fighter) -> bool:
	if sim.team_size <= 1 or leader != null:
		return true
	var needed := 0
	for mate in sim.members(f.team):
		needed += int(mate.alive and mate.mount == null)
	for c in sim.population.near(f.pos, HORSE_SIGHT):
		needed -= int(c.rider == 0 and not Riding.stats(c.kind).is_empty() and not c.stats.has("driven"))
	return needed <= 0


## Un allié se tient-il entre le tireur et sa cible ?
func blocks_shot(sim: MatchSim, f: Fighter, target: Vector3) -> bool:
	if sim.team_size <= 1:
		return false
	var from := _flat(f.pos)
	var to := _flat(target)
	for mate in sim.members(f.team):
		if mate == f or not mate.alive:
			continue
		var at := _flat(mate.pos)
		var on := Geometry2D.get_closest_point_to_segment(at, from, to)
		# La hauteur du tir à cet endroit : un allié à un autre étage ne gêne pas.
		var share := from.distance_to(on) / maxf(from.distance_to(to), 0.01)
		if on.distance_to(from) > 0.5 and at.distance_to(on) < LINE_CLEARANCE \
				and absf(mate.pos.y - lerpf(f.pos.y, target.y, share)) < mate.height():
			return true
	return false
