extends RefCounted
## Les pas d'une créature à quatre ou huit pattes : les unes portent pendant que les autres avancent. Un
## pied posé ne glisse pas, même quand elle tourne ; à l'arrêt, une patte mal placée se replace, une autre
## bouge au hasard, et parfois les pattes avant tâtent le sol. Aucun nœud : la vue (cave_beast_view.gd,
## SPIDER ; dragon_motion.gd, STEPS) appelle advance(), puis lit « feet ». Repère de la bête : -Z devant,
## sol à y = 0, en mètres avant « size ». Les pattes vont par paires, de l'avant vers l'arrière.

const Limbs := preload("res://src/view/limbs.gd")

const FOLLOW := 12.0 ## 1/s : la vitesse des pieds rejoint celle du corps

var feet: Array[Vector3] = [] ## où est chaque pied
var turned: Array[float] = [] ## … et de combien il est tourné, vu du corps (rad, + vers la gauche)
var phase := 0.0              ## tours de pattes
var moving := 0.0             ## 0 à l'arrêt, 1 en marche
var pace := 0.0               ## 0 au pas, 1 en pleine course

var _how: Dictionary
var _homes: Array[Vector3] = [] ## où chaque pied se pose, au repos
var _wide := 1.0
var _flow := Vector3.ZERO       ## vitesse du sol sous elle (m/s)
var _turn := 0.0
var _going := false
var _from: Array[Vector3] = []  ## d'où chaque pied s'est levé
var _from_turn: Array[float] = []
var _air: Array[float] = []     ## en marche : temps du pas où il s'est levé ; à l'arrêt : part du pas ; -1 posé
var _loose: Array[Vector3] = [] ## écart au hasard de chaque appui
var _next := 1.0                ## secondes avant le prochain petit geste
var _taps := 0
var _rng := RandomNumberGenerator.new()


## homes : place de chaque pied ; seed_value : pour que toutes ne bougent pas ensemble. how :
##   duty     part d'un tour de pattes passée au sol ; stride : chemin du pied pendant ce temps [au pas, en
##            pleine course (« fast », m/s)] ; lift : hauteur du pied levé ; gather : pattes ramassées en course
##   beats    quand chaque pied se pose, en part du tour ; ou ripple : retard d'une paire sur la suivante, en vague
##   going    elle marche dès que ses pieds vont à cette vitesse, et s'arrête sous la seconde (m/s)
##   crowd    à l'arrêt, pattes en l'air en même temps, au plus
##   restep   à l'arrêt : un pied à plus de « off » de sa place, ou tourné de plus de « twist » (rad), fait un pas
##            de « seconds » ; stray : écart au hasard ; every : secondes entre deux petits gestes, au moins et au plus
##   tap      elle tâte le sol devant elle : à quel point souvent (share), combien de fois, à quel rythme
func start(how: Dictionary, homes: Array[Vector3], seed_value: float) -> void:
	_how = how
	_homes = homes
	_rng.seed = int(seed_value * 7919.0) + 29
	phase = _rng.randf()
	_wide = 0.0
	for home in homes:
		_wide += Vector2(home.x, home.z).length() / homes.size()
		_loose.append(_stray())
		feet.append(home + _loose[-1])
		turned.append(0.0)
		_from.append(home)
		_from_turn.append(0.0)
		_air.append(-1.0)


## gone : chemin fait depuis la dernière fois, dans son repère ; turn : rad/s, + vers la gauche.
func advance(delta: float, gone: Vector3, turn: float) -> void:
	var share := 1.0 - exp(-delta * FOLLOW)
	_flow = _flow.lerp(Vector3(-gone.x, 0, -gone.z) / delta, share)
	_turn = lerpf(_turn, turn, share)
	var drive := maxf(_flow.length(), absf(_turn) * _wide)
	var going := drive > float(_how.going[1 if _going else 0])
	moving = lerpf(moving, 1.0 if going else 0.0, share)
	pace = clampf(drive / float(_how.fast), 0.0, 1.0)
	if going != _going: # les pieds en l'air repartent d'où ils sont
		_going = going
		for k in _homes.size():
			_lift(k)
			if _air[k] >= 0.0:
				_air[k] = 0.0
	for k in _homes.size(): # un pied posé reste où il est, pendant que le corps avance et tourne
		if _air[k] < 0.0:
			feet[k] = feet[k].rotated(Vector3.UP, -turn * delta) - Vector3(gone.x, 0, gone.z)
			turned[k] -= turn * delta
	if going:
		_go(delta, drive)
	else:
		_stay(delta)


## Vrai si ce pied est en l'air.
func lifted(k: int) -> bool:
	return _air[k] >= 0.0


