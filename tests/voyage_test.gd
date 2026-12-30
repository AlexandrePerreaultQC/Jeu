extends SceneTree
## La salle d'attente en mer : la route du navire, les places sur le pont, puis le jeu entier, de la
## salle à la partie et retour.
## godot --headless --path . -s tests/voyage_test.gd -- --port=7868

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const Settings := preload("res://src/view/voyage/voyage_settings.gd")
const Route := preload("res://src/view/voyage/voyage_route.gd")
const Offing := preload("res://src/view/voyage/offing.gd")
const BoatView := preload("res://src/view/boat_view.gd")
const ShipView := preload("res://src/view/voyage/ship_view.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const Body := preload("res://src/view/body_parts.gd")
const LandingView := preload("res://src/view/landing_view.gd")
const LandingRules := preload("res://src/game/landing_rules.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Isle := preload("res://src/net/isle.gd")
const CrewView := preload("res://src/view/voyage/crew_view.gd")
const NetRules := preload("res://src/net/net_rules.gd")
const EnetLink := preload("res://src/net/enet_link.gd")
const FinderClient := preload("res://src/net/finder_client.gd")
const RoomClient := preload("res://src/net/room_client.gd")
const Invite := preload("res://src/net/invite.gd")
const ViewMaker := preload("res://src/view/view_maker.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const LIMIT_MS := 120000
const ROW_STEP := 0.1 ## s, en déroulant le retour de la barque
const SEEN_WITHIN := 400.0 ## m : au-delà, on ne remarque plus son navire depuis la plage
const HULL := 3.6 ## demi-largeur du pont où l'on peut se tenir (m)
const ALIVE := 60 ## images au moins pendant qu'un décor se bâtit : la connexion n'est jamais figée

var _errors := ErrorCounter.new()
var _port := 7868
var _failures := 0
var _checks := 0
var _main: Node
var _guest: RoomClient


func _initialize() -> void:
	OS.add_logger(_errors)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--port="):
			_port = arg.substr(7).to_int()
	_run.call_deferred()


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : " + message)


func _run() -> void:
	_test_crew()
	_test_crests()
	for seed_value in [1, 2]:
		_test_route(seed_value)
	await _test_game()
	_check(_errors.count == 0, "%d erreur(s) du moteur" % _errors.count)
	print("Navire : %d vérifications, %d échec(s)" % [_checks, _failures])
	quit(1 if _failures > 0 else 0)


## Toujours en eau profonde, l'île à tribord, sans virage brusque.
func _test_route(seed_value: int) -> void:
	var data := IslandGenerator.generate(seed_value)
	var route := Route.new(data)
	var shallow := 0.0
	var outside := 0
	var sharp := 0.0
	var last := route.at(0.0)
	var steps := int(route.length / 10.0)
	for k in range(1, steps + 1):
		var ship := route.at(k * 10.0)
		for corner: Vector3 in [Vector3(-4, 0, -13), Vector3(4, 0, -13), Vector3(4, 0, 12), Vector3(-4, 0, 12)]:
			var at := ship * corner
			shallow = maxf(shallow, data.height_at(at.x, at.z) + Settings.DRAFT)
		outside += int(ship.basis.x.dot(-ship.origin.normalized()) < 0.5)
		sharp = maxf(sharp, last.basis.z.angle_to(ship.basis.z))
		last = ship
	_check(shallow <= 0.0, "île %d : le navire touche le fond (%.1f m)" % [seed_value, shallow])
	_check(outside == 0, "île %d : l'île n'est pas à tribord (%d fois)" % [seed_value, outside])
	_check(sharp < 0.3, "île %d : virage brusque (%.2f rad en 10 m)" % [seed_value, sharp])
	_test_offing(data, seed_value)
	_test_skip(data, seed_value)


## Un personnage sans corps, que l'arrivée pose à terre.
class Passenger extends Node3D:
	func place(at: Vector3, _toward: Vector3) -> void:
		position = at


## Traversée passée aussitôt : la barque repart de la plage, pas du large.
func _test_skip(data: IslandData, seed_value: int) -> void:
	var client := MatchClient.new()
	var passenger := Passenger.new()
	root.add_child(passenger)
	var landing := LandingView.new()
	root.add_child(landing)
	landing.set_process(false)
	landing.setup(data, client, passenger)
	var spot: Vector3 = data.spawns[0]
	client.landing = {"phase": "sail", "left": LandingRules.SAIL_SECONDS, "spot": spot}
	landing._process(0.1)
	var beach := LandingView.stranding(data, spot)
	_check(landing.boat.position.distance_to(beach) > 20.0, "île %d : la barque part du large" % seed_value)
	client.landing = {}
	landing._process(0.1)
	_check(landing.boat.position.distance_to(beach) < 0.01 and landing.offing.rowing(),
			"île %d : traversée passée, la barque est sur le sable" % seed_value)
	landing.free()
	passenger.free()


## De chaque départ, notre navire attend au large et la barque y retourne sans repasser à terre.
func _test_offing(data: IslandData, seed_value: int) -> void:
	var offing := Offing.new()
	root.add_child(offing)
	offing.setup(data)
	var boat := BoatView.new()
	root.add_child(boat)
	var far := 0.0
	var slow := 0.0
	var aground := 0
	for spot in data.spawns:
		boat.position = LandingView.stranding(data, spot)
		boat.look_at(boat.position - Vector3(spot.x, 0, spot.z), Vector3.UP)
		offing.anchor(spot)
		offing.recall(boat)
		far = maxf(far, Vector2(offing.ship.position.x - spot.x, offing.ship.position.z - spot.z).length())
		var seconds := 0.0
		while offing.rowing():
			offing.row(ROW_STEP)
			seconds += ROW_STEP
			aground += int(data.height_at(boat.position.x, boat.position.z) > 0.0)
		slow = maxf(slow, seconds)
	print("île %d : navire au plus à %.0f m, barque rendue en %.0f s au plus, %d pas à terre" % [seed_value, far, slow, aground])
	_check(data.spawns.size() > 0 and far < SEEN_WITHIN, "île %d : navire trop loin (%.0f m)" % [seed_value, far])
	_check(slow < Settings.ROW_LIMIT, "île %d : la barque ne rejoint pas le navire" % seed_value)
	_check(aground == 0, "île %d : la barque passe sur la terre (%d pas)" % [seed_value, aground])
	var before := offing.ship.position
	offing.advance(1.0)
	_check(offing.ship.position == before, "le navire attend avant de repartir")
	for k in 60:
		offing.advance(1.0)
	_check(offing.ship.position.distance_to(before) > 100.0, "le navire repart")
	for k in int(Settings.AWAY):
		offing.advance(1.0)
	_check(offing.ship == null, "le navire a disparu au loin")
	boat.free()
	offing.free()


## La barque porte le blason du joueur, l'image entière sur chaque place ; sans blason, rien. Elle change d'armes sans garder les anciennes.
func _test_crests() -> void:
	_test_worn(BoatView.new(), "la barque")
	_test_worn(ShipView.new(), "le navire")
	var crew := CrewView.new()
	root.add_child(crew)
	var said: Array[String] = []
	crew.dressed.connect(func(look: String) -> void: said.append(look))
	var look := Cosmetics.default_look()
	look.crest = "soleil"
	var people := [{"id": 1, "name": "Moi", "look": Cosmetics.encode(look)}, {"id": 2, "name": "Lui", "look": ""}]
	crew.show_crew(people, 1)
	crew.show_crew(people, 1)
	look.crest = "lune"
	people[0].look = Cosmetics.encode(look)
	crew.show_crew(people, 1)
	_check(said.map(func(code: String) -> String: return Cosmetics.decode(code).crest) == ["soleil", "lune"], "le navire doit suivre mon seul blason : %s" % [said])
	crew.free()


## boat : ce qui porte le blason d'un joueur (wear).
func _test_worn(boat: Node3D, what: String) -> void:
	root.add_child(boat)
	_check(boat._crests.is_empty(), "%s, au départ, n'a pas de blason" % what)
	for crest: String in Cosmetics.CRESTS:
		boat.wear(crest)
		_check(boat._crests.is_empty() != Cosmetics.CRESTS[crest].has("shapes"), "blason « %s » sur %s" % [crest, what])
		for node: MeshInstance3D in boat._crests:
			_check((node.material_override as StandardMaterial3D).albedo_texture == Body.crest_picture(crest), "%s ne montre pas « %s »" % [what, crest])
			var frame := Rect2(0.5, 0.5, 0.0, 0.0)
			for uv: Vector2 in node.mesh.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV]:
				frame = frame.expand(uv)
			_check(frame.position.length() < 0.01 and frame.end.distance_to(Vector2.ONE) < 0.01, "%s : blason rogné, %s" % [what, frame])
	boat.free()


func _test_crew() -> void:
	var spots := CrewView.spots()
	_check(spots.size() >= NetRules.MAX_PLAYERS, "une place par joueur d'une salle : %d" % spots.size())
	for a in spots.size():
		_check(absf(spots[a].x) < HULL, "place %d hors du pont" % a)
		for b in a:
			_check(spots[a].distance_to(spots[b]) > 1.0, "places %d et %d trop proches" % [a, b])
	var players: Array = []
	for k in 50:
		players.append({"id": 100 + k, "name": "J%d" % k, "look": ""})
	var ids := func(people: Array) -> Array: return people.map(func(p: Dictionary) -> int: return p.id)
	_check(ids.call(CrewView.aboard(players, 7, [103, 107, 149])) == [107, 103, 149], "mon équipe seule, moi d'abord")
	_check(CrewView.aboard(players, 0, ids.call(players)).size() == spots.size(), "pont plein")
	_check(ids.call(CrewView.aboard(players, 7, [])) == [107], "sans équipe : moi seul")
	var room := RoomClient.new(null, "", "")
	room.players.assign(players.slice(0, 5))
	var finder := FinderClient.new(null, "", "")
	finder.players = room.players
	finder.friends = [104, 102, 100]
	finder.state = "home"
	for case: Array in [["solo", 2, [102], [102]], ["duo", 2, [102, 103], [104, 102]],
			["duo", 4, [104], [104, 102]], ["duo", 0, [100, 101], [100]], ["trio", 4, [103, 104], [104, 102, 100]]]:
		room.mode = case[0]
		room.me = case[1]
		_check(room.team_ids() == case[2], "équipe de la salle : %s" % [case])
		finder.mode = case[0]
		finder.me = case[1]
		finder.state = "home"
		_check(finder.team_ids() == finder.friends, "à l'accueil, tout le groupe : %s" % [case])
		finder.state = "room"
		_check(finder.team_ids() == case[3], "équipe de la recherche : %s" % [case])


func _test_game() -> void:
	_main = load("res://src/main.tscn").instantiate()
	_main.ask_mode = true
	_main.sail_lobby = true
	root.add_child(_main)
	await process_frame
	_main.host_game("Hôte", _port)
	if not await _wait(func() -> bool: return _main._voyage != null, "embarquement"):
		return
	_check(_main.lobby.visible and _main.lobby.panel_share() > 0.0, "la salle reste à l'écran")
	_check(_main._voyage.crew.count() == 1, "seul à bord")
	var invite := Invite.decode(_main.invite_code())
	var link := EnetLink.new()
	link.connect_invite(invite, "127.0.0.1")
	_guest = RoomClient.new(link, "Zoé", "lagon/lune/alezan")
	_guest.secret = invite.secret
	await _wait(func() -> bool: return _main.session.players.size() == 2, "l'amie est dans la salle")
	await _wait(func() -> bool: return Isle.fits(_main._around.get("data"), _main.room.isle),
			"le navire fait le tour de l'île de la prochaine partie")
	await _wait(func() -> bool: return _guest.isle == _main.room.isle and not _guest.isle.is_empty(), "l'invitée connaît la même île")
	var island: RefCounted = _main._around.data
	var view: Node = _main._voyage._view
	var asked := Time.get_ticks_msec()
	_check(_main._voyage.crew.count() == 1, "en solo, une adversaire ne se voit pas")
	_main.session.send({"k": "mode", "v": "duo"})
	await _wait(func() -> bool: return _main._voyage.crew.count() == 2, "en duo, l'amie monte à bord")
	_main.session.send({"k": "start"})
	await _wait(func() -> bool: return _main._voyage == null and _main.client != null and _main.player != null, "partie")
	print("lancement en %.1f s" % ((Time.get_ticks_msec() - asked) / 1000.0))
	_check(_main.data == island and _main._view == view, "la partie reprend l'île et sa vue, déjà prêtes")
	_guest.send({"k": "ready"})
	_main.room.finish()
	await _wait(func() -> bool: return _main._voyage != null and _main.client == null, "retour à bord")
	_check(_main._voyage != null and _main._voyage.crew.count() == 2, "les deux sont revenus")
	_check(_main._around.data == island and _main.room.isle.seed != island.seed_value, "une autre île est annoncée")
	await _test_given_up()
	var alive := [0]
	await _wait(func() -> bool:
		alive[0] += int(ViewMaker.working())
		return Isle.fits(_main._around.get("data"), _main.room.isle), "cap sur la nouvelle île")
	_check(alive[0] > ALIVE, "la salle vit pendant que le décor se bâtit (%d images)" % alive[0])
	_check(_main._voyage.crew.count() == 2 and _main.lobby.scenery and not _main._loading.visible, "les deux sont à bord")
	_test_isle()
	_guest.close()
	_guest = null
	await _wait(func() -> bool: return _main._voyage.crew.count() == 1, "l'amie est partie")
	_main.leave_network()
	_check(_main._voyage == null and _main.lobby == null, "le navire part avec la salle")
	await _test_left_early()
	_main.queue_free()
	await process_frame


## Une partie lancée pendant que le décor de son île se bâtit s'en sert ; arrêtée avant la fin, elle rend la salle.
func _test_given_up() -> void:
	await _wait(func() -> bool: return _building(), "le décor de la nouvelle île se bâtit")
	var island: RefCounted = _main._moored.data
	_main.session.send({"k": "start"})
	await _wait(func() -> bool: return not _main._arrived.is_empty(), "l'île de la partie est là")
	_check(_main._arrived.data == island and _main._ahead.holds(island, _main._ahead._view.display),
			"le décor commencé dans la salle sert à la partie")
	_main.room.finish()
	await _wait(func() -> bool: return _main._arrived.is_empty(), "partie arrêtée pendant le chargement")
	_check(_main.lobby.visible and not _main._loading.visible and _main.client == null and _main.player == null,
			"retour à la salle sans être entré dans l'île")


## Quitter pendant qu'un décor se bâtit : il s'arrête, et la cadence habituelle revient.
func _test_left_early() -> void:
	var usual := Engine.max_fps
	await process_frame
	_main.host_game("Hôte", _port)
	await _wait(func() -> bool: return _building(), "le décor de l'île se bâtit")
	_check(Engine.max_fps != usual, "l'écran de chargement laisse le processeur au décor")
	_main.leave_network()
	_check(not _main._ahead._stop.is_empty(), "le décor devenu inutile s'arrête")
	_check(_main.lobby == null and not _main._loading.visible, "parti pendant la construction")
	await _wait(func() -> bool: return Engine.max_fps == usual, "la cadence habituelle revient")


func _building() -> bool:
	return not _main._moored.is_empty() and _main._ahead.busy()


func _test_isle() -> void:
	_check(Isle.clean({"seed": 12, "size": 95}) == {"seed": 12, "size": 95}, "île annoncée")
	for bad: Variant in [null, 3, {}, {"seed": "a", "size": 100}, {"seed": 0, "size": 100}, {"seed": 1000000, "size": 100}, {"seed": 5}]:
		_check(Isle.clean(bad) == {}, "île refusée : %s" % [bad])
	_check(Isle.clean({"seed": 5, "size": 9000}).size == 100, "taille bornée")


func _wait(ready: Callable, what: String) -> bool:
	var end := Time.get_ticks_msec() + LIMIT_MS
	while not ready.call():
		if Time.get_ticks_msec() > end:
			_check(false, "délai dépassé : " + what)
			return false
		if _guest != null:
			_guest.update()
		await process_frame
	_check(true, what)
	return true
