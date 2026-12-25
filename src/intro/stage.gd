extends Node3D
## Le plateau de la vidéo d'intro : l'île, la caméra et les acteurs d'un plan (film.gd).
## Aucune partie derrière : les vues du jeu sont posées et animées à la main.

const Film := preload("res://src/intro/film.gd")
const IslandData := preload("res://src/world/island_data.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Massif := preload("res://src/world/massif.gd")
const Weather := preload("res://src/world/weather.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const Ambience := preload("res://src/view/ambience.gd")
const LightsView := preload("res://src/view/lights_view.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const AnimalView := preload("res://src/view/animal_view.gd")
const BossView := preload("res://src/view/boss_view.gd")
const RitualView := preload("res://src/view/ritual_view.gd")
const MistView := preload("res://src/view/mist_view.gd")
const LootView := preload("res://src/view/loot_view.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const Ink := preload("res://shaders/ink.gdshader")

const EYE_CLEAR := 0.6      ## la caméra reste au moins à cette hauteur du sol
const WILD_TREES := 14      ## un sous-bois : au moins tant d'arbres autour…
const WILD_RING := Vector2(13.0, 32.0) ## … entre ces distances, et aucun plus près
const WILD_EMPTY := 60.0    ## mètres sans bâtiment
const CAVE_YARD := 5.0      ## mètres devant la bouche de la caverne
const HULL := Color(0.52, 0.32, 0.17)
const SAIL := Color(0.96, 0.93, 0.84)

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
var _owed := 0.0                 ## temps pas encore dessiné par les personnages


func setup(island: IslandData, display: Dictionary) -> void:
	data = island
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
	_owed = 0.0
	_frame = _place(shot.place)
	camera.fov = shot.fov
	_mist.visible = shot.has("mist")
	_client.mist.radius = shot.mist[0][1] if shot.has("mist") else 5000.0
	_rituals.sync([])
	var sky := {"hour": shot.hour, "night": Weather.night_at_hour(shot.hour), "kind": "clair",
			"rain": 0.0, "fog": 0.0, "cloud": shot.cloud}
	_ambience.freeze(sky)
	for role: Dictionary in shot.get("cast", []):
		_actors.append({"node": _enter(role), "role": role, "cue": 0})
	advance(0.0)


func advance(delta: float) -> void:
	_t += delta
	_owed += delta
	var draw := _owed >= 1.0 / Film.DRAWINGS or delta == 0.0
	for actor in _actors:
		if actor.role.as != "boat":
			_play(actor, draw)
	if draw:
		_owed = fmod(_owed, 1.0 / Film.DRAWINGS)
	if _shot.has("mist"):
		var part: Array = Film.between(_shot.mist, _t)
		_client.mist.radius = lerpf(part[0][1], part[1][1], part[2])
	if _shot.has("beam") and _t >= float(_shot.beam):
		_rituals.sync([{"pos": _ground(Vector2.ZERO)}])
	if _shot.has("gates") and _t >= float(_shot.gates):
		_view.open_gates()
	var keys: Array = Film.between(_shot.camera, _t)
	var k := smoothstep(0.0, 1.0, keys[2])
	var eye := _frame * (keys[0][1] as Vector3).lerp(keys[1][1], k)
	eye.y = maxf(eye.y, data.height_at(eye.x, eye.z) + EYE_CLEAR)
	camera.look_at_from_position(eye, _frame * (keys[0][2] as Vector3).lerp(keys[1][2], k))
	_ambience.update(_t, delta, eye, eye)
	_lights.update(delta, eye, _ambience.sky_now)


# --- Acteurs -----------------------------------------------------------------

func _enter(role: Dictionary) -> Node3D:
	if role.as == "boat":
		var boat := MeshInstance3D.new()
		boat.mesh = _boat_mesh()
		add_child(boat)
		var at := _ground(role.at)
		at.y = maxf(at.y, 0.0) # à flot
		boat.transform = Transform3D(Basis(Vector3.UP, _heading(Vector2(0, 1)) + float(role.turn)), at)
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
	node.set_process(false) # animé à la main, à Film.DRAWINGS poses par seconde
	node.visible = float(role.get("from", 0.0)) <= 0.0
	return node


func _play(actor: Dictionary, draw: bool) -> void:
	var role: Dictionary = actor.role
	var node: Node3D = actor.node
	var cues: Array = role.get("cues", [])
	while int(actor.cue) < cues.size() and _t >= float(cues[actor.cue][0]):
		node.callv(cues[actor.cue][1], cues[actor.cue][2])
		actor.cue += 1
	if not draw:
		return
	node.visible = _t >= float(role.get("from", 0.0))
	var info := _info(role, _t)
	if role.as == "fighter":
		info.weapon = role.weapon
		info.shield = role.get("shield", 0)
	node.apply(info)
	node._process(1.0 / Film.DRAWINGS)
	if role.as != "boss": # le boss glisse vers sa place ; les autres y sont
		node.position = info.pos
		node.rotation.y = info.heading


## Où il est, où il regarde et à quelle allure, d'après son chemin.
func _info(role: Dictionary, t: float) -> Dictionary:
	var part: Array = Film.between(role.path, t)
	var a := Vector2(part[0][1], part[0][2])
	var b := Vector2(part[1][1], part[1][2])
	var span: float = float(part[1][0]) - float(part[0][0])
	var moving: bool = a != b and t >= float(part[0][0])
	var toward: Vector2 = b - a if moving else role.get("face", Vector2(0, 1))
	return {"id": 0, "pos": _ground(a.lerp(b, part[2])), "heading": _heading(toward),
			"speed": a.distance_to(b) / span if moving else 0.0}


# --- Lieux -------------------------------------------------------------------

func _ground(at: Vector2) -> Vector3:
	var p := _frame * Vector3(at.x, 0, at.y)
	return Vector3(p.x, data.height_at(p.x, p.z), p.z)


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
				at = data.villages[0].pos
				ahead = -at
			"wild":
				at = _wild()
				ahead = -at
			"troll":
				for lair in data.lairs:
					if lair.spec.boss == "troll":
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


static func _boat_mesh() -> ArrayMesh:
	var mb := MeshBuilder.new()
	var xf := Transform3D()
	mb.hexa(xf, [Vector3(-0.7, -0.3, -2.4), Vector3(0.7, -0.3, -2.4), Vector3(0.7, -0.3, 2.2), Vector3(-0.7, -0.3, 2.2)],
			[Vector3(-1.2, 0.9, -3.4), Vector3(1.2, 0.9, -3.4), Vector3(1.2, 0.9, 2.6), Vector3(-1.2, 0.9, 2.6)], HULL)
	mb.box(xf, Vector3(-0.09, 0.8, -0.3), Vector3(0.09, 5.6, -0.12), HULL.darkened(0.3))
	mb.hexa(xf, [Vector3(-1.5, 1.6, -0.4), Vector3(1.5, 1.6, -0.4), Vector3(1.5, 1.6, -0.34), Vector3(-1.5, 1.6, -0.34)],
			[Vector3(-1.2, 5.2, -0.4), Vector3(1.2, 5.2, -0.4), Vector3(1.2, 5.2, -0.34), Vector3(-1.2, 5.2, -0.34)], SAIL)
	return mb.mesh(LootView.material())
