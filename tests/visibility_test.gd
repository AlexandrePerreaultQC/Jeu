extends SceneTree
## Anti « voir à travers les murs » : ce que le serveur envoie des adversaires.
## godot --headless --path . -s tests/visibility_test.gd

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Visibility := preload("res://src/net/visibility.gd")
const Crown := preload("res://src/game/crown.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

var _errors := ErrorCounter.new()
var _failures := 0
var _checks := 0
var _started := false
var _data: IslandData


func _process(_delta: float) -> bool:
	if _started:
		quit(1) # _run s'est interrompu : erreur de script
		return true
	_started = true
	OS.add_logger(_errors)
	_run()
	print("RÉSUMÉ : %d vérification(s), %d échec(s), %d erreur(s) de script" % [_checks, _failures,
			_errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)
	return false


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : " + message)


func _server(mode: String, public := 7) -> MatchServer:
	var server := MatchServer.new()
	server.start(_data, 3, 2, mode, "", public)
	# Tout le monde loin, dans un coin : seuls ceux qu'un cas place comptent.
	for f in server.sim.fighters:
		f.pos = Vector3(-900, 0, -900)
	server.sim.time = 100.0 # l'accueil a déjà regardé autour des départs
	return server


func _put(f: Fighter, at: Vector3) -> void:
	f.pos = at


func _on_ground(x: float, z: float) -> Vector3:
	return Vector3(x, _data.height_at(x, z), z)


func _sent(server: MatchServer, viewer: int, id: int) -> bool:
	return server._snapshot(server.sim.fighters[viewer - 1]).fighters.any(
			func(o: Dictionary) -> bool: return o.id == id)


## Deux points à « apart » m, séparés par une butte bien plus haute que les deux.
func _behind_hill(apart: float) -> Array[Vector3]:
	var rng := RandomNumberGenerator.new()
	rng.seed = 1
	for k in 40000:
		var a := Vector2(rng.randf_range(-700, 700), rng.randf_range(-700, 700))
		var b := a + Vector2.from_angle(rng.randf() * TAU) * apart
		var ha := _data.height_at(a.x, a.y)
		var hb := _data.height_at(b.x, b.y)
		var ok := ha > 0.5 and hb > 0.5
		for share: float in [0.4, 0.5, 0.6]:
			var mid := a.lerp(b, share)
			ok = ok and _data.height_at(mid.x, mid.y) > maxf(ha, hb) + 14.0
		if ok:
			return [Vector3(a.x, ha, a.y), Vector3(b.x, hb, b.y)]
	return []


## Deux points à « apart » m sur un terrain d'où la vue est dégagée.
func _in_sight(server: MatchServer, apart: float) -> Array[Vector3]:
	var rng := RandomNumberGenerator.new()
	rng.seed = 2
	for k in 40000:
		var a := Vector2(rng.randf_range(-800, 800), rng.randf_range(-800, 800))
		var b := a + Vector2.from_angle(rng.randf() * TAU) * apart
		var from := _on_ground(a.x, a.y)
		var to := _on_ground(b.x, b.y)
		if from.y > 0.5 and to.y > 0.5 and server.sim.ground.line_clear(from + Vector3.UP * 1.9,
				to + Vector3.UP * 2.0):
			return [from, to]
	return []


func _wait(server: MatchServer, seconds: float) -> void:
	server.sim.time += seconds


func _run() -> void:
	_data = IslandGenerator.generate(1)
	var server := _server("solo")
	var sim := server.sim
	var a := sim.fighters[0]
	var b := sim.fighters[1]
	_check(server.hide_unseen, "en réseau, le filtre devrait être actif")
	var hill := _behind_hill(120.0)
	var open := _in_sight(server, 120.0)
	_check(not hill.is_empty() and not open.is_empty(), "pas de terrain d'essai")
	if hill.is_empty() or open.is_empty():
		return

	_put(a, hill[0])
	_put(b, hill[1])
	_check(not _sent(server, 1, 2), "envoyé derrière une colline à 120 m")
	_check(not server._concerns({"t": "attack", "id": 2, "weapon": "sword"}, a),
			"événement d'un adversaire caché transmis")
	_check(server._concerns({"t": "hurt", "id": 2, "by": 1, "amount": 1.0}, a),
			"mon propre coup doit m'être dit")

	_put(a, open[0])
	_put(b, open[1])
	_wait(server, Visibility.HIDDEN_RECHECK + 0.05) # apparaît sans tarder
	_check(_sent(server, 1, 2), "non envoyé à 120 m en terrain dégagé")
	_check(server._concerns({"t": "attack", "id": 2, "weapon": "sword"}, a),
			"événement d'un adversaire en vue perdu")
	# Hystérésis : il se cache, on le reçoit encore un moment puis plus.
	_put(a, hill[0])
	_put(b, hill[1])
	_wait(server, Visibility.KEEP_SECONDS * 0.7)
	_check(_sent(server, 1, 2), "disparu dès qu'il n'est plus en vue")
	_wait(server, Visibility.KEEP_SECONDS)
	_check(not _sent(server, 1, 2), "toujours envoyé après le délai")

	# Dans la salle du trône fermée, vu de la cour : caché ; à deux pas : envoyé.
	var hall := Vector3(0, 0, 0)
	for building: Dictionary in _data.buildings:
		if building.kind == "castle_keep":
			hall = building.pos
	_put(a, _on_ground(0, 120))
	_put(b, hall)
	_wait(server, 10.0)
	_check(not _sent(server, 1, 2), "envoyé à travers les murs du donjon")

	# Proches : toujours, même derrière le relief ou les murs.
	_put(a, hill[0])
	_put(b, hill[0] + Vector3(Visibility.ALWAYS - 5.0, -30.0, 0))
	_wait(server, 10.0)
	_check(_sent(server, 1, 2), "un proche manque")
	b.crouched = true
	_wait(server, 10.0)
	_check(not _sent(server, 1, 2), "accroupi, caché et silencieux à 40 m : envoyé")
	sim.events.append({"t": "attack", "id": 2, "weapon": "sword"})
	server._sight.observe(sim)
	sim.events.clear()
	_check(_sent(server, 1, 2), "un coup donné à 40 m ne s'entend pas")
	b.crouched = false

	# La monture et la couronne ne trahissent pas un caché.
	_put(a, hill[0])
	_put(b, hill[1])
	_wait(server, 10.0)
	var horse: Fighter = null
	for c: Fighter in sim.population.near(b.pos, 3000.0):
		if c.kind.contains("horse") and horse == null:
			horse = c
	_check(horse != null, "pas de cheval sur l'île")
	if horse != null:
		horse.pos = b.pos
		horse.rider = 2
		b.mount = horse
		sim.population.moved(horse)
		_check(not server._snapshot(a).creatures.any(func(c: Dictionary) -> bool:
				return c.id == horse.id), "la monture d'un cavalier caché est envoyée")
		horse.rider = 0
		b.mount = null
	sim.crown.give(sim, [2])
	var marks: Array = server._snapshot(a).crowns
	_check(marks.size() == 1 and marks[0].pos == b.pos.snappedf(Crown.MARK_ROUND),
			"repère de couronne trop précis : %s" % [marks])

	# Flèches : le départ d'un tireur caché n'est dit que si la flèche passe près.
	var away := {"t": "arrow", "arrow": 1, "by": 2, "from": b.pos + Vector3.UP, "weapon": "bow",
			"dir": (b.pos - a.pos).normalized(), "speed": 50.0}
	_check(not server._concerns(away, a), "le départ d'une flèche trahit un tireur caché")
	_check(not server._concerns({"t": "arrow_end", "arrow": 1, "pos": b.pos}, a),
			"fin d'une flèche jamais vue")
	var toward := away.duplicate()
	toward.arrow = 2
	toward.dir = (a.pos - b.pos).normalized() + Vector3.UP * 0.2
	toward.speed = 80.0
	_check(Visibility.passes_near(toward, a.pos) and server._concerns(toward, a),
			"une flèche qui m'arrive dessus n'est pas dite")
	_check(server._concerns({"t": "arrow_end", "arrow": 2, "pos": a.pos}, a), "sa fin non plus")

	# Spectateur sans équipe debout : sans filtre.
	a.alive = false
	_check(server._sees(a, b), "le spectateur éliminé est filtré")

	# Duo : l'allié toujours, et un mort dont l'allié vit reste filtré.
	server = _server("duo")
	sim = server.sim
	a = sim.fighters[0]
	var mate := sim.fighters[1]
	var foe := sim.fighters[2]
	_put(a, hill[0])
	_put(mate, hill[1])
	_put(foe, hill[1] + Vector3(1, 0, 0))
	_check(_sent(server, 1, 2), "allié caché non envoyé")
	_check(not _sent(server, 1, 3), "adversaire caché envoyé en duo")
	mate.pos = hill[0]
	a.alive = false
	_wait(server, 10.0)
	_check(not _sent(server, 1, 3), "un mort renseignerait son allié")

	# Hors ligne (pas de numéro public) : rien ne change.
	server = _server("solo", 0)
	_put(server.sim.fighters[0], hill[0])
	_put(server.sim.fighters[1], hill[1])
	_check(not server.hide_unseen and _sent(server, 1, 2), "filtre actif hors ligne")
