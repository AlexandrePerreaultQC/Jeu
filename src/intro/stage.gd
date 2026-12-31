extends Node3D
## Le plateau de la vidéo d'intro : l'île, la caméra et les acteurs d'un plan (film.gd).
## Aucune partie derrière : les vues du jeu sont posées et animées à la main.

const Film := preload("res://src/intro/film.gd")
const IslandData := preload("res://src/world/island_data.gd")
const IslandView := preload("res://src/world/island_view.gd")
const SimGround := preload("res://src/game/sim_ground.gd")
const Massif := preload("res://src/world/massif.gd")
const Weather := preload("res://src/world/weather.gd")
const Ambience := preload("res://src/view/ambience.gd")
const LightsView := preload("res://src/view/lights_view.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const AnimalView := preload("res://src/view/animal_view.gd")
const BossView := preload("res://src/view/boss_view.gd")
const RitualView := preload("res://src/view/ritual_view.gd")
const MistView := preload("res://src/view/mist_view.gd")
const BoatView := preload("res://src/view/boat_view.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const Ink := preload("res://shaders/ink.gdshader")

const ReviveRules := preload("res://src/game/revive_rules.gd")
const Rules := preload("res://src/game/rules.gd")
const HitFeel := preload("res://src/view/hit_feel.gd")
const HitBurst := preload("res://src/view/hit_burst.gd")

const Sounds := preload("res://src/audio/sound_catalog.gd")

## Un bruit : une entrée de SoundCatalog.SOUNDS, sa place, son volume relatif.
signal noise(name: String, at: Vector3, gain: float)

const STEP_GAIN := 0.8
const STILL := 0.05         ## m/s : en deçà, on regarde « face »
const NEAR := 0.05          ## plan le plus proche dessiné, sauf « near » du plan
const BITE_WINDUP := 0.2    ## secondes entre le bond d'une bête et sa morsure
const BEAST_CHEST := 0.6    ## hauteur de l'éclat sur une bête
const BURST_OUT := 0.35     ## l'éclat se voit devant le corps touché
const SHAKE_GAIN := 1.6     ## une vidéo secoue un peu plus que le jeu
const SHAKE_SECONDS := 0.3
const SHAKE_SPEED := 55.0
const EYE_CLEAR := 0.6      ## la caméra reste au moins à cette hauteur du sol
const WILD_TREES := 14      ## un sous-bois : au moins tant d'arbres autour…
const WILD_RING := Vector2(13.0, 32.0) ## … entre ces distances, et aucun plus près
const WILD_EMPTY := 60.0    ## mètres sans bâtiment
const SQUARE := Rect2(-9, -8, 18, 13) ## place dégagée d'un combat au village : droite et avant (m)
const SQUARE_SHIFT := 12    ## mètres : jusqu'où on s'écarte du milieu du village
const SQUARE_TURNS := 12
const CAVE_YARD := 5.0      ## mètres devant la bouche de la caverne

var data: IslandData
var camera := Camera3D.new()

var _view: IslandView
var _ambience: Ambience
var _lights: LightsView
var _mist: MistView
var _client := MatchClient.new() ## ne sert qu'à dire le rayon de la brume
var _rituals: RitualView
var _shot := {}
var _frame := Transform3D()      ## repère du plan (colonnes : droite, haut, avant)
var _actors: Array[Dictionary] = [] ## {node, role, cue}
var _places := {}
var _t := 0.0
var _said := 0                   ## bruits du plan (« noises ») déjà faits
var _struck := 0                 ## coups déjà partis
var _landing: Array = []         ## coups en route : [seconde du choc, entrée de « strikes »]
var _floor := SimGround.new()    ## le sol où l'on marche, ponts compris
var _shaken := 0                 ## secousses déjà passées
var _shake := Vector2.ZERO       ## [mètres, secondes écoulées]


func setup(island: IslandData, display: Dictionary) -> void:
	data = island
	_floor.setup(data)
	_view = IslandView.new()
	_view.display = display
	add_child(_view)
	_view.build(data)
	_ambience = Ambience.new()
	add_child(_ambience)
	_ambience.setup(data, _view, Weather.new())
	_lights = LightsView.new()
	add_child(_lights)
	_lights.setup(data, display)
	_mist = MistView.new()
	add_child(_mist)
	_mist.setup(_client)
	_rituals = RitualView.new()
	add_child(_rituals)
	_rituals.set_process(false) # avancé avec le plan
	camera.far = 5000.0
	add_child(camera)
	camera.make_current()
	var ink := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	var material := ShaderMaterial.new()
	material.shader = Ink
	material.render_priority = -100 # sous la brume et la lumière, qui le voilent
	quad.material = material
	ink.mesh = quad
	ink.custom_aabb = AABB(Vector3.ONE * -20000.0, Vector3.ONE * 40000.0)
	ink.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(ink)


func start(shot: Dictionary) -> void:
	for actor in _actors:
		actor.node.queue_free()
	_actors.clear()
	_shot = shot
	_t = 0.0
	_said = 0
	_struck = 0
	_landing.clear()
	_shaken = 0
	_shake = Vector2.ZERO
	_frame = _place(shot.place)
	camera.fov = shot.fov
	camera.near = shot.get("near", NEAR)
	_mist.visible = shot.has("mist")
	_client.mist.radius = shot.mist[0][1] if shot.has("mist") else 5000.0
	_rituals.clear()
	var sky := {"hour": shot.hour, "night": Weather.night_at_hour(shot.hour), "kind": "clair",
			"rain": 0.0, "fog": 0.0, "cloud": shot.cloud}
	_ambience.haze = shot.get("haze", 1.0)
	_ambience.freeze(sky)
	for role: Dictionary in shot.get("cast", []):
		_actors.append({"node": _enter(role), "role": role, "cue": 0, "rolled": 0, "stride": fposmod(_actors.size() * 0.37, 1.0)})
	advance(0.0)


func advance(delta: float) -> void:
	_t += delta
	var noises: Array = _shot.get("noises", [])
	while _said < noises.size() and _t >= float(noises[_said][0]):
		noise.emit(noises[_said][1], _ground(Vector2(noises[_said][2], noises[_said][3])), noises[_said][4])
		_said += 1
	_fight()
	for actor in _actors:
		if actor.role.as == "boat": # d'abord les barques (premières de « cast ») : elles portent
			_sail(actor, delta)
		else:
			_play(actor, delta)
	if _shot.has("mist"):
		var part: Array = Film.between(_shot.mist, _t)
		_client.mist.radius = lerpf(part[0][1], part[1][1], part[2])
	if _shot.has("beam"):
		var part := inverse_lerp(float(_shot.beam[0]), float(_shot.beam[1]), _t)
		_rituals.sync([{"pos": _ground(Vector2.ZERO), "left": ReviveRules.SECONDS * (1.0 - part)}] \
				if part >= 0.0 and part < 1.0 else [])
		_rituals.advance(delta)
	if _shot.has("gates") and _t >= float(_shot.gates):
		_view.open_gates()
	var keys: Array = Film.between(_shot.camera, _t)
	var k := smoothstep(0.0, 1.0, keys[2])
	var eye := _frame * (keys[0][1] as Vector3).lerp(keys[1][1], k)
	eye.y = maxf(eye.y, data.height_at(eye.x, eye.z) + EYE_CLEAR)
	camera.look_at_from_position(eye, _frame * (keys[0][2] as Vector3).lerp(keys[1][2], k))
	_tremble(delta)
	_ambience.update(_t, delta, eye, eye)
	_lights.update(delta, eye, _ambience.sky_now)


# --- Acteurs -----------------------------------------------------------------

func _enter(role: Dictionary) -> Node3D:
	if role.as == "boat":
		var boat := BoatView.new(role.get("sail", 0))
		add_child(boat)
		_steer(boat, role)
		return boat
	var info := _info(role, 0.0)
	info.id = _actors.size() + 1
	var node: Node3D
	match role.as:
		"fighter":
			node = FighterView.new()
			info.look = Cosmetics.encode(Cosmetics.clean({"outfit": role.look}))
			info.weapon = role.weapon
			info.shield = role.get("shield", 0)
		"animal":
			node = AnimalView.new()
			info.kind = role.kind
		"boss":
			node = BossView.new()
			info.kind = role.kind
	node.delay = 0.0
	add_child(node)
	node.setup(info)
	node.set_process(false) # animé à la main
	node.visible = float(role.get("from", 0.0)) <= 0.0
	return node


func _play(actor: Dictionary, delta: float) -> void:
	var role: Dictionary = actor.role
	var node: Node3D = actor.node
	var cues: Array = role.get("cues", [])
	while int(actor.cue) < cues.size() and _t >= float(cues[actor.cue][0]):
		node.callv(cues[actor.cue][1], cues[actor.cue][2])
		actor.cue += 1
	var rolls: Array = role.get("rolls", [])
	while int(actor.rolled) < rolls.size() and _t >= float(rolls[actor.rolled]):
		var way: Vector2 = Film.along(role.path, float(rolls[actor.rolled]) + Rules.ROLL_SECONDS * 0.5)[1]
		node.play_roll(_frame.basis * Vector3(way.x, 0, way.y))
		noise.emit(Sounds.EVENTS.roll, node.position, 1.0)
		actor.rolled += 1
	var shown: bool = _t >= float(role.get("from", 0.0))
	if shown and not node.visible and role.has("lift"):
		_rituals.shine(node)
	node.visible = shown
	var info := _info(role, _t)
	var foe := -1
	for turn: Array in role.get("foes", []):
		if _t >= float(turn[0]):
			foe = turn[1]
	if foe >= 0:
		var gap: Vector3 = _info(_actors[foe].role, _t).pos - info.pos
		if gap.length() < Film.FOE_NEAR:
			info.heading = atan2(-gap.x, -gap.z)
	if role.as == "fighter":
		info.weapon = role.weapon
		info.shield = role.get("shield", 0)
		if role.has("aboard") and _t < float(role.leap) + BoatView.HOP_SECONDS:
			node.apply(info)
			node._process(delta)
			node.position = info.pos
			node.rotation.y = info.heading
			if _t >= float(role.leap) and not actor.has("hopped"):
				actor.hopped = true
				noise.emit(Sounds.EVENTS.roll, info.pos, 0.6)
			return
		if role.has("aboard") and not actor.has("ashore"):
			actor.ashore = true
			noise.emit("step_water" if info.pos.y < 0.0 else "land", info.pos, 0.9)
		if node.visible and not node.dying:
			_walk(actor, info, delta)
	node.apply(info)
	node._process(delta)
	if role.as != "boss": # le boss glisse vers sa place ; les autres y sont
		node.position = info.pos
		node.rotation.y = info.heading


## Les pas, à la cadence du jeu, sur le sol du plan.
func _walk(actor: Dictionary, info: Dictionary, delta: float) -> void:
	var steps := Sounds.STEPS
	if info.speed < steps.min_speed or not _shot.has("floor"):
		return
	actor.stride += delta * (float(steps.base) + float(steps.per_speed) * info.speed) / PI
	if actor.stride >= 1.0:
		actor.stride = fposmod(actor.stride, 1.0)
		var pace: Dictionary = steps.run if info.speed >= steps.run_speed else steps.walk
		noise.emit(Sounds.STEP_SURFACES[_shot.floor], info.pos, float(pace.gain) * STEP_GAIN)


## Une barque : elle glisse sur son chemin, à flot, puis touche le sable à la fin.
func _sail(actor: Dictionary, delta: float) -> void:
	var role: Dictionary = actor.role
	_steer(actor.node, role)
	actor.node.advance(delta, (Film.along(role.path, _t)[1] as Vector2).length(), _t >= float(role.path[-1][0]))


func _steer(boat: Node3D, role: Dictionary) -> void:
	var at := _ground(Film.along(role.path, _t)[0])
	at.y = 0.0
	boat.transform = Transform3D(Basis(Vector3.UP, _heading(Vector2(0, 1)) + float(role.turn)), at)


## Le cri d'une bête ou d'un boss ; « » pour qui n'en a pas.
func _cry(id: int) -> String:
	return Sounds.ANIMAL_SOUNDS.get(_actors[id].role.get("kind", ""), {}).get("cry", "")


## Les coups : l'élan de l'arme, puis le choc sur la victime.
func _fight() -> void:
	var strikes: Array = _shot.get("strikes", [])
	while _struck < strikes.size() and _t >= float(strikes[_struck][0]):
		var strike: Array = strikes[_struck]
		_struck += 1
		var by: Node3D = _actors[strike[1]].node
		by.play_attack(strike[2])
		var fighter := by is FighterView
		noise.emit(Sounds.weapon_sound(strike[2], "swing") if fighter else _cry(strike[1]), by.position, 1.0)
		var lands: float = float(strike[0]) + (float(Rules.WEAPONS[strike[2]].windup) if fighter else BITE_WINDUP)
		if fighter: # l'écart au moment du choc : ils courent peut-être encore l'un vers l'autre
			var from: Vector3 = _info(_actors[strike[1]].role, lands).pos
			by.close_in(from.distance_to(_info(_actors[strike[3]].role, lands).pos))
		_landing.append([lands, strike])
	while not _landing.is_empty() and _t >= float(_landing[0][0]):
		_land(_landing.pop_front()[1])


func _land(strike: Array) -> void:
	var by: Node3D = _actors[strike[1]].node
	var to: Node3D = _actors[strike[3]].node
	if strike[4] == "miss":
		return
	var kind: String = "head" if strike[4] == "fall" else strike[4]
	var heft := HitFeel.weight(strike[2])
	var feel: Dictionary = HitFeel.FEEL[kind]
	_shake = Vector2(float(feel.shake_deal) * heft * SHAKE_GAIN, 0.0)
	if kind == "parry":
		to.play_block(true, false)
		noise.emit(Sounds.EVENTS.parry, to.position, 1.0)
		by.kick("break", to.position, 1.0)
		return
	if to is FighterView:
		to.play_hurt(kind, by.position, heft)
	else:
		to.play_hurt()
	noise.emit(Sounds.weapon_sound(strike[2], "hit"), to.position, 1.0)
	if to is FighterView:
		noise.emit(Sounds.EVENTS.death if strike[4] == "fall" else Sounds.EVENTS.hurt, to.position, 1.0)
	else:
		noise.emit(_cry(strike[3]), to.position, 1.0)
	var burst := HitBurst.new()
	burst.setup(kind)
	add_child(burst)
	var toward := (by.position - to.position) * Vector3(1, 0, 1)
	var high: float = feel.burst.height if to is FighterView else BEAST_CHEST if to is AnimalView else feel.burst.height
	burst.position = to.position + toward.normalized() * minf(BURST_OUT, toward.length() * 0.5) + Vector3.UP * high
	if strike[4] == "fall":
		to.play_death()


func _tremble(delta: float) -> void:
	var shakes: Array = _shot.get("shakes", [])
	while _shaken < shakes.size() and _t >= float(shakes[_shaken][0]):
		_shake = Vector2(shakes[_shaken][1], 0.0)
		_shaken += 1
	_shake.y += delta
	var left := maxf(1.0 - _shake.y / SHAKE_SECONDS, 0.0)
	camera.h_offset = sin(_shake.y * SHAKE_SPEED) * _shake.x * left
	camera.v_offset = cos(_shake.y * SHAKE_SPEED * 1.3) * _shake.x * left


## Où il est, où il regarde et à quelle allure, d'après son chemin.
func _info(role: Dictionary, t: float) -> Dictionary:
	if role.has("aboard") and t < float(role.leap) + BoatView.HOP_SECONDS:
		var boat: Node3D = _actors[role.aboard[0]].node
		var seat: Vector3 = boat.seat(role.aboard[1])
		var k := maxf(t - float(role.leap), 0.0) / BoatView.HOP_SECONDS
		var shore: Vector3 = _ground(Film.along(role.path, 0.0)[0])
		return {"id": 0, "pos": BoatView.hop(seat, shore, k) if k > 0.0 else seat, "heading": boat.rotation.y,
				"speed": 0.0, "crouch": k <= 0.0 and int(role.aboard[1]) > 0}
	var step: Array = Film.along(role.path, t)
	var pace: Vector2 = step[1]
	var toward: Vector2 = pace if pace.length() > STILL else role.get("face", Vector2(0, 1))
	var lift := Film.lifted(role, t)
	return {"id": 0, "pos": _ground(step[0]) + Vector3.UP * lift.x, "heading": _heading(toward) + lift.y,
			"speed": pace.length()}


# --- Lieux -------------------------------------------------------------------

func _ground(at: Vector2) -> Vector3:
	var p := _frame * Vector3(at.x, 0, at.y)
	return Vector3(p.x, _floor.ground_y(p.x, p.z), p.z)


func _heading(toward: Vector2) -> float:
	var d := _frame.basis * Vector3(toward.x, 0, toward.y)
	return atan2(-d.x, -d.z)


## Le repère d'un lieu : son milieu au sol, et l'avant.
func _place(key: String) -> Transform3D:
	if not _places.has(key):
		var at := Vector2.ZERO
		var ahead := Vector2(0, 1)
		match key:
			"beach":
				var spawn := _best_beach()
				at = spawn
				ahead = -spawn
			"village":
				var square := _clear_square(data.villages[0].pos)
				at = square[0]
				ahead = square[1]
			"wild":
				at = _wild()
				ahead = -at
			"troll":
				for lair in data.lairs:
					if lair.kind == "troll_cave":
						var out := Massif.entries(lair)[0]
						at = lair.pos + out * (float(lair.spec.massif.mouth) + CAVE_YARD)
						ahead = -out
			"church":
				at = data.churches[0].altar
				ahead = data.churches[0].pos - at
			"castle":
				at = _clear_gate()
				ahead = -at
		ahead = ahead.normalized()
		var y := 0.0 if key == "island" else data.height_at(at.x, at.y)
		# Droite, haut, avant : un repère indirect, voulu (z vers l'avant se lit mieux).
		_places[key] = Transform3D(Basis(Vector3(-ahead.y, 0, ahead.x), Vector3.UP, Vector3(ahead.x, 0, ahead.y)),
				Vector3(at.x, y, at.y))
	return _places[key]


## La plage de départ la plus unie sur ce que voit la caméra : de l'eau derrière, du sable devant.
func _best_beach() -> Vector2:
	var best := Vector2(data.spawns[0].x, data.spawns[0].z)
	var least := INF
	for spawn in data.spawns:
		var p := Vector2(spawn.x, spawn.z)
		var ahead := -p.normalized()
		var rough := 0.0
		for x in range(-12, 13, 6):
			for z in range(-2, 27, 4):
				var q := p + ahead * z + Vector2(-ahead.y, ahead.x) * x
				rough += absf(data.height_at(q.x, q.y) - spawn.y - z * 0.04)
			var sea := p - ahead * 22.0 + Vector2(-ahead.y, ahead.x) * x
			rough += maxf(data.height_at(sea.x, sea.y), 0.0) * 4.0
		if rough < least:
			least = rough
			best = p
	return best


## La place d'un village, tournée pour que rien ne se dresse devant la caméra : [milieu, avant].
func _clear_square(middle: Vector2) -> Array:
	var best := [middle, -middle]
	var least := INF
	for x in range(-SQUARE_SHIFT, SQUARE_SHIFT + 1, 4):
		for z in range(-SQUARE_SHIFT, SQUARE_SHIFT + 1, 4):
			var at := middle + Vector2(x, z)
			for turn in SQUARE_TURNS:
				var ahead := (-middle).normalized().rotated(TAU * turn / SQUARE_TURNS)
				var hidden := (absf(x) + absf(z)) * 0.01 + absf(wrapf(TAU * turn / SQUARE_TURNS, -PI, PI)) * 0.01
				for right in range(int(SQUARE.position.x), int(SQUARE.end.x) + 1):
					for front in range(int(SQUARE.position.y), int(SQUARE.end.y) + 1):
						var p := at + ahead * front + Vector2(-ahead.y, ahead.x) * right
						hidden += int(data.blocked[data.index_at(p.x, p.y)] != 0)
				if hidden < least:
					least = hidden
					best = [at, ahead]
	return best


## La porte du château la moins cachée par les arbres.
func _clear_gate() -> Vector2:
	var best := Vector2.ZERO
	var least := INF
	for gate in data.gate_fronts():
		var out := gate.normalized()
		var hidden := 0
		for tree: Dictionary in data.trees:
			var gap := Vector2(tree.pos.x, tree.pos.z) - gate
			hidden += int(gap.dot(out) > -5.0 and gap.dot(out) < 60.0 and absf(gap.cross(out)) < 14.0)
		if hidden < least:
			least = hidden
			best = gate
	return best


## Une clairière plate dans les bois.
func _wild() -> Vector2:
	var best := Vector2(300, 0)
	var most := 0
	for k in range(0, data.trees.size(), 7):
		var tree: Vector3 = data.trees[k].pos
		var p := Vector2(tree.x, tree.z) + Vector2(WILD_RING.x + 2.0, 0)
		if data.slope_at(p.x, p.y) > 0.12 or data.blocked[data.index_at(p.x, p.y)] != 0:
			continue
		var around := 0
		for home: Dictionary in data.buildings:
			if Vector2(home.pos.x, home.pos.z).distance_to(p) < WILD_EMPTY:
				around = -1
		if around < 0:
			continue
		for other: Dictionary in data.trees:
			var gap := Vector2(other.pos.x, other.pos.z).distance_to(p)
			if gap < WILD_RING.x:
				around = -1
				break
			around += int(gap < WILD_RING.y)
		if around > most:
			most = around
			best = p
			if most >= WILD_TREES:
				break
	return best
