extends SceneTree
## La vie ambiante : mêmes lieux pour un même numéro d'île, envol quand on passe près et pas
## quand on approche accroupi, retour au sol, refuge occupé, répit, ailes, variantes par lieu, fumée, insectes, niveau léger, aucun nœud oublié.
## godot --headless --path . -s tests/wildlife_test.gd

const ErrorCounter := preload("res://tests/error_counter.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const WildlifeView := preload("res://src/view/wildlife_view.gd")
const Catalog := preload("res://src/view/wildlife_catalog.gd")
const SmallBeasts := preload("res://src/view/small_beasts.gd")
const VillageLife := preload("res://src/view/village_life.gd")
const IslandStyles := preload("res://src/world/island_styles.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")
const SoundCatalog := preload("res://src/audio/sound_catalog.gd")

const MOST_TRIANGLES := [2000, 850, 200] ## une petite bête, de près, à mi-distance et de loin
const STEP := 0.1
const DAY := {"hour": 11.0, "night": 0.0, "rain": 0.0}
const NIGHT := {"hour": 23.0, "night": 1.0, "rain": 0.0}
const RAIN := {"hour": 11.0, "night": 0.0, "rain": 0.8}

class FakePlayer extends Node3D:
	var velocity := Vector3.ZERO
	var crouching := false


var _errors := ErrorCounter.new()
var _failures := 0
var _checks := 0
var _data: RefCounted
var _flushes: Array[String] = []


func _initialize() -> void:
	OS.add_logger(_errors)
	_run()


func _check(ok: bool, what: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		printerr("ÉCHEC : %s" % what)


func _run() -> void:
	await process_frame
	_data = IslandGenerator.generate(1)
	var before := root.get_child_count()
	_test_places()
	_test_flight()
	_test_who_disturbs()
	_test_busy_refuge()
	_test_rest()
	_test_wings()
	_test_variants()
	_test_long_ridge()
	_test_sky()
	_test_light()
	await process_frame
	_check(root.get_child_count() == before, "nœuds oubliés : %d" % (root.get_child_count() - before))
	_check(SoundCatalog.SOUNDS.has(SoundCatalog.EVENTS.takeoff), "le son d'envol existe")
	_check(float(SoundCatalog.SOUNDS[SoundCatalog.EVENTS.takeoff].range) <= 80.0, "portée limitée")
	var failed := _failures > 0 or _errors.count > 0
	print("RÉSUMÉ : vie ambiante, %d vérification(s), %d échec(s), %d erreur(s)%s"
			% [_checks, _failures, _errors.count, " : ÉCHEC" if failed else ""])
	OS.remove_logger(_errors)
	quit(1 if failed else 0)


## {view, client, player} : le joueur est loin, personne d'autre.
func _make(quality := DisplaySettings.DEFAULT, data: RefCounted = null) -> Dictionary:
	var client := MatchClient.new()
	client.my_id = 1
	var player := FakePlayer.new()
	root.add_child(player)
	player.position = Vector3(5000, 0, 5000)
	var view := WildlifeView.new()
	root.add_child(view)
	view.setup(_data if data == null else data, client, player, null, DisplaySettings.PRESETS[quality])
	view.set_process(false)
	view.took_off.connect(func(_pos: Vector3, kind: String) -> void: _flushes.append(kind))
	return {"view": view, "client": client, "player": player}


func _drop(world: Dictionary) -> void:
	world.view.free()
	world.player.free()


func _run_for(view: Node, seconds: float, eye: Vector3, sky := DAY) -> void:
	for k in ceili(seconds / STEP):
		view.update(STEP, eye, sky)


func _eye(view: Node, index: int) -> Vector3:
	return view.groups[index].centre + Vector3(0, 6, 12)


func _first(view: Node, kind: String) -> int:
	for k in view.groups.size():
		if view.groups[k].kind == kind and view.groups[k].spots.size() >= 2:
			return k
	return -1


## Un point à « distance » (à plat) du plus proche oiseau du groupe, à la hauteur de celui-ci. flocks : les autres
## groupes, dont aucun perchoir n'est plus près : sinon c'est un voisin qui s'envolerait.
func _beside(group: Dictionary, distance: float, flocks: Array = []) -> Vector3:
	for turn in 16:
		var out := Vector3.RIGHT.rotated(Vector3.UP, turn * TAU / 16.0)
		var at: Vector3 = group.pos[0]
		while _nearest(group.pos, at) < distance:
			at += out * 0.1
		if flocks.all(func(other: Dictionary) -> bool:
				return other == group or _nearest(other.spots[other.spot].perches, at) >= distance):
			return at
	_check(false, "aucun point à %.0f m de ce groupe seul" % distance)
	return group.pos[0]


func _nearest(points: PackedVector3Array, at: Vector3) -> float:
	var out := INF
	for p in points:
		out = minf(out, Vector2(p.x - at.x, p.z - at.z).length())
	return out


func _trace(view: Node) -> String:
	var text := str(view.chimneys)
	for g: Dictionary in view.groups:
		text += "%s %s" % [g.kind, g.spots]
	return text


func _test_places() -> void:
	seed(123)
	var a := _make()
	seed(456) # le hasard global n'y change rien
	var b := _make()
	_check(_trace(a.view) == _trace(b.view), "même île, mêmes lieux")
	var other := _make(DisplaySettings.DEFAULT, IslandGenerator.generate(2))
	_check(_trace(a.view) != _trace(other.view), "autre île, autres lieux")
	for kind: String in Catalog.BIRDS:
		var k := _first(a.view, kind)
		_check(k >= 0, "aucun groupe de %s avec un autre perchoir" % kind)
	_check(a.view.chimneys.size() > 20, "cheminées : %d" % a.view.chimneys.size())
	var roofs := 0
	for g: Dictionary in a.view.groups:
		for spot: Dictionary in g.spots:
			roofs += int(spot.centre.y > _data.height_at(spot.centre.x, spot.centre.z) + 2.0)
			for p: Vector3 in spot.perches:
				_check(p.y >= _data.height_at(p.x, p.z) - 0.05 and p.y > 0.0,
						"%s posé sous le sol ou dans l'eau : %s" % [g.kind, p])
	_check(roofs > 10, "perchoirs sur les toits : %d" % roofs)
	_check(a.view.find_children("*", "CollisionObject3D", true, false).is_empty(), "aucune collision")
	for world: Dictionary in [a, b, other]:
		_drop(world)


func _test_flight() -> void:
	var world := _make()
	var view: Node = world.view
	var client: RefCounted = world.client
	for kind: String in Catalog.BIRDS:
		var k := _first(view, kind)
		var group: Dictionary = view.groups[k]
		var eye := _eye(view, k)
		_flushes.clear()
		client.fighters.clear()
		_run_for(view, 1.0, eye)
		_check(not group.air and view.counts.birds > 0, "%s : posés et dessinés" % kind)
		var perch: Vector3 = group.pos[0]
		var from: Vector3 = group.centre
		var near := _beside(group, 4.0, view.groups)
		# Accroupi à 4 m : rien.
		client.fighters[2] = {"pos": near, "speed": 1.9, "crouch": true}
		_run_for(view, 2.0, eye)
		_check(not group.air and _flushes.is_empty(), "%s : un accroupi à 4 m ne dérange pas" % kind)
		# Qui court à la même distance : envol.
		client.fighters[2] = {"pos": near, "speed": 7.5, "crouch": false}
		view.update(STEP, eye, DAY)
		_check(group.air and _flushes.has(kind), "%s : un coureur à 4 m les fait partir" % kind)
		_run_for(view, 3.0, eye)
		# D'un toit vers la plage, la ronde descend avec la route : on juge au-dessus d'elle.
		_check(group.air and group.pos[0].y > minf(perch.y, group.centre.y) + 2.0,
				"%s : ils tournent en l'air" % kind)
		client.fighters.clear()
		_run_for(view, 40.0, eye)
		_check(not group.air, "%s : retour au sol" % kind)
		_check((group.centre as Vector3).distance_to(from) > 6.0, "%s : reposés plus loin" % kind)
		for i in group.pos.size():
			_check((group.pos[i] as Vector3).is_equal_approx(group.spots[group.spot].perches[i]),
					"%s : chacun à son perchoir" % kind)
	_drop(world)


## Bêtes, moi, marche lente, et ce qui ne doit rien déranger.
func _test_who_disturbs() -> void:
	var world := _make()
	var view: Node = world.view
	var client: RefCounted = world.client
	var player: Node3D = world.player
	var k := _first(view, "gull")
	var group: Dictionary = view.groups[k]
	var eye := _eye(view, k)
	var tries := [
		["une bête qui court à 10 m", true, func() -> void:
			client.creatures[7] = {"pos": _beside(group, 10.0), "speed": 7.0}],
		["une bête au repos à 4 m", false, func() -> void:
			client.creatures[7] = {"pos": _beside(group, 4.0), "speed": 0.0}],
		["un marcheur à 5 m", true, func() -> void:
			client.fighters[2] = {"pos": _beside(group, 5.0), "speed": 4.2, "crouch": false}],
		["un marcheur lent à 4 m", false, func() -> void:
			client.fighters[2] = {"pos": _beside(group, 4.0), "speed": 2.0, "crouch": false}],
		["un coureur très au-dessus", false, func() -> void:
			client.fighters[2] = {"pos": group.pos[0] + Vector3(0, 30, 0), "speed": 7.5}],
		["moi qui cours à 10 m", true, func() -> void:
			player.position = _beside(group, 10.0)
			player.velocity = Vector3(7.5, 0, 0)],
		["moi accroupi à 4 m", false, func() -> void:
			player.position = _beside(group, 4.0)
			player.velocity = Vector3(1.9, 0, 0)
			player.crouching = true],
		["moi mort qui ne compte plus", false, func() -> void:
			player.position = group.pos[0]
			player.velocity = Vector3(7.5, 0, 0)
			player.crouching = false
			client.me.alive = false],
	]
	for t: Array in tries:
		# Les mêmes oiseaux, reposés à leur premier perchoir.
		group.air = false
		group.spot = 0
		group.rest = 0.0
		group.centre = group.spots[0].centre
		group.pos = (group.spots[0].perches as PackedVector3Array).duplicate()
		client.fighters.clear()
		client.creatures.clear()
		client.me.alive = true
		player.position = Vector3(5000, 0, 5000)
		t[2].call()
		_run_for(view, 0.5, eye)
		_check(group.air == t[1], "%s : envol %s" % [t[0], "attendu" if t[1] else "inattendu"])
	_drop(world)


## Fait partir le premier groupe de mouettes, puis écarte le coureur.
func _flushed() -> Dictionary:
	var world := _make()
	var view: Node = world.view
	var k := _first(view, "gull")
	var group: Dictionary = view.groups[k]
	var eye := _eye(view, k)
	world.client.fighters[2] = {"pos": _beside(group, 4.0), "speed": 7.5, "crouch": false}
	view.update(STEP, eye, DAY)
	world.client.fighters.clear()
	_check(group.air, "envol de départ")
	world.merge({"group": group, "eye": eye})
	return world


## Quelqu'un d'immobile, debout sur un perchoir de cet endroit.
func _post(client: RefCounted, id: int, spot: Dictionary) -> void:
	client.fighters[id] = {"pos": spot.perches[0], "speed": 0.0, "crouch": false}


## Jusqu'au premier atterrissage (ou 40 s).
func _until_landed(world: Dictionary) -> void:
	for k in ceili(40.0 / STEP):
		if not world.group.air:
			return
		world.view.update(STEP, world.eye, DAY)


## Le refuge visé est occupé : ils vont ailleurs. Tous occupés : ils tournent en attendant.
func _test_busy_refuge() -> void:
	var world := _flushed()
	var group: Dictionary = world.group
	var aimed: int = group.target
	var departure: int = group.spot
	_check(group.spots.size() >= 3, "il faut deux refuges : %d perchoirs" % group.spots.size())
	_post(world.client, 2, group.spots[aimed])
	_until_landed(world)
	_check(not group.air and group.spot != aimed and group.spot != departure,
			"refuge occupé : ils se posent ailleurs du premier coup (visé %d, posé %d, en l'air %s)"
			% [aimed, group.spot, group.air])
	_drop(world)

	world = _flushed()
	group = world.group
	departure = group.spot
	for s in group.spots.size():
		if s != departure:
			_post(world.client, 10 + s, group.spots[s])
	_until_landed(world)
	_check(group.air, "tous les refuges occupés : ils attendent en l'air")
	world.client.fighters.clear()
	_until_landed(world)
	_check(not group.air and group.spot != departure, "la voie libre, ils se posent")
	_drop(world)


## Juste posés, ils ne repartent pas avant la fin du répit.
func _test_rest() -> void:
	var world := _flushed()
	var view: Node = world.view
	var group: Dictionary = world.group
	_until_landed(world)
	_check(not group.air, "répit : posés")
	var eye: Vector3 = group.centre + Vector3(0, 6, 12)
	world.client.fighters[2] = {"pos": _beside(group, 4.0), "speed": 7.5, "crouch": false}
	var rest: float = Catalog.FLIGHT.rest
	for k in floori(rest / STEP) - 1:
		view.update(STEP, eye, DAY)
	_check(not group.air, "répit : ils ne repartent pas tout de suite")
	_run_for(view, 3.0 * STEP, eye)
	_check(group.air, "répit fini : le coureur les fait repartir")
	_drop(world)


## Des ailes déployées en vol, deux par oiseau, et aucune au sol.
func _test_wings() -> void:
	var world := _make()
	var view: Node = world.view
	var k := _first(view, "gull")
	var group: Dictionary = view.groups[k]
	# Seul ce groupe est dessiné, pour compter ses ailes : la maille en vol a les deux ouvertes, l'autre aucune.
	view.groups.assign([group])
	var eye: Vector3 = group.centre + Vector3(0, 6, 12)
	for level in SmallBeasts.LEVELS.size():
		var flying := _parts(SmallBeasts.mesh_of("mouette", group.rank, "vol", level))
		_check(flying.has("aile_d") and flying.has("aile_g"), "en vol, forme %d : les deux ailes" % level)
		var sitting := _parts(SmallBeasts.mesh_of("mouette", group.rank, "pose", level))
		_check(not sitting.has("aile_d") and not sitting.has("aile_g"), "au sol, forme %d : ailes pliées" % level)
	_run_for(view, 1.0, eye)
	_check(view._beasts.shown("vol") == 0, "au sol : pas d'ailes déployées")
	_check(view._beasts.shown("pose") == view.counts.birds, "au sol et dessinés")
	world.client.fighters[2] = {"pos": _beside(group, 4.0), "speed": 7.5, "crouch": false}
	_run_for(view, 3.0, eye)
	_check(group.air and view.counts.birds > 0, "en vol et dessinés")
	_check(view._beasts.shown("vol") == view.counts.birds,
			"en vol : %d paires d'ailes pour %d oiseaux" % [view._beasts.shown("vol"), view.counts.birds])
	_drop(world)


## Les parties présentes dans une maille de petite bête.
func _parts(mesh: ArrayMesh) -> Array:
	var found := {}
	for color: Color in mesh.surface_get_arrays(0)[Mesh.ARRAY_COLOR]:
		found[SmallBeasts.PARTS[roundi(color.g * SmallBeasts.PARTS.size())]] = true
	return found.keys()


## Chaque petite bête a ses trois variantes, plus légères de loin ; les îles les montrent toutes, une seule par volée,
## par banc et par village, toujours les mêmes pour un même numéro.
func _test_variants() -> void:
	for model: String in SmallBeasts.JOINTS:
		for rank in range(1, 4):
			for pose: String in ["pose", "vol"] if SmallBeasts.JOINTS[model] == SmallBeasts.BIRD else [""]:
				var counts := range(SmallBeasts.LEVELS.size()).map(func(level: int) -> int:
						return SmallBeasts.mesh_of(model, rank, pose, level).surface_get_array_index_len(0) / 3)
				_check(counts[0] <= MOST_TRIANGLES[0] and counts[1] <= MOST_TRIANGLES[1] and counts[2] <= MOST_TRIANGLES[2],
						"%s %d %s : %s triangles" % [model, rank, pose, counts])
	var seen := {}
	for number in range(1, 4):
		var data := _data if number == 1 else IslandGenerator.generate(number)
		var worlds := [_make(DisplaySettings.DEFAULT, data), _make(DisplaySettings.DEFAULT, data)]
		var ranks := worlds.map(func(world: Dictionary) -> Array: return _ranks(world.view, data, seen))
		_check(ranks[0] == ranks[1], "île %d : mêmes variantes pour un même numéro" % number)
		for world: Dictionary in worlds:
			_drop(world)
	for what: String in ["gull", "crow", "sparrow", "pigeon", "poisson", "hen", "dog"]:
		_check(range(1, 4).all(func(rank: int) -> bool: return seen.has([what, rank])), "%s : une variante ne se voit nulle part" % what)


func _ranks(view: Node, data: RefCounted, seen: Dictionary) -> Array:
	var out := []
	for group: Dictionary in view.groups:
		out.append([group.kind, group.rank])
	for cell: Array in view._schools.values():
		for school: Dictionary in cell:
			out.append(["poisson", school.rank])
	var yards: Node = view.get_children().filter(func(node: Node) -> bool: return node is VillageLife).front()
	for a: Dictionary in yards.animals:
		var best := 0
		for k in data.villages.size():
			if a.home.distance_to(data.villages[k].pos) < a.home.distance_to(data.villages[best].pos):
				best = k
		_check(a.rank == IslandStyles.of_village(data, best), "cour : une bête qui n'est pas de son village")
		out.append([a.kind, a.rank])
	for one: Array in out:
		_check(one[1] >= 1 and one[1] <= 3, "variante inconnue : %s" % [one])
		seen[one] = true
	return out


## Le rayon de chaque perchoir couvre tous ses oiseaux, et un accroupi au bout d'un long
## faîte, loin du centre, dérange quand même.
func _test_long_ridge() -> void:
	var world := _make()
	for group: Dictionary in world.view.groups:
		for spot: Dictionary in group.spots:
			for p: Vector3 in spot.perches:
				_check(Vector2(p.x - spot.centre.x, p.z - spot.centre.z).length()
						<= float(spot.radius) + 0.001, "rayon du perchoir trop court")
	_drop(world)
	var long := WildlifeView._spot(Vector3.ZERO,
			PackedVector3Array([Vector3(-12, 0, 0), Vector3(0, 0, 0), Vector3(12, 0, 0)]))
	var quiet: float = Catalog.DISTURB.quiet
	var threats: Array[Vector4] = [Vector4(12.0 + quiet - 0.1, 0, 0, quiet)]
	_check(WildlifeView._disturbed(long, threats), "au bout d'un long faîte, on dérange")


func _test_sky() -> void:
	_check(WildlifeView.smoke_at(7.5, 0.0) > WildlifeView.smoke_at(13.0, 0.0), "plus de fumée le matin")
	_check(WildlifeView.smoke_at(19.0, 0.0) > WildlifeView.smoke_at(13.0, 0.0), "plus de fumée le soir")
	_check(WildlifeView.smoke_at(19.0, 1.0) < WildlifeView.smoke_at(19.0, 0.0), "moins de fumée sous la pluie")
	var world := _make()
	var view: Node = world.view
	view.update(STEP, view.chimneys[0] + Vector3(0, 3, 15), DAY)
	_check(view.counts.smoke > 0, "fumée près d'une cheminée")
	var meadow: Vector3 = _data.grass[0].pos + Vector3.UP * 2.0
	var bush: Vector3 = _data.bushes[0].pos + Vector3.UP * 2.0
	_run_for(view, 1.0, meadow, DAY)
	_check(view.counts.butterflies > 0 and view.counts.fireflies == 0,
			"le jour : papillons %d, lucioles %d" % [view.counts.butterflies, view.counts.fireflies])
	_run_for(view, 1.0, bush, NIGHT)
	_check(view.counts.fireflies > 0 and view.counts.butterflies == 0,
			"la nuit : papillons %d, lucioles %d" % [view.counts.butterflies, view.counts.fireflies])
	_run_for(view, 1.0, bush, RAIN)
	_check(view.counts.fireflies == 0 and view.counts.butterflies == 0, "rien sous la pluie")
	_run_for(view, 1.0, bush, {"hour": 23.0, "night": 1.0, "rain": 0.8})
	_check(view.counts.fireflies == 0, "pas de lucioles sous la pluie la nuit")
	_drop(world)


func _test_light() -> void:
	var normal := _make()
	var light := _make("leger")
	var bush: Vector3 = _data.bushes[0].pos + Vector3.UP * 2.0
	for sky: Dictionary in [DAY, NIGHT]:
		_run_for(light.view, 1.0, bush, sky)
		_check(light.view.counts.butterflies == 0 and light.view.counts.fireflies == 0,
				"niveau léger : ni papillons ni lucioles")
	var k := _first(normal.view, "gull")
	var eye := _eye(normal.view, k)
	for world: Dictionary in [normal, light]:
		_run_for(world.view, 1.0, eye)
	_check(light.view.counts.birds > 0 and light.view.counts.birds < normal.view.counts.birds,
			"niveau léger : moins d'oiseaux (%d, %d)" % [light.view.counts.birds, normal.view.counts.birds])
	var chimney: Vector3 = normal.view.chimneys[0] + Vector3(0, 3, 15)
	for world: Dictionary in [normal, light]:
		_run_for(world.view, 1.0, chimney)
	_check(light.view.counts.smoke <= normal.view.counts.smoke and light.view.counts.smoke > 0,
			"niveau léger : moins de fumée")
	# Le même passant les fait partir aux deux niveaux.
	for world: Dictionary in [normal, light]:
		world.client.fighters[2] = {"pos": world.view.groups[k].pos[0], "speed": 7.5}
		_run_for(world.view, 0.3, eye)
		_check(world.view.groups[k].air, "même envol aux deux niveaux")
	_drop(normal)
	_drop(light)
