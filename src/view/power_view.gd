extends Node3D
## Ce qu'on voit des pouvoirs. Cette vue écoute le client et confie chaque chose à la sienne
## (src/view/powers/) : les autels, ce que porte chaque combattant, les boules de feu, les
## éclats brefs. L'apparence est dans src/powers/power_looks.gd, les règles dans
## src/powers/power_rules.gd.

const IslandData := preload("res://src/world/island_data.gd")
const PowerRules := preload("res://src/powers/power_rules.gd")
const Looks := preload("res://src/powers/power_looks.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const AltarView := preload("res://src/view/powers/altar_view.gd")
const BearerView := preload("res://src/view/powers/bearer_view.gd")
const BurstView := preload("res://src/view/powers/burst_view.gd")
const FireView := preload("res://src/view/powers/fire_view.gd")
const Ghosts := preload("res://src/view/powers/ghosts.gd")

const JUMP := "leap"       ## le saut de tous : power_used l'annonce sous ce nom, sans qu'on le porte
const NEAR := 70.0         ## au-delà, ni lueurs, ni silhouettes, ni ailes, ni sauts
const FIRE_LATE := 0.5     ## la fin d'un vol ne nous a pas été dite : on l'éteint
const FLIGHT_MAX := 4.0    ## secondes : un bond jamais retombé est oublié
const ALOFT := 0.4         ## en l'air quand rien n'est à moins de ça sous les pieds (m)
const TOUCH := 0.02        ## il touche le sol (m)
const SETTLED := 1.0       ## près du sol, qui ne se rapproche plus (m/s) : posé, même s'il flotte sur un relief anguleux
const CLEAR := 0.3         ## secondes : en prenant son élan, il frôle un créneau ou une clôture sans s'y poser
const FLOORS := 1          ## couche de collision de l'île (island_view.gd) : relief, planchers, ponts, remparts
const SEA := -0.5          ## les pieds plus bas que ça (m) : il est tombé à la mer
const HEART := 0.95        ## la poitrine de qui prie, un genou en terre (m)
const PRAYER_DRIFT := 0.08 ## écart avec le serveur, en part de prière, avant de s'y recaler

## Une boule de feu a éclaté à « distance » mètres de moi : à la vue de secouer l'image.
signal shaken(distance: float)

var body_of := Callable()  ## numéro -> son corps (body_rig.gd) ou null ; facultatif
var ground := Callable()   ## (x, z) -> hauteur du sol

var _client: MatchClient
var _player: Node3D
var _altars: Array[AltarView] = []
var _prayers := {}         ## numéro -> {altar, share} : qui prie, et où il en est
var _bearers := {}         ## numéro -> BearerView
var _dashes := {}          ## numéro -> {left, dir, next (m avant la prochaine silhouette), last}
## Bonds en cours, numéro -> {key, left, air (secondes depuis qu'il a quitté le sol), gap (_gap, à
## l'image d'avant), foot (son dernier appui), again (il a déjà ressauté : l'annonce devance le corps)}
var _flights := {}
var _balls := {}           ## numéro du tir -> {view, left}
var _fires: Array[FireView] = [] ## vols finis, dont les braises restent
var _bursts: Array[BurstView] = []
var _ghosts := Ghosts.new()


func setup(data: IslandData, client: MatchClient, player: Node3D) -> void:
	_client = client
	_player = player
	if not ground.is_valid():
		ground = data.surface_at
	add_child(_ghosts)
	for spot in AltarView.standing(data):
		var altar := AltarView.new()
		add_child(altar)
		altar.setup(spot.power, spot.pos, ground)
		_altars.append(altar)
	client.fighter_dashed.connect(_on_dashed)
	client.power_used.connect(_on_used)
	client.power_gained.connect(_on_gained)
	client.fireball_fired.connect(_on_fireball)
	client.fireball_ended.connect(_on_blast)
	player.action_requested.connect(_on_action)


## Mon Dash et mon saut partent sans attendre le serveur : ce qu'on en voit aussi.
func _on_action(action: String, value: int) -> void:
	if action == "jump":
		_leap(_client.my_id, JUMP)
	elif action == "roll" and _client.me.get("power", "") == "dash" \
			and _client.me.get("stamina", 0.0) >= PowerRules.POWERS.dash.cost:
		_dash(_client.my_id, Vector3.FORWARD.rotated(Vector3.UP, deg_to_rad(value)))


func _on_dashed(id: int, dir: Vector3) -> void:
	if id != _client.my_id:
		_dash(id, dir)


func _on_used(id: int, key: String) -> void:
	if key == JUMP and id == _client.my_id: # le mien est parti avec mon geste
		return
	var look: Dictionary = Looks.LOOKS.get(key, {})
	if look.has("lands"):
		_leap(id, key)
		return
	var place := _place(id)
	if look.has("start") and not place.is_empty():
		_burst(look.start, key, place.at)
		_glaze(id, key)


## Quelqu'un va quitter le sol : on suit le corps qu'on voit, un peu en retard sur l'annonce, jusqu'à
## sa retombée. Tout le monde saute sans cesse : de loin, on n'en dessine rien.
func _leap(id: int, key: String) -> void:
	var place := _place(id)
	if place.is_empty() or not place.near:
		return
	if id != _client.my_id and _flights.has(id) and _flights[id].air > 0.0:
		_flights[id].again = true
		return
	_flights[id] = {"key": key, "left": FLIGHT_MAX, "air": 0.0, "gap": INF, "foot": place.at, "again": false}


func _on_gained(id: int, key: String) -> void:
	var place := _place(id)
	if not place.is_empty():
		_burst("gain", key, place.at)
		_glaze(id, key, 1.0)


## Les autels, et la lueur qui fait leur tour pendant qu'on y prie. praying : numéro -> où en
## est sa prière, ou -1 si on ne le sait pas.
func _show_altars(praying: Dictionary, delta: float) -> void:
	for id: int in _prayers.keys():
		if not praying.has(id):
			_prayers.erase(id)
	for id: int in praying:
		var place := _place(id)
		if place.is_empty():
			continue
		if not _prayers.has(id):
			_prayers[id] = {"altar": _nearest_altar(place.at), "share": maxf(praying[id], 0.0)}
		var prayer: Dictionary = _prayers[id]
		# Elle avance à son heure entre deux nouvelles du serveur, qui la corrige au besoin.
		prayer.share = minf(prayer.share + delta / float(PowerRules.ALTAR.channel), 1.0)
		if praying[id] >= 0.0 and absf(prayer.share - praying[id]) > PRAYER_DRIFT:
			prayer.share = praying[id]
		if prayer.altar >= 0:
			_altars[prayer.altar].pray(prayer.share, place.at + Vector3.UP * HEART)
	var camera := get_viewport().get_camera_3d()
	var from: Vector3 = camera.global_position if camera != null else _player.global_position
	var resting: int = _client.me.get("altars", 0)
	for k in _altars.size():
		if _altars[k].advance(delta, resting & (1 << k) == 0, from):
			_burst("wake", _altars[k].key, _altars[k].position)


## L'autel où prie quelqu'un, ou -1.
func _nearest_altar(at: Vector3) -> int:
	var best := -1
	var closest := float(PowerRules.ALTAR.reach) + 1.0
	for k in _altars.size():
		var gap := Vector2(at.x - _altars[k].position.x, at.z - _altars[k].position.z).length()
		if gap < closest:
			closest = gap
			best = k
	return best


func _on_fireball(shot: int, from: Vector3, dir: Vector3) -> void:
	var stats: Dictionary = PowerRules.POWERS.fire
	var view := FireView.new()
	add_child(view)
	view.fly(from, dir, stats.speed)
	_balls[shot] = {"view": view, "left": float(stats.range) / float(stats.speed) + FIRE_LATE}


func _on_blast(shot: int, at: Vector3) -> void:
	if _balls.has(shot):
		_balls[shot].view.end(at)
		_fires.append(_balls[shot].view)
		_balls.erase(shot)
	_burst("blast", "fire", at)
	shaken.emit(_player.global_position.distance_to(at))


## Où est un combattant : {at (ses pieds, dans le monde), rig, near} ; {} s'il n'est pas là.
func _place(id: int) -> Dictionary:
	var rig: Node3D = body_of.call(id) if body_of.is_valid() else null
	var at := Vector3.ZERO
	if id == _client.my_id:
		if not _client.me.get("alive", false):
			return {}
		at = _player.get_global_transform_interpolated().origin
	elif not _client.fighters.has(id):
		return {}
	else:
		# Le corps glisse entre deux nouvelles du serveur : les effets le suivent, lui.
		at = rig.get_parent_node_3d().global_position if rig != null else _client.fighters[id].pos
	var camera := get_viewport().get_camera_3d()
	return {"at": at, "rig": rig, "near": camera == null or camera.global_position.distance_to(at) < NEAR}


func _burst(kind: String, key: String, at: Vector3) -> void:
	var burst := BurstView.new()
	add_child(burst)
	burst.pop(kind, key, at, ground)
	_bursts.append(burst)


func _glaze(id: int, key: String, seconds := 0.0) -> void:
	var lasts := seconds if seconds > 0.0 else float(Looks.LOOKS[key].get("glaze", 0.0))
	var place := _place(id)
	if lasts > 0.0 and not place.is_empty() and place.near and place.rig != null:
		_ghosts.glaze(place.rig, key, lasts)


func _dash(id: int, dir: Vector3) -> void:
	var place := _place(id)
	var flat := Vector3(dir.x, 0, dir.z)
	if place.is_empty() or flat.length_squared() < 0.0001:
		return
	_dashes[id] = {"left": PowerRules.POWERS.dash.seconds, "dir": flat.normalized(), "next": 0.0, "last": place.at}
	_burst(Looks.LOOKS.dash.start, "dash", place.at)
	_glaze(id, "dash")


func _process(delta: float) -> void:
	if _client == null or not is_instance_valid(_player) or not _player.is_inside_tree():
		return
	_ghosts.advance(delta)
	var here := {}
	var praying := {} # numéro -> sa part de prière, ou -1 si on ne la connaît pas
	if _client.me.get("alive", false):
		here[_client.my_id] = _state(_client.me.get("power", ""),
				float(_client.me.get("sprint_left", 0.0)) > 0.0, float(_client.me.get("cast_left", 0.0)) > 0.0)
		var left: float = _client.me.get("channel", -1.0)
		if left >= 0.0:
			praying[_client.my_id] = 1.0 - left / float(PowerRules.ALTAR.channel)
	for id: int in _client.fighters:
		if id != _client.my_id:
			var info: Dictionary = _client.fighters[id]
			here[id] = _state(info.get("power", ""), info.get("sprint", false), info.get("cast", false))
			if info.get("channel", false):
				praying[id] = -1.0
	_show_altars(praying, delta)
	for id: int in here:
		_show_fighter(id, here[id], delta)
	_forget(here)
	_move_fires(delta)
	var kept: Array[BurstView] = []
	for burst in _bursts:
		if burst.advance(delta):
			kept.append(burst)
		else:
			burst.queue_free()
	_bursts = kept


## Les morts et ceux qu'on ne voit plus : leurs lueurs partent, leur élan est oublié.
func _forget(here: Dictionary) -> void:
	for list: Dictionary in [_bearers, _dashes, _flights]:
		for id: int in list.keys():
			if not here.has(id):
				if list[id] is Node:
					list[id].queue_free()
				list.erase(id)


## Ce que montre un combattant : le pouvoir qu'il porte, ceux dont il court l'élan, l'incantation.
func _state(key: String, sprint: bool, cast: bool) -> Dictionary:
	return {"key": key, "runs": ["sprint"] if sprint else [], "cast": cast}


func _show_fighter(id: int, state: Dictionary, delta: float) -> void:
	if _dashes.has(id):
		state.runs.append("dash")
	if _flights.has(id) and _flights[id].air > 0.0 \
			and _flights[id].air <= float(Looks.LOOKS[_flights[id].key].wake.get("lasts", FLIGHT_MAX)):
		state.runs.append(_flights[id].key)
	var bare: bool = state.key == "" and state.runs.is_empty() and not state.cast
	if bare and not _bearers.has(id) and not _flights.has(id):
		return
	var place := _place(id)
	if place.is_empty():
		return
	if _dashes.has(id):
		_follow_dash(id, place, delta)
	if _flights.has(id): # jusqu'au sol, même quand il n'y a plus rien à montrer sur lui
		_follow_flight(id, place, delta)
	if not _bearers.has(id):
		if bare:
			return
		_bearers[id] = BearerView.new()
		add_child(_bearers[id])
	_bearers[id].show_state(state, place.at, place.rig, place.near, delta)
	if _bearers[id].idle():
		_bearers[id].queue_free()
		_bearers.erase(id)


## Une silhouette tous les « every » mètres, puis les pieds freinent.
func _follow_dash(id: int, place: Dictionary, delta: float) -> void:
	var dash: Dictionary = _dashes[id]
	dash.next -= (place.at as Vector3).distance_to(dash.last)
	dash.last = place.at
	if dash.next <= 0.0 and place.near:
		dash.next = Looks.LOOKS.dash.ghosts.every
		_ghosts.drop(place.at, dash.dir, "dash")
	dash.left -= delta
	if dash.left <= 0.0:
		_dashes.erase(id)
		_burst(Looks.LOOKS.dash.stop, "dash", place.at)


## Il quitte le sol, puis le retouche : de la poussière à son dernier appui, puis à la retombée, sauf
## dans la mer.
func _follow_flight(id: int, place: Dictionary, delta: float) -> void:
	var flight: Dictionary = _flights[id]
	var look: Dictionary = Looks.LOOKS[flight.key]
	var gap := _gap(id, place.at)
	var landed: bool = gap <= TOUCH or (gap < INF and (flight.again or absf(flight.gap - gap) < SETTLED * delta))
	flight.gap = gap
	var drowned: bool = place.at.y < SEA
	var over: bool = flight.air > CLEAR and (landed or drowned)
	if over and not drowned and place.near:
		_burst(look.lands, flight.key, place.at + Vector3.DOWN * gap)
	if flight.air > 0.0:
		flight.air += delta
	elif gap < INF:
		flight.foot = place.at + Vector3.DOWN * gap
	else:
		flight.air = delta
		_burst(look.start, flight.key, flight.foot)
	flight.left -= delta
	if over or flight.left <= 0.0:
		_flights.erase(id)
		if over and flight.again:
			_leap(id, flight.key)


## Combien de mètres le séparent du sol ; INF au-delà de ALOFT. Moi, je sais si je le touche. Pour un
## autre, un rayon cherche sous ses pieds : l'herbe, mais aussi un rempart, un pont ou un plancher.
func _gap(id: int, at: Vector3) -> float:
	if id == _client.my_id and _player.has_method("is_on_floor"):
		return 0.0 if _player.is_on_floor() else INF
	var ray := PhysicsRayQueryParameters3D.create(at + Vector3.UP * ALOFT, at + Vector3.DOWN * ALOFT, FLOORS)
	var hit := get_world_3d().direct_space_state.intersect_ray(ray)
	return INF if hit.is_empty() else at.y - (hit.position as Vector3).y


func _move_fires(delta: float) -> void:
	for shot: int in _balls.keys():
		var ball: Dictionary = _balls[shot]
		ball.left -= delta
		ball.view.advance(delta)
		if ball.left <= 0.0:
			ball.view.end()
			_fires.append(ball.view)
			_balls.erase(shot)
	var kept: Array[FireView] = []
	for fire in _fires:
		if fire.advance(delta):
			kept.append(fire)
		else:
			fire.queue_free()
	_fires = kept
