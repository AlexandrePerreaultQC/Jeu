extends RefCounted
## Ruses d'un bot : se cacher, rompre le combat, prendre à revers, se battre à plusieurs.
## bot_brain.gd garde la main ; il demande ici quand et où. Un bot n'utilise que ce qu'un
## joueur verrait : places, regards, armes en main, coups reçus.
##
## Interface, appelée par bot_brain.gd et bot_director.gd : setup, update, on_hurt, wants_out,
## at_bay, retreat, heal_in_cover, lie_low, lie_in_wait, wait_for_mates, way_in, favours,
## called, pouncing.
## Coût : au plus une recherche d'abri par tic pour tous les bots (searches_left du directeur) ;
## le reste se limite à quelques distances. Le hasard est à part : il ne décale pas les autres
## tirages de la partie.

const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")
const Tempers := preload("res://src/bots/tempers.gd")

# --- Réglages (mètres et secondes) ---
const RETHINK := 30.0         ## une décision prise envers quelqu'un tient aussi longtemps
## Fuite.
const ATTACKERS_SECONDS := 5.0 ## qui nous a frappé depuis si peu compte comme assaillant
const MATE_NEAR := 12.0       ## un coéquipier aussi près compte avec nous
const PINNED_GAP := 18.0      ## touché de plus loin, sans arme de tir : à l'abri
const OUT_SECONDS := 4.0      ## une fuite décidée dure au moins autant
const OUT_AGAIN := 14.0       ## puis on ne la décide plus avant autant
const BAY_HITS := 2           ## frappé autant de fois en fuyant : on fait face
const BAY_GAP := 4.0          ## à un adversaire aussi près
const BAY_SECONDS := 5.0
## Abris.
const REFUGE_REACH := 28.0    ## cachettes examinées en fuite
const REFUGE_STEP := 16.0     ## et points à l'écart, pour un mur entre soi et la menace
const REFUGE_TURNS: Array[float] = [0.0, 0.7, -0.7, 1.3, -1.3]
const REFUGE_LEAST := 6.0     ## plus près de soi : on y est déjà
const REFUGE_CLEAR := 10.0    ## une cachette plus près de la menace ne sert à rien
const REFUGE_KEEP := 5.0      ## un abri choisi le reste aussi longtemps, au plus
const REFUGE_PAUSE := 1.0     ## entre deux recherches vaines
const COVERS_TRIED := 3       ## cachettes dont on vérifie l'accès, les meilleures d'abord
const HOLD_GAP := 12.0        ## bien caché et la menace plus loin : on ne bouge plus
const HEAL_REACH := 12.0      ## détour pour se soigner caché
const HEAL_WARY := 30.0       ## seulement si l'on a vu une menace depuis si peu
const LOW_HP := 60.0          ## au-dessus, on ne reste pas caché après une fuite
## Embuscade.
const AMBUSH_MIN := 8.5       ## l'autre est au moins aussi loin
const AMBUSH_MAX := 40.0
const AMBUSH_REACH := 12.0    ## la cachette, au plus aussi loin de soi
const AMBUSH_WAIT := 8.0      ## patience
const AMBUSH_VIEW := 70.0     ## degrés : il vient vers nous
const POUNCE := 6.0           ## on bondit (au-dessus de HIDDEN_SIGHT : avant d'être vu)
const POUNCE_SECONDS := 3.0   ## l'élan du bond : premier coup souvent chargé
const POUNCE_CHARGE := 0.6    ## chance que ce coup soit chargé
## Approche.
const PERCHED := 0.15         ## au-dessus du sol : droit sur lui
const CLOSE := 3.0            ## plus près : droit dessus
const FLANK_MAX := 30.0       ## on ne contourne pas de plus loin
const UNSEEN := 60.0          ## degrés : il regarde ailleurs
const BACK := 125.0           ## on est déjà dans son dos
const BACK_STEP := 4.5        ## point visé derrière lui
const WEAVE_MIN := 8.0        ## zigzag devant un tireur, entre ces distances
const WEAVE_MAX := 45.0
const WEAVE_VIEW := 25.0      ## degrés : il nous vise
const WEAVE_ANGLE := 0.55     ## radians d'écart de part et d'autre
const WEAVE_HOLD := Vector2(0.7, 1.4) ## secondes d'un même côté
const WEAVE_SKILL := 0.25     ## sous cette habileté, on court tout droit
## À plusieurs contre un : la place de chacun autour de lui, comptée depuis le premier.
const SURROUND: Array[float] = [0.0, 1.95, -1.95, 2.7, -2.7]
const SURROUND_RADIUS := 3.5
const SURROUND_REACH := 15.0  ## un coéquipier aussi près de l'adversaire en est
const SURROUND_THERE := 1.0
const FOCUS := 0.7            ## l'adversaire d'un coéquipier paraît d'autant plus près
const CALL_REACH := 30.0      ## on vient aider un coéquipier au combat aussi près
const RALLY_GAP := 18.0       ## coéquipier plus loin : le meneur l'attend avant d'attaquer
const RALLY_LOST := 80.0      ## plus loin encore, il s'en passe
const RALLY_FOE := 14.0       ## adversaire plus près : trop tard pour attendre
const RALLY_WAIT := 6.0

