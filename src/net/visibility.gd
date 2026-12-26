extends RefCounted
## Quels adversaires un joueur a le droit de recevoir, pour qu'un jeu trafiqué ne voie pas à
## travers les murs. Toujours envoyés : alliés et proches (on les entend). Plus loin : ceux
## qu'un trait sans relief ni mur peut joindre, avec de la marge (caméra, pas de côté), puis
## encore un moment après les avoir perdus. Arbres, rochers et buissons ne cachent pas ici.
##
## Interface : clear, observe (les événements d'un tic), sees, passes_near.

const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const IslandData := preload("res://src/world/island_data.gd")

const ALWAYS := 45.0          ## m : toujours envoyé (des pas s'entendent à 34 m)
const ALWAYS_MOUNTED := 65.0  ## un cavalier : le galop s'entend à 60 m
const ALWAYS_CROUCHED := 15.0 ## accroupi et silencieux : on ne l'entend qu'à 3 m
const NOISE_REACH := 45.0     ## qui vient de frapper, tirer ou rouler s'entend aussi loin
const NOISE_SECONDS := 2.0
const KEEP_SECONDS := 1.5     ## encore envoyé après la dernière vue
const RECHECK_SECONDS := 0.7  ## un adversaire en vue n'est rejugé qu'à ce rythme
const HIDDEN_RECHECK := 0.3   ## un caché : délai au plus avant de le voir apparaître
const FAR := 120.0            ## au-delà : rejugé deux fois moins souvent, sans les pas de côté
## Traits contre les murs par tic, au plus (environ 50 µs chacun). Au-delà, les jugements
## attendent le tic suivant, les plus en retard d'abord ; une paire jamais jugée, ou en retard
## de plus de MAX_LATE, est envoyée.
const RAY_BUDGET := 150
const MAX_LATE := 0.5         ## s de retard sur son jugement : la paire est envoyée d'office
const ASK_SECONDS := 0.5      ## une paire en attente que plus personne ne demande est oubliée
const RELIEF_STEP := 4.0      ## pas du tri rapide sur le relief
const EYE := 1.9              ## hauteur de l'œil au-dessus des pieds
const HIGH_EYE := Rules.ONLINE_CAMERA_CEILING ## la caméra, derrière et au-dessus
const PEEK := 3.0             ## l'observateur fait un pas de côté ou tourne sa caméra
const ARROW_NEAR := 10.0      ## une flèche qui passe aussi près se voit, d'où qu'elle vienne
const ARROW_SECONDS := 3.0    ## durée de vol examinée
const ARROW_STEP := 0.2
## Ce qui fait du bruit : événement -> champs qui nomment ses auteurs.
const NOISES := {"attack": ["id"], "release": ["id"], "roll": ["id"], "hurt": ["id"],
		"blocked": ["id", "by"], "arrow": ["by"], "picked": ["id"], "opened": ["id"],
		"power_use": ["id"], "fireball": ["id"]}

var _noisy := {} ## numéro -> instant jusqu'auquel on l'entend
## Proche ou entendu : un état par sens, « qui regarde » puis « qui est vu » ; clé ->
## dernier instant. Ce que l'un entend de l'autre ne dit rien du sens inverse.
var _heard := {}
## Les traits de vue servent dans les deux sens (le jugement est symétrique) : clé ->
## [dernier instant en vue, prochain jugement, déjà jugée].
var _pairs := {}
## Jugements refusés faute de budget : clé -> [paire, œil, autre, pas de côté, demandé à].
var _waiting := {}
var budget := RAY_BUDGET ## traits par tic (les tests le réduisent)
var _rays := RAY_BUDGET


func clear() -> void:
	_noisy.clear()
	_heard.clear()
	_pairs.clear()
	_waiting.clear()
	_rays = RAY_BUDGET


## À appeler une fois par tic, avant les instantanés : le budget repart, et les jugements
## en attente passent les premiers, du plus en retard au moins en retard.
func observe(sim: RefCounted) -> void:
	_rays = budget
	for e: Dictionary in sim.events:
		for field: String in NOISES.get(e.t, []):
			_noisy[e.get(field, 0)] = sim.time + NOISE_SECONDS
	var keys := _waiting.keys()
	keys.sort_custom(func(x: int, y: int) -> bool:
		return _waiting[x][0][1] < _waiting[y][0][1])
	for key: int in keys:
		var w: Array = _waiting[key]
		if sim.time - w[4] > ASK_SECONDS:
			_waiting.erase(key)
		elif _rays > 0:
			_judge(sim, w[0], w[1], w[2], w[3])
			_waiting.erase(key)


