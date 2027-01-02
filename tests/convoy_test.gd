extends SceneTree
## Le convoi (convoy.gd) : départ, trajet par les chemins, escorte, butin, brume, réglage.

const IslandGenerator := preload("res://src/world/island_generator.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const LocalLink := preload("res://src/net/local_link.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const Rules := preload("res://src/game/rules.gd")
const CartView := preload("res://src/view/cart_view.gd")
const Styles := preload("res://src/world/island_styles.gd")
const MatchView := preload("res://src/view/match_view.gd")
const Player := preload("res://src/player/player.gd")
const VillageLife := preload("res://src/view/village_life.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")
const Riding := preload("res://src/game/riding.gd")

var _failures := 0


func _check(ok: bool, what: String) -> void:
	if not ok:
		_failures += 1
		printerr("ÉCHEC : " + what)


func _server(seed_value: int, extra := {}) -> MatchServer:
	var settings := MatchSettings.defaults()
	settings.merge({"convoy_time": 60, "truce": 0}, true)
	settings.merge(extra, true)
	var server := MatchServer.new()
	server.start(IslandGenerator.generate(seed_value, settings), 7, 1)
	for f in server.sim.fighters:
		f.hp = 1.0e9 # personne ne meurt pendant l'essai
	return server


## Le chariot dit d'où il part : de la rive, le troisième modèle ; d'une ville haute, le deuxième ; d'ailleurs, le premier.
## Et il reste le même tout le long du chemin.
func _looks(data: RefCounted) -> void:
	for k: int in data.villages.size():
		var v: Dictionary = data.villages[k]
		var from := Vector3(v.pos.x, v.y, v.pos.y)
		var wanted: int = {Styles.SEA: 3, Styles.GUILD: 2}.get(Styles.of_village(data, k), 1)
		_check(CartView.LOOKS[CartView.style_of(data, from, Vector3.ZERO)] == wanted, "village %d : mauvais chariot" % k)
		_check(CartView.style_of(data, Vector3.INF, from) == CartView.style_of(data, from, Vector3.ZERO), "village %d : au départ, vu avant d'être annoncé" % k)
	var client := MatchClient.new()
	var tell := func(mark: Dictionary) -> void:
		client._read({"k": "snap", "time": 0.0, "alive": 1, "mist": {}, "me": {}, "fighters": [], "loot": [], "gates": false, "convoy": mark})
	tell.call({})
	_check(not client.convoy_from.is_finite(), "convoi : un départ avant le départ")
	for x in 3:
		tell.call({"pos": Vector3(x * 50.0 + 10.0, 5.0, 0.0), "to": Vector2.ZERO})
	tell.call({})
	_check(client.convoy_from == Vector3(10.0, 5.0, 0.0), "convoi : son départ s'oublie en route : %s" % client.convoy_from)
	for style: int in CartView.LOOKS:
		var cart := CartView.new()
		cart.style = style
		root.add_child(cart)
		cart.setup({"id": 1, "pos": Vector3.ZERO, "heading": 0.0})
		_check(cart._wheels.size() == 2 and cart._horses.size() == 2, "chariot %d : roues ou chevaux manquants" % CartView.LOOKS[style])
		for wheel: Node3D in cart._wheels:
			var box := AABB()
			for mesh: MeshInstance3D in wheel.find_children("*", "MeshInstance3D", true, false):
				box = box.merge(mesh.get_aabb())
			_check(absf(box.size.y - CartView.WHEEL * 2.0) < 0.06 and box.get_center().length() < 0.05,
					"chariot %d : roue de %s, centrée en %s" % [CartView.LOOKS[style], box.size, box.get_center()])
		cart.free()


## Les nouvelles du convoi ; « picked » reçoit ce qui est ramassé pendant ce temps.
func _run(server: MatchServer, seconds: float, picked := []) -> Array:
	var seen := []
	for k in int(seconds / Rules.TICK):
		server.tick()
		for e in server.sim.events:
			if e.t in ["convoy", "convoy_crime"]:
				seen.append(e.get("state", e.t))
			elif e.t == "picked":
				picked.append(e.loot)
	return seen


func _init() -> void:
	var routes := 0
	for seed_value in range(1, 5):
		var s := _server(seed_value)
		var convoy: RefCounted = s.sim.population.convoy
		var before: int = s.sim.population.list.size()
		_run(s, 95.0)
		if convoy.state == "rolling":
			routes += 1
			_check(s.sim.population.list.size() == before + 4, "escorte en plus, île %d" % seed_value)
	_check(routes >= 3, "un trajet trouvé presque partout : %d/4" % routes)

	# Trajet, mêmes lieux d'une partie à l'autre, arrivée.
	var a := _server(1)
	var b := _server(1)
	var link := LocalLink.new(a, 1)
	var client := MatchClient.new()
	client.setup(link, a.sim.data)
	var news := []
	client.convoy_news.connect(func(state: String) -> void: news.append(state))
	_run(b, 100.0)
	for k in int(100.0 / Rules.TICK):
		a.tick()
		client.update(Rules.TICK)
	var convoy: RefCounted = a.sim.population.convoy
	_check(convoy.state == "rolling" and convoy.route == b.sim.population.convoy.route, "même trajet")
	_check(convoy.cart.pos.is_equal_approx(b.sim.population.convoy.cart.pos), "même place")
	_check(convoy.travelled > 40.0, "il avance même loin de tous")
	_check(news == ["start"] and not client.convoy.is_empty(), "l'invité est averti et le voit sur la carte")
	for c in convoy.escort:
		_check(c.pos.distance_to(convoy.cart.pos) < 12.0, "l'escorte suit")
	convoy.travelled = convoy._lengths[-1] - 0.5
	_check("arrived" in _run(a, 2.0) and not convoy.cart.alive, "il disparaît à destination")

	# Brume.
	var m := _server(1)
	_run(m, 95.0)
	m.sim.population.convoy.cart.pos = Vector3(3000, 0, 0)
	_check("lost" in _run(m, 0.1), "la brume l'engloutit")

	# Attaque : les gardes défendent, sans avis de recherche ; charrette brisée, butin.
	var s := _server(1)
	_run(s, 95.0)
	var c: RefCounted = s.sim.population.convoy
	var thief: RefCounted = s.sim.fighters[0]
	thief.pos = c.cart.pos + Vector3(2.0, 0, 0)
	s.sim.population.struck(c.cart, thief.id)
	var seen := _run(s, 0.1)
	_check("convoy_crime" in seen and not thief.wanted, "crime pour l'escorte seulement")
	_check(c.escort.all(func(g: RefCounted) -> bool: return g.foe != 0), "les gardes défendent")
	var halted: float = c.travelled
	_run(s, 0.5)
	_check(c.travelled == halted, "la charrette s'arrête pendant le combat")
	var loot: int = s.sim.loot.size()
	thief.pos = c.cart.pos + Vector3(30.0, 0, 0) # sinon il ramasse les soins en passant
	var picked := [] # les soins se prennent en passant, dès qu'ils touchent terre
	s.sim.population.kill(c.cart, thief.id)
	_check("looted" in _run(s, 0.1, picked) and s.sim.loot.size() + picked.size() >= loot + 8,
			"butin riche à terre")

	# Escorte tombée : même butin.
	var t := _server(1)
	_run(t, 95.0)
	for g in t.sim.population.convoy.escort:
		t.sim.population.kill(g, 1)
	_check("looted" in _run(t, 0.1), "escorte tombée : butin")

	# Les gardes tombés, on prend les rênes ; pas avant.
	var d := _server(1)
	_run(d, 95.0)
	var dc: RefCounted = d.sim.population.convoy
	var driver: RefCounted = d.sim.fighters[0]
	driver.pos = dc.cart.pos + Vector3(1.0, 0, 0)
	_check(dc.cart.locked and Riding.nearest(driver.pos, [dc.cart]) == null, "pas tant qu'elle est gardée")
	for g in dc.escort:
		d.sim.population.kill(g, driver.id)
	_run(d, 0.1)
	Riding.toggle(d.sim, driver)
	_check(driver.mount == dc.cart, "on la conduit une fois l'escorte tombée")
	_check(Riding.nearest(dc.cart.pos, [dc.cart], false) == null, "les bots ne la prennent pas")
	var pace: Dictionary = Riding.stats("cart")
	_check(pace.walk < pace.run and pace.run < Rules.RUN_SPEED and pace.grip > 0.0, "lente à conduire")
	driver.pos += Vector3(0.5, 0, 0)
	Riding.carry(d.sim, driver)
	_check(driver.mount == dc.cart and dc.cart.pos == driver.pos, "elle suit son conducteur")
	dc.cart.pos = Vector3(3000, 0, 0)
	driver.pos = dc.cart.pos
	_run(d, 0.1)
	_check(dc.state == "gone" and not dc.cart.alive and driver.mount == null, "la brume l'emporte, pas le cavalier")

	# La charrette brisée sous son conducteur le jette à terre.
	var w := _server(1)
	_run(w, 95.0)
	var wc: RefCounted = w.sim.population.convoy
	for g in wc.escort:
		w.sim.population.kill(g, 1)
	_run(w, 0.1)
	var thrown: RefCounted = w.sim.fighters[0]
	thrown.pos = wc.cart.pos + Vector3(1.0, 0, 0)
	Riding.toggle(w.sim, thrown)
	w.sim.population.kill(wc.cart, 2)
	_check(thrown.mount == null and not wc.cart.alive, "brisée, on en tombe")

	# Sans convoi.
	var off := _server(1, {"convoy": 0})
	var count: int = off.sim.population.list.size()
	_run(off, 95.0)
	_check(off.sim.population.list.size() == count, "réglage « non »")

	# Cours : mêmes places chez tous, rien à dessiner au plus bas.
	var views := []
	for profile: String in ["normal", "minimal"]:
		var yard := VillageLife.new()
		root.add_child(yard)
		yard.setup(a.sim.data, null, null, DisplaySettings.PRESETS[profile])
		views.append(yard)
	_check(views[0].yards.size() > 3 and views[0].yards == views[1].yards
			and views[0].lines == views[1].lines, "mêmes places")
	_check(views[0].animals.size() > 10 and views[1].get_child_count() == 0, "profils")
	_looks(a.sim.data)
	_driven(a.sim.data)
	_passenger()
	print("RÉSUMÉ convoi : %d échec(s)" % _failures)
	quit(1 if _failures > 0 else 0)


## Un coéquipier embarque derrière le conducteur, et lui seul ; il se laisse porter et peut descendre.
func _passenger() -> void:
	var s := _server(1)
	_run(s, 95.0)
	var convoy: RefCounted = s.sim.population.convoy
	for g in convoy.escort:
		s.sim.population.kill(g, 1)
	_run(s, 0.1)
	var driver: RefCounted = s.sim.fighters[0]
	var mate: RefCounted = s.sim.fighters[1]
	var other: RefCounted = s.sim.fighters[2]
	s.sim.team_size = 2
	driver.team = 7
	mate.team = 7
	mate.human = true # un ami : sa position vient de son jeu
	other.team = 8
	var cart: RefCounted = convoy.cart
	driver.pos = cart.pos + Vector3(1.0, 0, 0)
	mate.pos = Riding.seat_place(cart) + Vector3(1.0, 0, 0)
	_check(Riding.ride_along(s.sim, mate) == null, "on n'embarque pas sans conducteur")
	Riding.toggle(s.sim, driver)
	_check(driver.mount == cart, "le conducteur prend les rênes")
	var seat := Riding.seat_place(cart)
	other.pos = seat + Vector3(1.0, 0, 0)
	_check(Riding.ride_along(s.sim, other) == null, "pas un adversaire")
	mate.pos = seat + Vector3(20.0, 0, 0)
	_check(Riding.ride_along(s.sim, mate) == null, "pas de loin")
	mate.pos = seat + Vector3(1.0, 0, 0)
	var me: Dictionary = s._snapshot(mate).me
	_check(me.get("board", false) and me.mount_near == "cart", "le jeu propose d'embarquer")
	Riding.toggle(s.sim, mate)
	_check(mate.aboard == cart and cart.mate == mate.id and mate.mount == null and mate.lift > 0.0, "il embarque")
	me = s._snapshot(mate).me
	_check(me.aboard == "cart" and me.aboard_id == cart.id and me.mount == "", "le joueur sait qu'il est passager")
	var seen: Array = s._snapshot(driver).fighters.filter(func(o: Dictionary) -> bool: return o.id == mate.id)
	_check(seen.size() == 1 and seen[0].aboard == "cart", "les autres le voient assis")
	# Ni ses pas ni la position qu'il annonce ne comptent : la charrette le porte.
	driver.pos += Vector3(0.6, 0, 0)
	mate.intent.has_claim = true
	mate.intent.claim = mate.pos + Vector3(0, 0, 4.0)
	mate.intent.move_dir = Vector3.RIGHT
	mate.intent.roll = true
	s.sim.step()
	_check(mate.pos.distance_to(Riding.seat_place(cart)) < 0.01 and mate.roll_left <= 0.0, "porté à sa place")
	# Il descend à côté, et le serveur le replace.
	mate.intent.mount = true
	s.sim.step()
	_check(mate.aboard == null and cart.mate == 0 and mate.lift == 0.0 and mate.id in s.sim.refused,
			"il descend")
	# Le conducteur descend : le passager reste assis, et aucun adversaire ne prend les rênes.
	mate.pos = Riding.seat_place(cart)
	Riding.toggle(s.sim, mate)
	Riding.toggle(s.sim, driver)
	_check(mate.aboard == cart and driver.mount == null, "il reste à bord")
	driver.pos = cart.pos + Vector3(12.0, 0, 0)
	other.pos = cart.pos + Vector3(-12.0, 0, 0) # un passant la pousserait, et c'est normal
	var parked: Vector3 = cart.pos
	for k in int(3.0 / Rules.TICK):
		s.sim.step()
	_check(cart.pos.distance_to(parked) < 0.1, "la charrette arrêtée ne part pas avec son passager")
	other.pos = cart.pos + Vector3(1.0, 0, 0)
	_check(Riding.available(s.sim, other) == null, "pas avec le passager d'une autre équipe")
	for wall: Dictionary in s.sim.data.buildings:
		if wall.kind != "house":
			continue
		var home: Dictionary = s.sim.ground.homes.at(wall.pos.x, wall.pos.z)
		if home.is_empty():
			continue
		var xf: Transform3D = home.xf
		var inside: Vector3 = xf * Vector3(0.0, 0.0, 0.0)
		var outside: Vector3 = xf * Vector3(home.half.x + 0.6, 0.0, 0.0)
		inside.y = s.sim.ground.ground_y(inside.x, inside.z)
		outside.y = s.sim.ground.ground_y(outside.x, outside.z)
		if not s.sim._through_wall(outside, inside):
			continue
		var out := outside - inside
		cart.pos = outside
		cart.heading = atan2(-out.x, -out.z) # l'arrière de la charrette vers la maison
		cart.rider = driver.id
		_check(s.sim._through_wall(cart.pos, Riding.seat_place(cart)) == false or Riding.seat(s.sim, cart) == cart.pos,
				"le siège ne traverse pas un mur")
		cart.rider = 0
		break

	# Brisée, ou emportée par la brume, le passager en descend.
	s.sim.population.kill(cart, other.id)
	_check(mate.aboard == null and mate.lift == 0.0, "brisée, le passager en tombe")


## Quand c'est moi qui conduis, le chariot garde le modèle de son lieu de départ.
func _driven(data: RefCounted) -> void:
	var view := MatchView.new()
	view._data = data
	view._client = MatchClient.new()
	view._player = Player.new()
	view._mine = {"horse": "naturelle"}
	for style: int in CartView.LOOKS:
		for village: Dictionary in data.villages:
			var from := Vector3(village.pos.x, 0.0, village.pos.y)
			if Styles.at(data, from.x, from.z) != style:
				continue
			view._client.convoy_from = from
			view._update_horse("")
			view._update_horse("cart")
			_check(view._horse.style == style, "chariot conduit : le modèle de son départ")
			break
	view._player.free()
	view.free()