var active := true            ## faux : bot sans ruse (tools/bench_bots.gd)
var temper := "bold"
var low := false              ## s'accroupir : caché ou près de l'être
## Ce qui a été fait, pour les tests et les mesures.
var counts := {"fled": 0, "bay": 0, "hidden": 0, "ambush": 0, "pounce": 0, "flank": 0,
		"surround": 0, "weave": 0, "called": 0}

var _rng := RandomNumberGenerator.new()
var _me: Fighter = null
var _hurt_by := {}            ## numéro -> instant du dernier coup reçu de lui
var _fled_hits := 0
var _bay_until := 0.0
var _out_until := -INF
var _threat_time := -INF      ## dernière fois qu'un ennemi était en vue
var _low_until := 0.0         ## on reste caché jusque-là après une fuite
var _spot := Vector2.INF      ## abri choisi
var _spot_until := 0.0
var _spot_low := false        ## c'est une cachette (et non un mur)
var _search_at := 0.0
var _choices := {}            ## [ruse, numéro] -> [oui ou non, instant d'oubli]
var _foe := 0                 ## adversaire guetté
var _wait_until := 0.0
var _pounce_until := 0.0
var _weave := 1.0
var _weave_until := 0.0
var _rally_foe := 0
var _rally_until := 0.0
var _mates: Array[RefCounted] = [] ## cerveaux des coéquipiers bots encore debout


func setup(sim: MatchSim, f: Fighter) -> void:
	_me = f
	_rng.seed = hash([sim.rng.seed, f.id, "ruses"])
	temper = Tempers.draw(_rng)


static func _flat(p: Vector3) -> Vector2:
	return Vector2(p.x, p.z)


func _trait(key: String) -> float:
	return Tempers.TEMPERS[temper][key]


## Au début de chaque réflexion.
func update(sim: MatchSim, brains: Dictionary) -> void:
	low = false
	_mates.clear()
	if sim.team_size > 1 and active:
		for mate in sim.members(_me.team):
			if mate != _me and mate.alive and not mate.human and brains.has(mate.id):
				_mates.append(brains[mate.id])


## Un coup reçu (événement « hurt » du tic précédent).
func on_hurt(sim: MatchSim, by: int, fleeing: bool) -> void:
	if by == 0 or not active:
		return
	_hurt_by[by] = sim.time
	_foe = 0 # repéré : plus d'embuscade
	_low_until = 0.0
	if not fleeing:
		return
	if _flat(sim.being(by).pos).distance_to(_flat(_me.pos)) <= BAY_GAP:
		_fled_hits += 1
	if _fled_hits >= BAY_HITS:
		_fled_hits = 0
		_bay_until = sim.time + BAY_SECONDS
		counts.bay += 1


## Oui ou non, selon le tempérament ; la réponse tient RETHINK secondes par adversaire.
func _would(sim: MatchSim, ruse: String, id: int) -> bool:
	var key := [ruse, id]
	var known: Array = _choices.get(key, [])
	if known.is_empty() or known[1] < sim.time:
		if _choices.size() > 40:
			_choices.clear()
		known = [_rng.randf() < _trait(ruse), sim.time + RETHINK]
		_choices[key] = known
	return known[0]