## « eye » : le corps depuis lequel le joueur regarde (lui, ou celui qu'il suit).
func sees(sim: RefCounted, eye: Fighter, other: Fighter) -> bool:
	var dx := other.pos.x - eye.pos.x
	var dz := other.pos.z - eye.pos.z
	var far := dx * dx + dz * dz
	if far > Rules.SEE_FIGHTERS * Rules.SEE_FIGHTERS:
		return false
	var near := ALWAYS
	if other.mount != null:
		near = ALWAYS_MOUNTED
	elif other.crouched:
		near = ALWAYS_CROUCHED
	var heard := NOISE_REACH if float(_noisy.get(other.id, -1.0)) > sim.time else 0.0
	if other.tune >= 0:
		heard = maxf(heard, Rules.MUSIC_RANGE)
	near = maxf(near, heard)
	var way := eye.id * 4096 + other.id
	if far <= near * near:
		_heard[way] = sim.time
		return true
	var key := mini(eye.id, other.id) * 4096 + maxi(eye.id, other.id)
	var found: Variant = _pairs.get(key)
	if found == null:
		found = [-INF, -INF, false]
		_pairs[key] = found
	var pair: Array = found
	if sim.time >= pair[1]:
		if _rays > 0:
			_judge(sim, pair, eye, other, far <= FAR * FAR)
			_waiting.erase(key)
		else:
			# Une paire jamais jugée prend rang maintenant.
			if pair[1] == -INF:
				pair[1] = sim.time
			_waiting[key] = [pair, eye, other, far <= FAR * FAR, sim.time]
			if not pair[2] or sim.time - pair[1] > MAX_LATE:
				return true
	return sim.time - maxf(pair[0], float(_heard.get(way, -INF))) < KEEP_SECONDS


func _judge(sim: RefCounted, pair: Array, a: Fighter, b: Fighter, sides: bool) -> void:
	pair[2] = true
	if _in_view(sim, a, b, sides):
		pair[0] = sim.time
		pair[1] = sim.time + RECHECK_SECONDS
	else:
		pair[1] = sim.time + HIDDEN_RECHECK * (1.0 if sides else 2.0)


## Le relief d'abord (de caméra à caméra : s'il barre ce trait, il barre tous les autres),
## puis les murs, du trait le plus probable au moins probable.
func _in_view(sim: RefCounted, a: Fighter, b: Fighter, sides: bool) -> bool:
	var feet_a := a.pos + Vector3.UP * a.lift
	var feet_b := b.pos + Vector3.UP * b.lift
	var up := Vector3.UP
	if not _relief_clear(sim.data, feet_a + up * HIGH_EYE, feet_b + up * HIGH_EYE):
		return false
	var ground: RefCounted = sim.ground
	var eye_a := feet_a + up * EYE
	var eye_b := feet_b + up * EYE
	if _clear_line(ground, eye_a, eye_b) or _clear_line(ground, feet_a + up * HIGH_EYE, eye_b) \
			or _clear_line(ground, eye_a, feet_b + up * HIGH_EYE):
		return true
	if not sides:
		return false
	var side := Vector3(feet_b.z - feet_a.z, 0.0, feet_a.x - feet_b.x).normalized()
	for way: float in [PEEK, -PEEK]:
		if _clear_line(ground, eye_a + side * way, eye_b) \
				or _clear_line(ground, eye_a, eye_b + side * way):
			return true
	return false


func _clear_line(ground: RefCounted, a: Vector3, b: Vector3) -> bool:
	_rays -= 1
	return ground.line_clear(a, b)


static func _relief_clear(data: IslandData, a: Vector3, b: Vector3) -> bool:
	var steps := ceili(a.distance_to(b) / RELIEF_STEP)
	for k in range(1, steps):
		var p := a.lerp(b, float(k) / steps)
		if data.height_at(p.x, p.z) > p.y:
			return false
	return true


## La trajectoire (événement « arrow ») passe-t-elle près de ce point ?
static func passes_near(arrow: Dictionary, pos: Vector3) -> bool:
	var at := Vector2(pos.x, pos.z)
	var last := Vector2(arrow.from.x, arrow.from.z)
	var t := ARROW_STEP
	while t <= ARROW_SECONDS:
		var p := Rules.arrow_point(arrow.from, arrow.dir, arrow.speed, t)
		var next := Vector2(p.x, p.z)
		if Geometry2D.get_closest_point_to_segment(at, last, next).distance_to(at) <= ARROW_NEAR:
			return true
		last = next
		t += ARROW_STEP
	return false
