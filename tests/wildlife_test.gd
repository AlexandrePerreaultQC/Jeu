extends SceneTree
## La vie ambiante : mêmes lieux pour un même numéro d'île, envol quand on passe près et pas
## quand on approche accroupi, retour au sol, fumée, insectes, niveau léger, aucun nœud oublié.
## godot --headless --path . -s tests/wildlife_test.gd

const ErrorCounter := preload("res://tests/error_counter.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const WildlifeView := preload("res://src/view/wildlife_view.gd")
const Catalog := preload("res://src/view/wildlife_catalog.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")
const SoundCatalog := preload("res://src/audio/sound_catalog.gd")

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


## Un point à « distance » (à plat) du plus proche oiseau du groupe, à la hauteur de celui-ci.
func _beside(group: Dictionary, distance: float) -> Vector3:
	var at: Vector3 = group.pos[0]
	var nearest := 0.0
	while nearest < distance:
		at.x += 0.1
		nearest = INF
		for p: Vector3 in group.pos:
			nearest = minf(nearest, Vector2(p.x - at.x, p.z - at.z).length())
	return at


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
		var near := _beside(group, 4.0)
		# Accroupi à 4 m : rien.
		client.fighters[2] = {"pos": near, "speed": 1.9, "crouch": true}
		_run_for(view, 2.0, eye)
		_check(not group.air and _flushes.is_empty(), "%s : un accroupi à 4 m ne dérange pas" % kind)
		# Qui court à la même distance : envol.
		client.fighters[2] = {"pos": near, "speed": 7.5, "crouch": false}
		view.update(STEP, eye, DAY)
		_check(group.air and _flushes.has(kind), "%s : un coureur à 4 m les fait partir" % kind)
		_run_for(view, 3.0, eye)
		_check(group.air and group.pos[0].y > perch.y + 2.0, "%s : ils tournent en l'air" % kind)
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