## Degrés entre le regard de « who » et la direction de « at ».
static func _off_view(who: Fighter, at: Vector2) -> float:
	var ahead := Vector2(-sin(who.heading), -cos(who.heading))
	return rad_to_deg(absf(ahead.angle_to(at - _flat(who.pos))))


static func _shooter(who: Fighter) -> bool:
	return who.arrows > 0 and Rules.WEAPONS.has(who.weapon()) and Rules.WEAPONS[who.weapon()].speed > 0.0


# --- Fuir -------------------------------------------------------------------

## Dos au mur ou rattrapé : on fait face au lieu de fuir.
func at_bay(sim: MatchSim) -> bool:
	return sim.time < _bay_until


## Rompre le combat : contre plusieurs, ou sous les flèches de qui l'on ne peut atteindre.
func wants_out(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2, gap: float,
		foe: Fighter, safe: float) -> bool:
	if not active or foe.kind != "":
		return false
	if sim.time < _out_until:
		return true
	if sim.time < _out_until + OUT_AGAIN - OUT_SECONDS:
		return false
	var out := false
	if _me.hp < _trait("outnumbered"):
		var against := 0
		for id: int in _hurt_by:
			var other: Fighter = sim.being(id)
			against += int(sim.time - _hurt_by[id] < ATTACKERS_SECONDS and other.alive and other.kind == "")
		var with := 1
		if against > 1:
			for mate in sim.members(_me.team):
				with += int(mate != _me and mate.alive and mate.pos.distance_to(_me.pos) < MATE_NEAR)
		out = against > with
	if not out and _me.hp < _trait("pinned") and gap > PINNED_GAP and _shooter(foe) \
			and sim.time - _hurt_by.get(foe.id, -INF) < ATTACKERS_SECONDS \
			and brain._ranged_slot() < 0:
		out = _refuge(sim, brain, nav, pos, _flat(foe.pos), safe)
	if out:
		_out_until = sim.time + OUT_SECONDS
	return out


## Fuite en cours : vers un abri. Faux s'il n'y en a pas (bot_brain court alors à l'opposé).
func retreat(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2, threat: Vector2) -> bool:
	if not active:
		return false
	if sim.time > _threat_time + OUT_SECONDS or _low_until == 0.0:
		counts.fled += 1
		_fled_hits = 0
	_threat_time = sim.time
	_low_until = sim.time + _trait("low")
	if sim.ground.in_cover(_me.pos, true) and pos.distance_to(threat) > HOLD_GAP \
			and sim.time - _me.last_hurt_time > 1.0:
		_hide(brain)
		return true
	if not _refuge(sim, brain, nav, pos, threat, float(sim.mist.radius)):
		return false
	if brain.walk_to(nav, pos, _spot, true):
		brain.mode = brain.Mode.FLEE
		return true
	_drop_spot(sim)
	return false


func _drop_spot(sim: MatchSim) -> void:
	_spot = Vector2.INF
	_search_at = sim.time + REFUGE_PAUSE


## Garde ou cherche un abri (_spot) : derrière un coéquipier, hors de vue, ou caché.
func _refuge(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2, threat: Vector2,
		safe: float) -> bool:
	if _spot != Vector2.INF and sim.time < _spot_until and pos.distance_to(_spot) > 1.5 \
			and threat.distance_to(_spot) > pos.distance_to(_spot):
		return true
	_spot = Vector2.INF
	if not _may_search(sim, brain):
		return false
	var away := threat.direction_to(pos)
	var found := Vector2.INF
	for mate in sim.members(_me.team) if sim.team_size > 1 else []:
		var at := _flat(mate.pos)
		var behind := at + threat.direction_to(at) * 4.0
		if mate != _me and mate.alive and mate.hp > _me.hp and pos.distance_to(behind) > REFUGE_LEAST \
				and pos.distance_to(at) < REFUGE_REACH and pos.direction_to(at).dot(away) > -0.3 \
				and behind.length() < safe and nav.straight_clear(pos, behind):
			found = behind
			break
	_spot_low = false
	if found == Vector2.INF:
		var eye := Vector3(threat.x, sim.ground.ground_y(threat.x, threat.y) + Rules.SHOT_HEIGHT, threat.y)
		for turn: float in REFUGE_TURNS:
			var p := pos + away.rotated(turn) * REFUGE_STEP
			if p.length() < safe and nav.straight_clear(pos, p) and not sim.ground.line_clear(eye,
					Vector3(p.x, sim.ground.ground_y(p.x, p.y) + Rules.SHOT_HEIGHT, p.y)):
				found = p
				break
	if found == Vector2.INF:
		found = _cover(sim, nav, pos, threat, REFUGE_REACH, REFUGE_LEAST, safe)
		_spot_low = found != Vector2.INF
	if found == Vector2.INF:
		_drop_spot(sim)
		return false
	_spot = found
	_spot_until = sim.time + REFUGE_KEEP
	return true


