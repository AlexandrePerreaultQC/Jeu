extends RefCounted
## Où l'on voit un boss. Les nouvelles de sa place arrivent par à-coups : il va de l'une à l'autre d'un
## mouvement continu. Ses charges et ses bonds, que la partie fait d'un seul coup à l'impact, se voient
## du départ à l'arrivée : une charge part à l'impact, un bond retombe à l'impact. Calcul seul, sans
## nœud : boss_view.gd et dragon_view.gd appellent advance() puis placent le corps. Apparence seule.

const Spring := preload("res://src/view/spring.gd")

const SNAP := 6.0            ## m : plus loin d'un coup, il a disparu et reparu
const STEP := 0.9            ## m : d'une nouvelle à l'autre, plus loin que ça n'est pas un pas, à pied
const CATCH_UP := 7.0        ## il rattrape alors sa place en douceur (vivacité, spring.gd)
const LATE := 0.6            ## s : la nouvelle du déplacement d'une attaque arrive au plus aussi tard après l'impact
const EARLY := 0.3           ## … et au plus aussi tôt avant lui
const COAST := 0.15          ## s : une nouvelle manque, il continue sur son élan, au plus aussi longtemps
const CHARGE_SECONDS := 0.45 ## durée d'une charge à l'écran
## Bond : durée en l'air [de base, par mètre], au plus cette part de l'annonce ; hauteur : part de la
## distance, bornée (m).
const LEAP := {"seconds": [0.34, 0.026], "part": 0.7, "high": 0.28, "least": 1.0, "most": 4.5}
const HOP := {"seconds": 0.42, "high": 0.75} ## saut en arrière, après sa frappe
const REACH := 0.12          ## s : avant de toucher le sol, les jambes se tendent

var at := Vector3.ZERO       ## où on le voit, au sol
var high := 0.0              ## et de combien il est au-dessus (m)
var charging := false
var reaching := false        ## en l'air, il va toucher le sol
var landed := false          ## vrai une seule fois : il retombe
var vanished := Vector3.INF  ## une seule fois : par magie, il vient de disparaître de là
var length := 0.0            ## longueur de la charge en cours (m)
var part := 1.0              ## part faite de la charge ou du bond
var doing := ""              ## geste de l'attaque qui le fait charger, sauter ou disparaître
var step := STEP             ## … en vol, un dragon va plus loin d'une nouvelle à l'autre
var snap := SNAP

var _news: Array = []        ## [heure, place], les dernières nouvelles
var _clock := 0.0
var _off := [Vector2.ZERO, Vector2.ZERO, Vector2.ZERO] ## retard sur sa place, x, y, z (ressorts)
## Déplacements attendus, le plus ancien d'abord : effect (boss_catalog.gd), gesture, call (numéro de l'annonce),
## due (secondes avant l'impact), late (combien de temps encore on l'attend), windup (durée de l'annonce), goal (où
## retombe un bond, tant qu'il n'a pas décollé).
var _awaited: Array[Dictionary] = []
var _calls := 0              ## annonces entendues
var _call := 0               ## … celle qui le déplace
var _delay := 0.0
var _pinned := 0.0           ## retombé, il attend encore tant de secondes la nouvelle de sa place
var _hidden := Vector3.INF
var _from := Vector3.ZERO
var _to := Vector3.ZERO
var _flight := 0.0           ## durée du bond en cours
var _peak := 0.0


func start(place: Vector3) -> void:
	at = place
	_news = [[_clock, place]]


## Où il est vraiment, à la dernière nouvelle.
func place() -> Vector3:
	return _news[-1][1]


func flying() -> bool:
	return _flight > 0.0


## Une nouvelle de sa place.
func hear(place: Vector3) -> void:
	var gap := place.distance_to(self.place())
	if gap <= step:
		var seen := _between(_delay)
		_news.append([_clock, place])
		seen -= _between(_delay) # elle vient en retard : il rejoint son chemin en douceur
		for k in 3:
			_off[k].x += seen[k]
		return
	_news = [[_clock, place]]
	var told := _told()
	match told.get("effect", ""):
		"dash", "retreat":
			_take(told)
			_set_off(place, told.effect)
		"blink", "behind":
			_take(told)
			_hidden = at
			at = place
			_lag(Vector3.ZERO)
		_:
			if not flying():
				if gap > snap and _pinned <= 0.0:
					at = place
				_lag(at - place) # un grand pas (« lunge »), ou un bond tombé un peu à côté
	_pinned = 0.0


## Le déplacement que raconte cette nouvelle : le plus ancien de ceux qui ont déjà porté.
func _told() -> Dictionary:
	while not _awaited.is_empty() and float(_awaited[0].late) <= 0.0:
		_awaited.pop_front()
	if _awaited.is_empty() or float(_awaited[0].due) >= EARLY:
		return {}
	return _awaited.pop_front()


