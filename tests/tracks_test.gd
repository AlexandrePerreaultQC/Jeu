extends "res://tests/creatures_test.gd"
## Traces : apparition, sens, durée, pluie, lieux sans marque, réseau, affichage et bots.
## godot --headless --path . -s tests/tracks_test.gd -- --seed=1

const Tracks := preload("res://src/game/tracks.gd")
const TracksView := preload("res://src/view/tracks_view.gd")
const Tracker := preload("res://src/bots/tracker.gd")

const EAST := -PI * 0.5 ## cap d'un marcheur allant vers +X


func _tests() -> void:
	_test_steps()
	_test_crouch()
	_test_hooves()
	_test_blood()
	_test_sleeper()
	_test_expiry_and_rain()
	_test_no_mark_places()
	_test_bounded()
	_test_network()
	_test_view()
	_test_bot_follows_prey()
	_test_bot_follows_blood()


## Un combattant sans cerveau, au milieu du terrain, que seul sim.step fait avancer.
func _walker(hp := 100.0) -> Fighter:
	var f := _arena()
	_put(f, Vector2(-12, 0))
	f.human = false
	f.hp = hp
	f.awake = true
	return f


func _march(f: Fighter, seconds: float, crouch := false) -> void:
	for k in roundi(seconds / Rules.TICK):
		f.intent.move_dir = Vector3.RIGHT
		f.intent.aim = Vector3.RIGHT
		f.intent.crouch = crouch
		f.awake = true
		_server.sim.step()


## Les traces de cette sorte, des plus anciennes aux plus récentes.
func _marks(kind: String) -> Array:
	var tracks := _server.sim.tracks
	var out := []
	for id in tracks.ids_near(_at(_place), 200.0):
		var mark: Dictionary = tracks.info(id)
		if mark.kind == kind:
			out.append(mark)
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.born < b.born)
	return out


func _test_steps() -> void:
	var f := _walker()
	_march(f, 4.0)
	var marks := _marks("foot")
	var gap: float = Tracks.KINDS.foot.gap
	var walked := f.pos.x - (_place.x - 12.0)
	_check(marks.size() >= 4 and marks.size() <= ceili(walked / gap), "%d pas pour %.1f m" % [marks.size(), walked])
	_check(_marks("blood").is_empty() and _marks("hoof").is_empty(), "sang ou sabots sans raison")
	for k in marks.size():
		_check(absf(angle_difference(marks[k].way, EAST)) < 0.05, "sens %.2f au lieu de %.2f" % [marks[k].way, EAST])
		_check(k == 0 or (marks[k].pos.x - marks[k - 1].pos.x >= gap - 0.01), "pas trop serrés ou dans le désordre")
	var before := _server.sim.tracks.count
	_run_for(0.5) # immobile
	_check(_server.sim.tracks.count == before, "traces laissées sans bouger")


func _test_crouch() -> void:
	var f := _walker()
	_march(f, 6.0, true)
	_check(f.crouched and f.pos.x > _place.x - 6.0, "le marcheur accroupi n'a pas avancé")
	_check(_marks("foot").is_empty(), "traces de pas accroupi")


func _test_hooves() -> void:
	var f := _walker()
	_spawn("horse", Vector2(-11, 0))
	f.intent.mount = true
	_server.sim.step()
	_check(f.mount != null, "pas en selle")
	_march(f, 3.0)
	_check(_marks("hoof").size() >= 3 and _marks("foot").is_empty(), "%d sabots, %d pas" % [
			_marks("hoof").size(), _marks("foot").size()])


func _test_blood() -> void:
	var f := _walker(Tracks.BLOOD_UNDER + 5.0)
	_march(f, 4.0)
	_check(_marks("blood").is_empty(), "sang au-dessus du seuil")
	f = _walker(Tracks.BLOOD_UNDER - 5.0)
	_march(f, 6.0)
	var light := _marks("blood").size() / (f.pos.x - _place.x + 12.0)
	f = _walker(Tracks.BLOOD_HEAVY - 5.0)
	_march(f, 6.0)
	var heavy := _marks("blood").size() / (f.pos.x - _place.x + 12.0)
	_check(light > 0.0 and heavy > light * 1.5, "gouttes par mètre : %.2f blessé, %.2f très blessé" % [light, heavy])
	f = _walker(10.0)
	_march(f, 6.0, true)
	_check(not _marks("blood").is_empty(), "un blessé accroupi ne saigne plus")
	# Selon la blessure : rien, quelques gouttes, des gouttes, puis des flaques en plus.
	for case: Array in [[Tracks.BLOOD_LIGHT + 5.0, []], [Tracks.BLOOD_UNDER + 5.0, ["blood_light"]],
			[Tracks.BLOOD_UNDER - 5.0, ["blood"]], [Tracks.BLOOD_HEAVY - 5.0, ["blood", "blood_heavy"]]]:
		f = _walker(case[0])
		_march(f, 20.0)
		for kind: String in ["blood_light", "blood", "blood_heavy"]:
			_check(_marks(kind).is_empty() != (kind in case[1]), "%.0f PV : %s" % [case[0], kind])