## Une recherche par tic pour tous, et une pause après un échec.
func _may_search(sim: MatchSim, brain: RefCounted) -> bool:
	var boss: RefCounted = brain.director.get_ref()
	if sim.time < _search_at or boss.searches_left <= 0:
		return false
	boss.searches_left -= 1
	return true


## La meilleure cachette : proche, loin de la menace, accessible tout droit.
func _cover(sim: MatchSim, nav: NavGrid, pos: Vector2, threat: Vector2, reach: float, least: float,
		safe: float) -> Vector2:
	var best: Array[Vector3] = [] # x, z, note ; la meilleure (la plus basse) d'abord
	for patch: Vector3 in sim.ground.covers_near(pos, reach):
		var p := Vector2(patch.x, patch.y)
		var far := pos.distance_to(p)
		var from_threat := threat.distance_to(p)
		if far < least or from_threat < maxf(REFUGE_CLEAR, far) or p.length() > safe:
			continue
		var score := far - from_threat * 0.5
		var k := 0
		while k < best.size() and best[k].z <= score:
			k += 1
		if k < COVERS_TRIED:
			best.insert(k, Vector3(p.x, p.y, score))
			if best.size() > COVERS_TRIED:
				best.resize(COVERS_TRIED)
	for c in best:
		var p := Vector2(c.x, c.y)
		if nav.straight_clear(pos, p):
			return p
	return Vector2.INF


# --- Se cacher --------------------------------------------------------------

func _hide(brain: RefCounted) -> void:
	brain.halt()
	brain.mode = brain.Mode.HIDE
	if not low:
		counts.hidden += 1
	low = true


## Aller à la cachette choisie, puis s'y tenir. Faux si l'on ne peut l'atteindre.
func _settle(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2) -> bool:
	if pos.distance_to(_spot) < 1.0 or (pos.distance_to(_spot) < 3.0 and sim.ground.in_cover(_me.pos, true)):
		_hide(brain)
		return true
	if not brain.walk_to(nav, pos, _spot, true):
		_drop_spot(sim)
		return false
	brain.mode = brain.Mode.HIDE
	return true


## Un ennemi en vue : on s'en souvient pour se soigner à couvert.
func saw_threat(sim: MatchSim) -> void:
	_threat_time = sim.time


## Avant un soin, gagner une cachette toute proche. Faux : se soigner ici.
func heal_in_cover(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2, threat: Vector2,
		safe: float) -> bool:
	if not active or _me.mount != null or sim.time - _threat_time > HEAL_WARY:
		return false
	low = sim.ground.in_cover(_me.pos, true)
	if low:
		return false
	if _spot == Vector2.INF or not _spot_low or sim.time > _spot_until:
		_spot = Vector2.INF
		if not _may_search(sim, brain):
			return false
		_spot = _cover(sim, nav, pos, threat, HEAL_REACH, 0.0, safe)
		_spot_low = true
		_spot_until = sim.time + REFUGE_KEEP
		if _spot == Vector2.INF:
			_search_at = sim.time + REFUGE_KEEP
			return false
	return pos.distance_to(_spot) > 1.0 and _settle(sim, brain, nav, pos)


