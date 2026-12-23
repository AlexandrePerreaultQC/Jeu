extends SceneTree
## Escalade : murs grimpés, toits praticables, endurance, refus du serveur, château
## imprenable, bots qui ne restent pas au pied d'un toit.
## godot --headless --fixed-fps 60 --path . -s tests/climb_test.gd -- --seed=1

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const Climbing := preload("res://src/game/climbing.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Player := preload("res://src/player/player.gd")
const IslandView := preload("res://src/world/island_view.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

var _errors := ErrorCounter.new()
var _checks := 0
var _failures := 0
var _seed := 1
var _data: IslandData
var _server: MatchServer


func _initialize() -> void:
	_run()


func _run() -> void:
	OS.add_logger(_errors)
	await process_frame
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			_seed = arg.substr(7).to_int()
	_data = IslandGenerator.generate(_seed)
	_test_server()
	_test_castle()
	_test_bots()
	await _test_player()
	print("RÉSUMÉ : île %d, %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_seed, _checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC île %d : %s" % [_seed, message])


# --- Scène d'essai -----------------------------------------------------------

## Deux combattants (le premier humain), sans créature, la trêve passée.
func _arena(humans := 2) -> MatchSim:
	_server = MatchServer.new()
	_server.start(_data, 1, humans)
	var sim := _server.sim
	for c in sim.population.list:
		c.alive = false
		c.span_ticks = 0
	sim.population._cells.clear()
	for f in sim.fighters:
		f.alive = f.id <= 2
	sim.tick = roundi(100.0 / Rules.TICK)
	sim.time = 100.0
	return sim


## Un point au pied du mur « side » (1 : +z, -1 : -z) d'un bâtiment de cette sorte,
## dehors et libre, avec la direction vers le mur. {} s'il n'y en a pas.
func _foot(sim: MatchSim, kind: String) -> Dictionary:
	for b in _data.buildings:
		if b.kind != kind:
			continue
		var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
		for side: float in [-1.0, 1.0]:
			# Décalé de la porte et des meubles : un pan de mur plein.
			var at: Vector3 = xf * Vector3(b.size.x * 0.3, 0, side * (b.size.z * 0.5 + 0.45))
			var back: Vector3 = xf * Vector3(b.size.x * 0.3, 0, side * (b.size.z * 0.5 + 2.0))
			if sim.ground.is_free(back.x, back.z) and sim.ground.is_free(at.x, at.z) \
					and absf(_data.height_at(at.x, at.z) - b.pos.y) < 0.4:
				var toward: Vector3 = xf.basis * Vector3(0, 0, -side)
				return {"b": b, "xf": xf, "toward": toward,
						"at": Vector3(at.x, sim.ground.ground_y(at.x, at.z), at.z),
						"back": Vector3(back.x, sim.ground.ground_y(back.x, back.z), back.z)}
	return {}


func _claim(sim: MatchSim, f: Fighter, to: Vector3) -> bool:
	f.intent.has_claim = true
	f.intent.claim = to
	sim.step()
	return f.pos == to


## Monte droit le long du mur tant que le serveur accepte ; rend la hauteur atteinte.
func _rise(sim: MatchSim, f: Fighter, top: float) -> float:
	for k in 400:
		if f.pos.y >= top:
			break
		if not _claim(sim, f, f.pos + Vector3.UP * Rules.CLIMB_SPEED * Rules.TICK):
			break
	return f.pos.y


# --- Serveur -----------------------------------------------------------------

func _test_server() -> void:
	var sim := _arena()
	var a := sim.fighters[0]
	sim.fighters[1].pos = Vector3(800, 0, 800)
	var foot := _foot(sim, "town_wall")
	_check(not foot.is_empty(), "aucune muraille à essayer")
	if foot.is_empty():
		return
	var top: float = foot.b.pos.y + foot.b.size.y
	a.intent.aim = foot.toward

	a.pos = foot.at
	_check(_rise(sim, a, top) < a.pos.y + 0.1 and a.pos.y <= foot.at.y + Rules.JUMP_ALLOW + 0.2,
			"on s'élève sans grimper : %.1f m" % (a.pos.y - foot.at.y))

	a.pos = foot.at
	a.stamina = Rules.MAX_STAMINA
	a.intent.climb = true
	var reached := _rise(sim, a, top + 0.3)
	_check(reached >= top, "muraille non gravie : %.1f m sur %.1f" % [reached - foot.at.y, top - foot.at.y])
	_check(a.stamina < Rules.MAX_STAMINA - 10.0 and a.climbing, "grimper ne coûte rien (%.0f)" % a.stamina)
	# Debout sur le mur, sans grimper : accepté, et le souffle revient.
	a.intent.climb = false
	var over: Vector3 = foot.at + (foot.toward as Vector3) * 1.0
	_check(_claim(sim, a, Vector3(over.x, top, over.z)), "on ne tient pas sur la muraille")
	var before := a.stamina
	for k in 40:
		_claim(sim, a, a.pos)
	_check(absf(a.pos.y - top) < 0.01 and not a.climbing and a.stamina > before and not 1 in sim.refused,
			"debout sur la muraille : refusé ou pas de repos")

	# Plus de souffle en route : on ne monte plus, on ne peut que retomber.
	a.pos = foot.at
	a.intent.climb = true
	a.stamina = 6.0
	a.winded = false
	reached = _rise(sim, a, top)
	_check(reached < top and a.winded, "à bout de souffle, on monte encore (%.1f m)" % (reached - foot.at.y))
	_check(_claim(sim, a, foot.at), "retomber est refusé")

	# Pas de vol stationnaire ni de marche en l'air.
	a.pos = foot.at
	a.stamina = Rules.MAX_STAMINA
	a.winded = false
	_rise(sim, a, top)
	a.intent.climb = false
	var away: Vector3 = -(foot.toward as Vector3)
	var level := a.pos.y
	var walked := 0.0
	for k in 60:
		if _claim(sim, a, a.pos + away * Rules.WALK_SPEED * Rules.TICK):
			walked += Rules.WALK_SPEED * Rules.TICK
	_check(walked < 7.0 and a.pos.y == level, "marche en l'air : %.1f m" % walked)

	# En selle, pas d'escalade.
	var horse := sim.population._add(sim, "horse", Vector2(foot.at.x, foot.at.z), 500, -1)
	a.pos = foot.at
	a.mount = horse
	horse.rider = a.id
	a.intent.climb = true
	a.stamina = Rules.MAX_STAMINA
	reached = _rise(sim, a, top)
	_check(reached <= foot.at.y + Rules.JUMP_ALLOW + 0.2 and not a.climbing, "à cheval, on grimpe")

	# Les arbres ne se grimpent pas.
	var climbing := sim.ground.climbing
	for t in _data.trees:
		if t.kind == "oak":
			_check(climbing.wall_near(t.pos + Vector3(0.6, 0.5, 0)).is_empty()
					or _data.buildings.any(func(b: Dictionary) -> bool: return b.pos.distance_to(t.pos) < 12.0),
					"un arbre se grimpe")
			break


# --- Château -----------------------------------------------------------------

func _test_castle() -> void:
	var sim := _arena()
	var a := sim.fighters[0]
	sim.fighters[1].pos = Vector3(800, 0, 800)
	var climbing := sim.ground.climbing
	# Aucun mur du château ne s'accroche, aucun voisin grimpable n'en approche.
	var held := 0
	var nearest := INF
	for b in _data.buildings:
		var out := maxf(absf(b.pos.x), absf(b.pos.z))
		if b.kind in Rules.CLIMBABLE:
			nearest = minf(nearest, out - Vector2(b.size.x, b.size.z).length() * 0.5)
		if not b.kind.begins_with("castle"):
			continue
		var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
		for x in range(-6, 7):
			for side: float in [-1.0, 1.0]:
				for y: float in [0.5, 3.0, 8.0]:
					var p: Vector3 = xf * Vector3(x / 12.0 * b.size.x, y, side * (b.size.z * 0.5 + 0.45))
					held += int(not climbing.wall_near(p).is_empty())
	_check(held == 0, "%d prise(s) sur le château" % held)
	_check(nearest > IslandData.CASTLE_HALF + Rules.CASTLE_KEEP_OUT + 20.0,
			"un bâtiment grimpable à %.0f m du centre" % nearest)

	# Un tricheur qui demande à grimper, à chaque mètre de chaque rempart.
	var half := IslandData.CASTLE_HALF
	var entered := 0
	var highest := 0.0
	for side in 4:
		var turn := Basis(Vector3.UP, side * PI * 0.5)
		for x in range(-60, 61, 6):
			var start: Vector3 = turn * Vector3(x, 0, half + 2.6)
			start.y = sim.ground.ground_y(start.x, start.z)
			a.pos = start
			a.stamina = Rules.MAX_STAMINA
			a.winded = false
			a.intent.climb = true
			a.intent.aim = turn * Vector3.FORWARD
			highest = maxf(highest, _rise(sim, a, start.y + 25.0) - start.y)
			for k in 30:
				_claim(sim, a, a.pos + turn * Vector3(0, 0, -0.3))
			entered += int(maxf(absf(a.pos.x), absf(a.pos.z)) < half)
	_check(entered == 0, "%d entrée(s) au château fermé" % entered)
	_check(highest <= Rules.JUMP_ALLOW + 0.3, "on s'élève de %.1f m contre le château" % highest)

	# Arrivé de haut (depuis un toit voisin) : ni au-dessus des murs, ni dedans.
	var high := Vector3(0, _data.castle_y + 14.0, half + Rules.CASTLE_KEEP_OUT + 0.2)
	a.pos = high
	a.air_ceiling = high.y
	a.air_time = 0.0
	_check(not _claim(sim, a, high + Vector3(0, 0, -0.4)), "les abords du château se survolent")
	a.pos = Vector3(0, _data.castle_y + 14.0, half + 0.1)
	a.air_ceiling = a.pos.y
	a.air_time = 0.0
	_check(not _claim(sim, a, a.pos + Vector3(0, 0, -0.3)), "les remparts se franchissent d'en haut")


# --- Bots --------------------------------------------------------------------

func _test_bots() -> void:
	var sim := _arena(1)
	var a := sim.fighters[0]
	var bot := sim.fighters[1]
	bot.weapons = ["sword", ""]
	a.weapons = ["", ""]
	var foot := _foot(sim, "house")
	if foot.is_empty():
		_check(false, "aucune maison à essayer")
		return
	var b: Dictionary = foot.b
	var ridge: Vector3 = foot.xf * Vector3(0, b.size.y + b.size.z * 0.5 * 0.85 + 0.2, 0)
	bot.pos = foot.back
	bot.last_hurt_by = a.id
	bot.last_hurt_time = sim.time
	var brain_mode := 0
	var still := 0
	sim.loot.clear() # sinon il trouve un arc en chemin, et s'en sert, à raison
	sim._loot_cells.clear()
	var last := bot.pos
	var fighting := 0
	for k in 600:
		a.pos = ridge
		_server.tick()
		var brain: RefCounted = _server.bots.brains[bot.id]
		fighting += int(brain._enemy == a)
		brain_mode = brain.mode
		if k % 100 == 99:
			still += int(Vector2(bot.pos.x - last.x, bot.pos.z - last.z).length() < 1.0)
			last = bot.pos
	_check(fighting == 0, "le bot à l'épée vise encore le joueur perché (%d tics)" % fighting)
	_check(still < 4, "le bot reste planté au pied de la maison (mode %d)" % brain_mode)
	# Avec un arc et le joueur en vue, il le prend pour cible.
	sim.tick = 2000
	sim.time = 100.0
	bot.weapons = ["bow", ""]
	bot.active_slot = 0
	bot.arrows = 20
	bot.pos = foot.back + (foot.back - foot.at).normalized() * 8.0
	bot.last_hurt_time = sim.time
	var aimed := false
	for k in 100:
		a.pos = ridge
		_server.tick()
		aimed = aimed or _server.bots.brains[bot.id]._enemy == a
	_check(aimed, "le bot à l'arc ignore le joueur perché")


# --- Joueur, avec les vraies collisions --------------------------------------

func _test_player() -> void:
	var view := IslandView.new()
	root.add_child(view)
	view.build(_data)
	var sim := _arena()
	sim.fighters[1].pos = Vector3(800, 0, 800)
	var player := Player.new()
	player.local_control = false
	player.data = _data
	root.add_child(player)
	for kind: String in Rules.CLIMBABLE:
		var foot := _foot(sim, kind)
		_check(not foot.is_empty(), "%s : rien à essayer" % kind)
		if not foot.is_empty():
			await _climb(sim, player, kind, foot)
	# Contre le rempart du château, Espace ne fait que sauter.
	var half := IslandData.CASTLE_HALF
	var start := Vector3(30, _data.castle_y, half + 3.0)
	player.place(start + Vector3.UP * 0.1, Vector3(30, _data.castle_y, 0))
	var highest := 0.0
	for frame in 240:
		player.set_intent(Vector3.FORWARD, true, false)
		await physics_frame
		highest = maxf(highest, player.global_position.y - _data.castle_y)
	_check(highest < 2.0 and player.global_position.z > half, "rempart gravi : %.1f m" % highest)
	player.queue_free()
	view.queue_free()


## Espace et avant contre le mur, comme en jeu, le serveur jugeant chaque position.
func _climb(sim: MatchSim, player: Player, kind: String, foot: Dictionary) -> void:
	var a := sim.fighters[0]
	a.pos = foot.at
	a.stamina = Rules.MAX_STAMINA
	a.winded = false
	a.air_ceiling = 0.0
	a.intent.aim = foot.toward
	var b: Dictionary = foot.b
	var wall: float = b.pos.y + b.size.y
	player.place(foot.at + Vector3.UP * 0.05, foot.at + (foot.toward as Vector3) * 10.0)
	for i in 3:
		await physics_frame
	var refused := 0
	var climbed := false
	var up := false
	var frames := 0
	while frames < 900 and not up:
		var local: Vector3 = foot.xf.affine_inverse() * player.global_position
		var inside: bool = absf(local.x) < b.size.x * 0.5 and absf(local.z) < b.size.z * 0.5 - 0.3
		up = inside and player.global_position.y >= wall - 0.1 and player.is_on_floor()
		# On lâche tout une fois le rebord passé : sinon on enjambe la muraille.
		var over: bool = inside and player.global_position.y >= wall
		player.set_intent(Vector3.ZERO if over else foot.toward, not over, false)
		await physics_frame
		frames += 1
		climbed = climbed or player.climbing
		if frames % 3 == 0:
			a.intent.climb = player.climbing
			a.intent.has_claim = true
			a.intent.claim = player.global_position
			sim.step()
			refused += int(a.id in sim.refused)
	_check(climbed and up, "%s : on n'arrive pas en haut (%.1f m sur %.1f)" % [
			kind, player.global_position.y - b.pos.y, b.size.y])
	_check(refused == 0, "%s : %d position(s) d'escalade refusée(s)" % [kind, refused])
	# Et l'on y reste : mur ou toit praticable.
	for i in 90:
		player.set_intent(Vector3.ZERO, false, false)
		await physics_frame
		if i % 3 == 0:
			a.intent.climb = false
			a.intent.has_claim = true
			a.intent.claim = player.global_position
			sim.step()
			refused += int(a.id in sim.refused)
	_check(player.global_position.y >= wall - 0.3 and refused == 0,
			"%s : on glisse du sommet (%.1f m, %d refus)" % [kind, player.global_position.y - b.pos.y, refused])
