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
const Player := preload("res://src/player/player.gd")
const FinderRules := preload("res://src/net/finder_rules.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")
const AFAR := Visibility.FAR - 1.0 ## loin, mais du bon côté du seuil : pile dessus, l'arrondi décide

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
	var hill := _behind_hill(AFAR)
	var open := _in_sight(server, AFAR)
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

	_test_camera()
	_test_budget(open, hill)
	_test_one_way(hill)
	_test_revived()
	_check(FinderRules.MAX_ROOMS == 1, "une seule partie à la fois par défaut")

	# Hors ligne (pas de numéro public) : rien ne change.
	server = _server("solo", 0)
	_put(server.sim.fighters[0], hill[0])
	_put(server.sim.fighters[1], hill[1])
	_check(not server.hide_unseen and _sent(server, 1, 2), "filtre actif hors ligne")


## La caméra en réseau ne monte ni ne recule plus que ce que le filtre suppose.
func _test_camera() -> void:
	var player := Player.new()
	player.data = _data
	root.add_child(player)
	player._distance = 16.0
	for pitch: float in [1.0, 0.0, -0.25, -0.7, -1.35]:
		player._pitch.rotation.x = pitch
		player.online_camera = true
		var reach: float = player.camera_reach()
		var high := Player.PIVOT_HEIGHT + sin(-pitch) * reach
		_check(reach <= Rules.ONLINE_CAMERA_DISTANCE and high <= Visibility.HIGH_EYE + 0.001,
				"caméra en réseau : %.1f m de recul, %.1f m de haut" % [reach, high])
		player.online_camera = false
		_check(player.camera_reach() == 16.0, "hors ligne, le recul doit rester libre")
	player._distance = 5.0
	player.online_camera = true
	_check(player.camera_reach() == 5.0, "le recul par défaut est rogné")
	player.free()


## Budget épuisé : la paire la plus en retard passe la première, et une paire trop en
## retard est envoyée d'office.
func _test_budget(open: Array[Vector3], hill: Array[Vector3]) -> void:
	var server := _server("solo")
	var sim := server.sim
	var sight := Visibility.new()
	var f := sim.fighters
	_put(f[0], open[0])
	_put(f[1], open[1])
	_put(f[2], open[0])
	_put(f[3], open[1])
	sight.budget = 0
	sight.observe(sim)
	_check(sight.sees(sim, f[2], f[3]), "jamais jugée : envoyée") # demandée la première
	_wait(server, 0.1)
	sight.observe(sim)
	sight.sees(sim, f[0], f[1])
	sight.sees(sim, f[2], f[3])
	sight.budget = 1 # un seul jugement par tic
	sight.observe(sim)
	var old: Array = sight._pairs[3 * 4096 + 4]
	var young: Array = sight._pairs[1 * 4096 + 2]
	_check(old[2] and not young[2], "la paire en retard n'est pas servie la première")
	sight.observe(sim)
	_check(young[2], "l'autre paire n'est jamais servie")
	# Jugée cachée, puis plus de budget : attendue un peu, ensuite envoyée d'office.
	_put(f[0], hill[0])
	_put(f[1], hill[1])
	_wait(server, 10.0)
	sight.budget = Visibility.RAY_BUDGET
	sight.observe(sim)
	_check(not sight.sees(sim, f[0], f[1]), "paire cachée envoyée")
	sight.budget = 0
	_wait(server, Visibility.HIDDEN_RECHECK + 0.05)
	sight.observe(sim)
	_check(not sight.sees(sim, f[0], f[1]), "à peine en retard : envoyée")
	_wait(server, Visibility.MAX_LATE)
	sight.observe(sim)
	_check(sight.sees(sim, f[0], f[1]), "trop en retard et toujours retenue")


## Proche ou entendu ne vaut que dans un sens.
func _test_one_way(hill: Array[Vector3]) -> void:
	for case: String in ["accroupi", "cavalier", "musicien", "bruit"]:
		var server := _server("solo")
		var sim := server.sim
		var a := sim.fighters[0]
		var b := sim.fighters[1]
		# b est particulier ; « loud » : a l'entend, l'inverse est faux.
		var apart := 40.0
		_put(a, hill[0])
		match case:
			"accroupi":
				b.crouched = true
			"cavalier":
				apart = 55.0
				b.mount = Fighter.new()
			"musicien":
				apart = 70.0
				b.tune = 0
			"bruit":
				a.crouched = true
				apart = 30.0
				sim.events.append({"t": "attack", "id": 2, "weapon": "sword"})
		_put(b, hill[0] + Vector3(apart, -40.0, 0))
		var sight := Visibility.new()
		sight.observe(sim)
		# L'ordre compte : celui qui a droit d'abord, il ne doit rien ouvrir à l'autre.
		var heard_by := a
		var heard := b
		if case == "accroupi":
			heard_by = b
			heard = a
		_check(sight.sees(sim, heard_by, heard), "%s : devrait être entendu" % case)
		_check(not sight.sees(sim, heard, heard_by), "%s : le sens inverse fuit" % case)


## Le retour à l'église ne dit à personne où est le revenu.
func _test_revived() -> void:
	var server := _server("duo")
	var sim := server.sim
	sim.fighters[0].alive = false
	sim.revive(sim.fighters[0], sim.fighters[1], 0)
	var back: Array = sim.events.filter(func(e: Dictionary) -> bool: return e.t == "revived")
	_check(back.size() == 1 and not back[0].has("pos"), "« revived » donne la position")