## La menace perdue de vue après une fuite : rester caché un moment.
func lie_low(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2, threat: Vector2,
		safe: float) -> bool:
	if not active or sim.time > _low_until or _me.hp > LOW_HP or _me.mount != null \
			or pos.length() > safe:
		return false
	if sim.ground.in_cover(_me.pos, true):
		_hide(brain)
		return true
	if _spot != Vector2.INF and sim.time < _spot_until and _spot.length() <= safe:
		if _spot_low or pos.distance_to(_spot) > 1.5:
			return _settle(sim, brain, nav, pos)
	if not _may_search(sim, brain):
		return false
	_spot = _cover(sim, nav, pos, threat, HEAL_REACH * 1.5, 0.0, safe)
	_spot_low = true
	_spot_until = sim.time + REFUGE_KEEP
	if _spot == Vector2.INF:
		_low_until = 0.0 # rien où se cacher : la vie reprend
		return false
	return _settle(sim, brain, nav, pos)


## Quelqu'un vient sans nous viser : l'attendre dans une cachette et lui tomber dessus au
## corps à corps. Vrai tant qu'on guette.
func lie_in_wait(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2, gap: float,
		foe: Fighter, safe: float) -> bool:
	if not active or foe.kind != "" or _me.mount != null:
		return false
	if _foe == foe.id:
		if gap <= POUNCE:
			_foe = 0
			_pounce_until = sim.time + POUNCE_SECONDS
			_choices[["ambush", foe.id]] = [false, sim.time + RETHINK]
			counts.pounce += 1
			return false
		if sim.time < _wait_until and gap <= AMBUSH_MAX + 5.0 and _settle(sim, brain, nav, pos):
			return true
		_foe = 0
		_choices[["ambush", foe.id]] = [false, sim.time + RETHINK]
		return false
	_foe = 0
	if gap < AMBUSH_MIN or gap > AMBUSH_MAX or not _would(sim, "ambush", foe.id) \
			or sim.time - _me.last_hurt_time < ATTACKERS_SECONDS or foe.speed < 1.0 or foe.draw >= 0.0 \
			or _off_view(foe, pos) > AMBUSH_VIEW or brain.team.leader != null:
		return false
	var melee: int = brain._melee_slot()
	if melee < 0 or _me.weapons[melee] == "" or not _may_search(sim, brain):
		return false
	var spot := _cover(sim, nav, pos, _flat(foe.pos), AMBUSH_REACH, 0.0, safe)
	if spot == Vector2.INF:
		_search_at = sim.time + REFUGE_PAUSE
		return false
	_spot = spot
	_spot_low = true
	_spot_until = sim.time + AMBUSH_WAIT
	_foe = foe.id
	_wait_until = sim.time + AMBUSH_WAIT
	counts.ambush += 1
	return _settle(sim, brain, nav, pos)


## Vient-on de bondir d'une cachette ? On garde alors l'arme de mêlée.
func pouncing(sim: MatchSim) -> bool:
	return sim.time < _pounce_until


# --- Approcher --------------------------------------------------------------

## Par où aborder l'adversaire au corps à corps : en l'encerclant à plusieurs, par le dos s'il
## regarde ailleurs, en zigzag s'il tire. « target » si rien de cela ne convient.
func way_in(sim: MatchSim, nav: NavGrid, pos: Vector2, target: Vector2, gap: float, foe: Fighter,
		skill: float) -> Vector2:
	# Pas quand il est perché (caisses, étage) : seul le chemin direct passe par le pied.
	if not active or gap < CLOSE or foe.kind != "" \
			or foe.pos.y - sim.data.height_at(foe.pos.x, foe.pos.z) > PERCHED:
		return target
	var ruse := "surround"
	var spot := _place_around(sim, pos, target, foe)
	if spot == Vector2.INF:
		ruse = "flank"
		spot = _behind(sim, pos, target, gap, foe)
	if spot == Vector2.INF:
		ruse = "weave"
		spot = _zigzag(sim, pos, target, gap, foe, skill)
	if spot == Vector2.INF or not nav.straight_clear(pos, spot):
		return target
	counts[ruse] += 1
	return spot