func _test_sleeper() -> void:
	var found := []
	for awake: bool in [true, false]:
		var f := _walker()
		f.speed = 4.0
		f.awake = awake
		for k in 200:
			f.pos = _at(_place + Vector2(-12 + k * 0.2, 0))
			_server.sim.tracks.step(_server.sim, [f] as Array[Fighter])
		found.append(_marks("foot").size())
	_check(found[1] > 0 and found[1] <= ceili(found[0] / Tracks.SLEEP_GAP) + 1,
			"éveillé %d traces, endormi %d" % found)


func _test_expiry_and_rain() -> void:
	_arena()
	var sim := _server.sim
	var tracks := sim.tracks
	var here := _at(_place)
	var shortest := INF
	for kind: String in Tracks.KINDS:
		var spec: Dictionary = Tracks.KINDS[kind]
		_check(spec.life >= 60.0 and spec.life <= 120.0 and spec.see >= 20.0, "réglages de %s : %s" % [kind, spec])
		shortest = minf(shortest, spec.life)
	for rain: float in [0.0, 1.0]:
		tracks.setup()
		for kind: String in Tracks.KINDS:
			tracks.add(kind, here, 0.0, 2)
		sim.sky = {"rain": rain}
		var seconds: float = shortest / (Tracks.RAIN_FADE if rain > 0.0 else 1.0)
		for k in roundi((seconds - 1.0) / Rules.TICK):
			tracks.step(sim, [] as Array[Fighter])
		_check(tracks.ids_near(here, 5.0).size() == Tracks.KINDS.size(), "pluie %.0f : effacées trop tôt" % rain)
		for k in roundi(2.0 / Rules.TICK):
			tracks.step(sim, [] as Array[Fighter])
		_check(tracks.ids_near(here, 5.0).size() < Tracks.KINDS.size(), "pluie %.0f : rien ne s'efface" % rain)
	_check(Tracks.RAIN_FADE >= 3.0, "la pluie n'efface pas nettement plus vite")


func _test_no_mark_places() -> void:
	_arena()
	var sim := _server.sim
	var tracks := sim.tracks
	_check(tracks.can_mark(sim, _at(_place)), "le terrain sec ne garde rien")
	_check(not tracks.can_mark(sim, _at(_place) + Vector3.UP * 2.0), "marque en l'air")
	var sea := Vector3(IslandData.HALF - 20.0, 0, 0)
	sea.y = sim.ground.ground_y(sea.x, sea.z)
	_check(not tracks.can_mark(sim, sea), "marque dans la mer")
	var river: Vector3 = _data.rivers[0].points[_data.rivers[0].points.size() / 2]
	river.y = sim.ground.ground_y(river.x, river.z)
	_check(not tracks.can_mark(sim, river), "marque dans la rivière")
	for bridge: Dictionary in _data.bridges:
		var p: Vector3 = bridge.pos
		p.y = sim.ground.ground_y(p.x, p.z)
		_check(sim.ground.on_bridge(p.x, p.z) and not tracks.can_mark(sim, p), "marque sur un pont")
	for home: Dictionary in sim.ground.homes.list.slice(0, 20):
		var p: Vector3 = home.xf.origin
		p.y = home.floor_y
		_check(not tracks.can_mark(sim, p), "marque dans une maison")


func _test_bounded() -> void:
	_arena()
	var tracks := _server.sim.tracks
	var here := _at(_place)
	for k in Tracks.CAPACITY * 3:
		tracks.add("foot", here + Vector3(k % 7, 0, 0), 0.0, 2)
	_check(tracks.ids_near(here, 20.0).size() == Tracks.CAPACITY, "tampon : %d" % tracks.ids_near(here, 20.0).size())
	var held := 0
	for list: Array in tracks._cells.values():
		held += list.size()
	_check(held == Tracks.CAPACITY, "%d numéros gardés dans les cases" % held)


func _test_network() -> void:
	var f := _arena()
	_put(f, Vector2.ZERO)
	var tracks := _server.sim.tracks
	tracks.add("foot", _at(_place + Vector2(5, 0)), 1.0, 2)
	tracks.add("blood", _at(_place + Vector2(0, 8)), 2.0, 2)
	tracks.add("foot", _at(_place + Vector2(2, 0)), 1.0, f.id) # la mienne
	tracks.add("hoof", _at(_place + Vector2(60, 0)), 1.0, 2) # trop loin
	_server.take_messages(1)
	var client := MatchClient.new()
	client.my_id = 1
	_run_for(1.0)
	var sent := 0
	for m: Dictionary in _server.take_messages(1):
		if m.k == "tracks":
			sent += m.at.size()
			var keys := m.keys()
			keys.sort()
			_check(keys == ["at", "born", "k", "kind", "way"], "message de traces : %s" % [keys])
		if m.k == "snap":
			_check(not m.has("tracks"), "les traces sont dans chaque instantané")
		client._read(m)
	_check(sent == 2 and client.tracks.size() == 2, "%d traces envoyées, %d gardées" % [sent, client.tracks.size()])
	for mark: Dictionary in client.tracks:
		_check(not mark.has("owner") and not mark.has("id"), "une trace dit qui l'a laissée")
	_run_for(1.0)
	_check(_server.take_messages(1).all(func(m: Dictionary) -> bool: return m.k != "tracks"), "trace envoyée deux fois")
	# En approchant, la trace lointaine arrive.
	f.pos = _at(_place + Vector2(45, 0))
	_run_for(1.0)
	for m: Dictionary in _server.take_messages(1):
		client._read(m)
	_check(client.tracks.any(func(t: Dictionary) -> bool: return t.kind == "hoof"), "trace jamais reçue en approchant")
	# Le client les efface seul.
	tracks.clock += 200.0
	_run_for(0.3)
	for m: Dictionary in _server.take_messages(1):
		client._read(m)
	_check(client.tracks.is_empty(), "%d traces jamais effacées chez le client" % client.tracks.size())