## Quand ce pied se pose, en part du tour.
func beat(k: int) -> float:
	if _how.has("beats"):
		return _how.beats[k]
	@warning_ignore("integer_division")
	var row := k / 2
	return -0.5 * ((row + k) % 2) - float(_how.ripple) * row


## Ce membre fait autre chose que marcher : il se reposera à sa place.
func carry(k: int) -> void:
	feet[k] = _homes[k] + _loose[k]
	turned[k] = 0.0
	_air[k] = -1.0


func _lift(k: int) -> void:
	_from[k] = feet[k]
	_from_turn[k] = turned[k]


func _go(delta: float, drive: float) -> void:
	var duty := float(_how.duty)
	var turns := drive * duty / lerpf(_how.stride[0], _how.stride[1], pace)
	phase = fposmod(phase + delta * turns, 1.0)
	var ahead := _turn * duty / turns * 0.5 # il se pose déjà un peu tourné du côté où elle va
	for k in _homes.size():
		var home := _homes[k]
		home.z *= 1.0 - float(_how.gather) * pace
		var drift := _flow + Vector3(-_turn * home.z, 0, _turn * home.x)
		var aim := home - drift * duty / turns * 0.5
		var at := fposmod(phase - beat(k), 1.0)
		if at < duty:
			if _air[k] < 0.0:
				continue
			var spot := aim + drift * (at / turns)
			var hurry := 1.0 - exp(-delta * 30.0)
			feet[k] = feet[k].lerp(spot, hurry if at < duty * 0.5 else 1.0) # pris de court, il se hâte
			turned[k] = lerpf(turned[k], ahead, hurry)
			if feet[k].distance_to(spot) < 0.04 + drift.length() * delta:
				feet[k] = spot
				_air[k] = -1.0
			continue
		var t := (at - duty) / (1.0 - duty)
		if _air[k] < 0.0 or t < _air[k]:
			_air[k] = t
			_lift(k)
		var s := clampf((t - _air[k]) / maxf(1.0 - _air[k], 0.05), 0.0, 1.0)
		feet[k] = Limbs.swing(_from[k], aim, drift * ((1.0 - duty) / turns) * 0.3, s)
		feet[k].y = _from[k].y * (1.0 - s) + float(_how.lift) * sin(PI * pow(s, 0.8))
		turned[k] = lerpf(_from_turn[k], ahead, smoothstep(0.0, 1.0, s))


func _stay(delta: float) -> void:
	_next -= delta
	if _next <= 0.0:
		_fidget()
	for k in _homes.size():
		var want := _homes[k] + _loose[k]
		var step: Dictionary = _how.restep
		if _air[k] < 0.0:
			var off := Vector2(feet[k].x - want.x, feet[k].z - want.z).length() > float(step.off)
			if (off or absf(turned[k]) > float(step.get("twist", INF))) and _may_step(k):
				_air[k] = 0.0
				_lift(k)
			continue
		_air[k] = minf(_air[k] + delta / float(step.seconds), 1.0)
		var s := _air[k]
		var high := float(_how.tap.lift if _taps > 0 and k < 2 else step.lift)
		feet[k] = _from[k].lerp(want, smoothstep(0.0, 1.0, s))
		feet[k].y = _from[k].y * (1.0 - s) + high * sin(PI * s)
		turned[k] = _from_turn[k] * (1.0 - smoothstep(0.0, 1.0, s))
		if s >= 1.0:
			_air[k] = -1.0


## Un petit geste : une patte change d'appui, ou les deux de devant tâtent le sol à tour de rôle.
func _fidget() -> void:
	var tap: Dictionary = _how.get("tap", {})
	if _taps == 0 and _rng.randf() < float(tap.get("share", 0.0)):
		_taps = _rng.randi_range(tap.count[0], tap.count[1])
	elif _taps == 0:
		var k := _rng.randi_range(0, _homes.size() - 1)
		_loose[k] = _stray()
		_next = _rng.randf_range(_how.restep.every[0], _how.restep.every[1])
		return
	_taps -= 1
	_next = 1.0 / float(tap.rate)
	_loose[_taps % 2] = _stray() + (Vector3(0, 0, -float(tap.reach) * _rng.randf_range(0.6, 1.4)) if _taps > 1 else Vector3.ZERO)


func _stray() -> Vector3:
	return Vector3(_rng.randf_range(-1.0, 1.0), 0, _rng.randf_range(-1.0, 1.0)) * float(_how.restep.stray)


## Ses voisines portent, et assez d'autres.
func _may_step(k: int) -> bool:
	var up := 0
	for j in _homes.size():
		if _air[j] < 0.0:
			continue
		up += 1
		if j == k - 2 or j == k + 2 or j == k + 1 - 2 * (k % 2):
			return false
	return up < int(_how.crowd)