## À plusieurs : le premier va droit, les autres se répartissent autour.
func _place_around(sim: MatchSim, pos: Vector2, target: Vector2, foe: Fighter) -> Vector2:
	if sim.team_size <= 1:
		return Vector2.INF
	var first: Fighter = null
	var rank := 0
	for mate in sim.members(_me.team):
		if mate == _me:
			if first == null and not sim.members(_me.team).any(func(m: Fighter) -> bool: return m.human and m.alive):
				return Vector2.INF
			continue
		if not mate.alive or _flat(mate.pos).distance_to(target) > SURROUND_REACH \
				or not (mate.human or _fights(mate.id, foe)):
			continue
		if first == null or mate.human:
			first = mate
		rank += int(mate.id < _me.id or mate.human)
	if first == null or rank == 0:
		return Vector2.INF
	var base := target.direction_to(_flat(first.pos))
	var turn := SURROUND[mini(rank, SURROUND.size() - 1)]
	# À deux, le second passe du côté où il est déjà.
	if rank == 1 and base.angle_to(target.direction_to(pos)) < 0.0:
		turn = -turn
	var spot := target + base.rotated(turn) * SURROUND_RADIUS
	return spot if pos.distance_to(spot) > SURROUND_THERE else Vector2.INF


func _fights(id: int, foe: Fighter) -> bool:
	for brain in _mates:
		if brain.f.id == id:
			return brain._enemy == foe
	return false


func _behind(sim: MatchSim, pos: Vector2, target: Vector2, gap: float, foe: Fighter) -> Vector2:
	if gap > FLANK_MAX:
		return Vector2.INF
	var off := _off_view(foe, pos)
	if off < UNSEEN or off > BACK or not _would(sim, "flank", foe.id):
		return Vector2.INF
	return target + Vector2(sin(foe.heading), cos(foe.heading)) * minf(BACK_STEP, gap)


func _zigzag(sim: MatchSim, pos: Vector2, target: Vector2, gap: float, foe: Fighter, skill: float) -> Vector2:
	if gap < WEAVE_MIN or gap > WEAVE_MAX or skill < WEAVE_SKILL or not _shooter(foe) \
			or _off_view(foe, pos) > WEAVE_VIEW:
		return Vector2.INF
	if sim.time >= _weave_until:
		_weave = -_weave
		_weave_until = sim.time + _rng.randf_range(WEAVE_HOLD.x, WEAVE_HOLD.y)
	return pos + pos.direction_to(target).rotated(_weave * WEAVE_ANGLE) * 6.0


# --- En équipe --------------------------------------------------------------

## Part de la distance qui compte pour choisir cet adversaire : celui d'un coéquipier passe
## devant, pour l'abattre ensemble.
func favours(other: Fighter) -> float:
	for brain in _mates:
		if brain._enemy == other:
			return FOCUS
	return 1.0


## Personne en vue, mais un coéquipier tout proche se bat : son adversaire, ou null.
func called(pos: Vector2) -> Fighter:
	for brain in _mates:
		var foe: Fighter = brain._enemy
		if foe != null and foe.alive and foe.kind == "" and brain.sees_foe() \
				and pos.distance_to(_flat(foe.pos)) < CALL_REACH:
			counts.called += 1
			return foe
	return null


## Le meneur bot laisse les siens le rejoindre avant d'attaquer. Vrai tant qu'il attend.
func wait_for_mates(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2, gap: float,
		foe: Fighter) -> bool:
	if _mates.is_empty() or brain.team.leader != null or gap < RALLY_FOE or foe.kind != "" \
			or sim.time - _me.last_hurt_time < ATTACKERS_SECONDS:
		return false
	var nearest := INF
	var at := Vector2.INF
	for mate in _mates:
		var there := _flat(mate.f.pos)
		if pos.distance_to(there) < nearest:
			nearest = pos.distance_to(there)
			at = there
	if nearest < RALLY_GAP or nearest > RALLY_LOST:
		return false
	if _rally_foe != foe.id:
		_rally_foe = foe.id
		_rally_until = sim.time + RALLY_WAIT
	if sim.time > _rally_until:
		return false
	return brain.walk_to(nav, pos, at, true)