func _take(one: Dictionary) -> void:
	doing = one.gesture
	_call = one.call


## Une attaque annoncée le déplacera dans « seconds » ; goal : où il retombera, s'il bondit ; gesture : ce qu'il
## fait. La partie annonce souvent la suivante avant qu'on sache où la précédente l'a mené : on attend les deux.
func expect(effect: String, seconds: float, goal := Vector3.INF, gesture := "") -> void:
	_calls += 1
	_awaited = _awaited.filter(func(one: Dictionary) -> bool: return one.late > 0.0 and one.due < EARLY)
	if effect != "":
		_awaited.append({"effect": effect, "gesture": gesture, "call": _calls, "due": seconds, "late": seconds + LATE,
				"windup": seconds, "goal": goal if effect == "leap" else Vector3.INF})


## Vrai si l'attaque suivante est annoncée pendant qu'il charge ou saute encore.
func overtaken() -> bool:
	return _call < _calls


## Il meurt : plus aucune attaque ne le déplacera. En plein bond, il le finit et reste où il s'écrase ; en pleine
## charge, son élan le porte jusqu'à sa place.
func stop() -> void:
	_awaited.clear()
	if flying():
		_news = [[_clock, _to]]
	elif _pinned > 0.0:
		_news = [[_clock, at]]
	elif charging:
		charging = false
		var push := (_to - _from) * minf(1.0 / CHARGE_SECONDS, CATCH_UP * (1.0 - part))
		for k in 3:
			_off[k] = Vector2(at[k] - _to[k], push[k])
	_pinned = 0.0


## Un décalage de départ, qu'il rattrapera (il se lève à côté de sa place).
func shift(by: Vector3) -> void:
	_lag(by)


func advance(delta: float, delay: float) -> void:
	_clock += delta
	_delay = delay
	for one in _awaited:
		one.due -= delta
		one.late -= delta
	landed = false
	vanished = _hidden
	_hidden = Vector3.INF
	if charging or flying():
		_travel(delta)
		return
	for one in _awaited:
		if not one.goal.is_finite():
			continue
		var far := at.distance_to(one.goal)
		if one.due <= minf(float(LEAP.seconds[0]) + float(LEAP.seconds[1]) * far, float(LEAP.part) * one.windup):
			_take(one) # l'élan est pris : il décolle pour retomber à l'instant de l'impact
			_take_off(one.goal, maxf(one.due, 0.05), clampf(far * float(LEAP.high), LEAP.least, LEAP.most))
			one.goal = Vector3.INF
			_travel(0.0)
			return
	if _pinned > 0.0:
		_pinned -= delta
		if _pinned > 0.0:
			return
		_lag(at - place()) # la nouvelle n'est pas venue : il revient
	for k in 3:
		_off[k] = Spring.pull(_off[k], 0.0, CATCH_UP, 0.0, delta)
	at = _between(delay) + Vector3(_off[0].x, _off[1].x, _off[2].x)


## La place entre deux nouvelles, « delay » secondes en arrière ; après la dernière, il continue un peu sur son élan.
func _between(delay: float) -> Vector3:
	var t := _clock - delay
	while _news.size() > 2 and float(_news[1][0]) <= t:
		_news.pop_front()
	var a: Array = _news[0]
	var b: Array = _news[mini(1, _news.size() - 1)]
	var span := float(b[0]) - float(a[0])
	if span < 0.0001:
		return b[1]
	return (a[1] as Vector3).lerp(b[1], clampf((t - float(a[0])) / span, 0.0, 1.0 + COAST / maxf(span, COAST)))


func _lag(by: Vector3) -> void:
	for k in 3:
		_off[k] = Vector2(by[k], 0.0)


func _set_off(place: Vector3, effect: String) -> void:
	_lag(Vector3.ZERO)
	if effect == "retreat":
		_take_off(place, float(HOP.seconds), float(HOP.high))
		return
	charging = true
	part = 0.0
	_from = at
	_to = place
	length = _from.distance_to(_to)


func _take_off(place: Vector3, seconds: float, peak: float) -> void:
	_from = at
	_to = place
	_flight = seconds
	_peak = peak
	part = 0.0


func _travel(delta: float) -> void:
	part = minf(part + delta / (CHARGE_SECONDS if charging else _flight), 1.0)
	at = _from.lerp(_to, part)
	high = 0.0 if charging else 4.0 * _peak * part * (1.0 - part)
	reaching = not charging and (1.0 - part) * _flight < REACH
	if part < 1.0:
		return
	if charging:
		charging = false
		return
	_flight = 0.0
	landed = true
	reaching = false
	if place().distance_to(at) > step: # le serveur ne l'a pas encore dit
		_pinned = LATE
	else:
		_lag(at - place())