func _test_view() -> void:
	_arena()
	var client := MatchClient.new()
	var view := TracksView.new()
	root.add_child(view)
	view.setup(_data, client)
	_check(TracksView.LOOKS.keys() == Tracks.KINDS.keys(), "une sorte sans aspect")
	var here := _at(_place)
	for kind: String in Tracks.KINDS:
		client.tracks.append({"kind": kind, "pos": here, "way": EAST, "born": 0.0})
	client.tracks.append({"kind": "foot", "pos": here + Vector3(80, 0, 0), "way": 0.0, "born": 0.0})
	view.set_viewer(here)
	view.refresh()
	for kind: String in Tracks.KINDS:
		_check(view.shown(kind) == 1, "%s : %d marques affichées" % [kind, view.shown(kind)])
	var xf := TracksView.ground_transform(_data, here, EAST)
	_check((-xf.basis.z).x > 0.9, "la marque ne pointe pas dans le sens de marche")
	_check(absf(xf.origin.y - _data.height_at(here.x, here.z)) < 0.6, "marque loin du sol")
	_check(TracksView.alpha(1.0, 75.0) > TracksView.alpha(40.0, 75.0) and TracksView.alpha(75.0, 75.0) == 0.0,
			"la trace ne pâlit pas")
	view.free()


## Un bot armé, seul, à un moment de la partie où il piste.
func _hunter_bot() -> Fighter:
	var f := _arena()
	var sim := _server.sim
	sim.fighters[1].human = true
	f.human = false
	f.weapons = ["sword", ""]
	f.hp = 100.0
	_put(f, Vector2(-10, 0))
	sim.tick = roundi((Tracker.FOLLOW_AFTER + 20.0) / Rules.TICK)
	sim.time = sim.tick * Rules.TICK
	for id: int in sim.loot.keys():
		sim.remove_loot(id)
	for chest in sim.chests.list:
		chest.open = true
	_run_for(0.3) # le cerveau est créé
	_put(f, Vector2(-10, 0))
	return f


func _closest_to(f: Fighter, goal: Vector2, seconds: float) -> float:
	var best := INF
	for k in roundi(seconds / Rules.TICK):
		_server.tick()
		best = minf(best, Vector2(f.pos.x, f.pos.z).distance_to(_place + goal))
	return best


func _test_bot_follows_prey() -> void:
	var f := _hunter_bot()
	var sim := _server.sim
	var brain: RefCounted = _server.bots.brains[f.id]
	brain.tracker.saw(sim, sim.fighters[1])
	for k in 9: # vers +X, sur le terrain dégagé
		sim.tracks.add("foot", _at(_place + Vector2(4 + 3 * k, 0)), EAST, 2)
	_put(f, Vector2.ZERO)
	var best := _closest_to(f, Vector2(28, 0), 9.0)
	_check(best < 3.0, "le bot n'a pas suivi les pas (resté à %.1f m du bout)" % best)
	# Passé son délai, il abandonne ; et il ne pistait pas en début de partie.
	sim.time += Tracker.LOST_SECONDS + 1.0
	sim.tracks.add("foot", f.pos + Vector3(6, 0, 0), EAST, 2)
	_check(not brain.tracker.follow(sim, brain, _server.nav, Vector2(f.pos.x, f.pos.z), 900.0),
			"il suit encore un ennemi perdu depuis longtemps")
	sim.time = 100.0
	brain.tracker.saw(sim, sim.fighters[1])
	_check(not brain.tracker.follow(sim, brain, _server.nav, Vector2(f.pos.x, f.pos.z), 900.0),
			"il piste dès le début de partie")


func _test_bot_follows_blood() -> void:
	var f := _hunter_bot()
	var sim := _server.sim
	_put(f, Vector2.ZERO)
	for k in 7:
		sim.tracks.add("blood", _at(_place + Vector2(0, -4 - 3 * k)), 0.0, 2)
	var best := _closest_to(f, Vector2(0, -22), 9.0)
	_check(best < 3.0, "le bot n'a pas suivi le sang (resté à %.1f m du bout)" % best)
