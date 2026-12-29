extends SceneTree
## La montée du dragon, sur chacune de ses montagnes : le vrai personnage, avec ses collisions, gagne le sommet
## de colonne en colonne entre deux rafales, puis redescend, sans un refus du serveur ; qui les ignore est
## ramené en bas, sans refus non plus. Il bute contre la porte close, court et saute autour des pierres, de la
## placette au sommet, et saute dans le vide ; par la falaise, personne n'entre sur le plateau.
## godot --headless --fixed-fps 60 --path . -s tests/climb_test.gd -- [--seed=1]

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const Fighter := preload("res://src/game/fighter.gd")
const Player := preload("res://src/player/player.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const DragonCatalog := preload("res://src/world/dragon_catalog.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const DragonWind := preload("res://src/world/dragon_wind.gd")
const DragonQuest := preload("res://src/game/dragon_quest.gd")
const DragonSiteView := preload("res://src/view/dragon_site_view.gd")
const DragonHunt := preload("res://src/bots/dragon_hunt.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const PEAKS := [1, 3, 4]     ## une île par montagne
const LATE := 0.25           ## s : l'horloge d'un joueur retarde d'autant sur celle du serveur
const PATIENT := 110.0       ## s pour monter, au plus
const RASH := 45.0           ## s que s'entête celui qui ignore les rafales
const STONES := 10           ## pierres de la montagne que l'on longe, de la placette au sommet
const RUNS := 3              ## courses par pierre
const RUSH := 40             ## positions envoyées par course
const LEAPS := 8             ## sauts dans le vide, du bord du plateau et de la corniche
const FALL := 160            ## positions envoyées par saut dans le vide

var _errors := ErrorCounter.new()
var _failures := 0
var _refused := 0
var _sent := 0


func _initialize() -> void:
	_run()


func _check(ok: bool, what: String) -> void:
	if not ok:
		_failures += 1
		print("ÉCHEC : ", what)


func _run() -> void:
	OS.add_logger(_errors)
	await process_frame
	var seeds: Array = PEAKS
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seeds = [arg.substr(7).to_int()]
	for seed_value: int in seeds:
		await _climb(seed_value)
	print("RÉSUMÉ : %d position(s) honnêtes, %d refusée(s), %d échec(s), %d erreur(s) de script" % [
			_sent, _refused, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _climb(seed_value: int) -> void:
	var data := IslandGenerator.generate(seed_value)
	var view := IslandView.new()
	root.add_child(view)
	view.build(data)
	var sim := MatchSim.new()
	sim.setup(data, 1, 1)
	for c in sim.population.list:
		c.alive = false
	sim.population._cells.clear()
	for other in sim.fighters.slice(1):
		other.alive = false
	var site: Dictionary = data.dragon
	var where := "île %d (%s)" % [seed_value, site.layout]
	_refused = 0
	await _at_the_gate(sim, data, where)
	sim.dragon.open(sim)
	await _around_stones(sim, data)
	_check(_refused == 0, "%s : à la porte ou autour des pierres, %d position(s) honnêtes refusées" % [where, _refused])
	_refused = 0
	await _off_the_edge(sim, data, where)
	_check(_refused == 0, "%s : en sautant dans le vide, %d position(s) honnêtes refusées" % [where, _refused])
	_refused = 0

	var up := await _walk(sim, data, -1, true, PATIENT)
	_check(up.done, "%s : on n'arrive pas au sommet en %.0f s (%s)" % [where, PATIENT, up.at])
	_check(up.blown < 3.0, "%s : prudent, on est quand même emporté %.1f s" % [where, up.blown])
	var down := await _walk(sim, data, 1, true, PATIENT)
	_check(down.done, "%s : on n'arrive pas en bas (%s)" % [where, down.at])
	var rash := await _walk(sim, data, -1, false, RASH)
	_check(not rash.done and rash.blown > 4.0, "%s : on monte sans s'abriter (emporté %.1f s, %s)" % [where, rash.blown, rash.at])
	_check(_refused == 0, "%s : %d position(s) honnêtes refusées" % [where, _refused])
	var climbed := _by_the_cliff(sim, site)
	_check(climbed == 0, "%s : %d entrée(s) par la falaise" % [where, climbed])
	print("%s : montée en %.0f s, descente en %.0f s ; en ignorant les rafales, emporté %.0f s sur %.0f, au mieux à %.0f m du sommet"
			% [where, up.seconds, down.seconds, rash.blown, rash.seconds, rash.best])
	view.free()
	await process_frame


## Le vrai personnage suit la corniche, vers le haut (-1) ou vers le bas (1). « careful » : comme les joueurs
## automatiques (dragon_hunt.gd), d'un abri au suivant ; sinon tout droit, en courant et en sautant.
func _walk(sim: MatchSim, data: IslandData, way: int, careful: bool, limit: float) -> Dictionary:
	var site: Dictionary = data.dragon
	var f := sim.fighters[0]
	var start := DragonPlan.point(site, float(site.foot) + 2.0, 0.0) if way < 0 else (site.pos as Vector2) + Vector2(0.0, 6.0)
	var player := await _put(sim, data, start, site.pos)
	var guide := DragonHunt.new()
	guide.step = DragonHunt.Step.CLIMB if way < 0 else DragonHunt.Step.DOWN
	guide._ledge = way
	var out := {"done": false, "seconds": 0.0, "blown": 0.0, "best": INF, "at": ""}
	var ticks := 0
	while out.seconds < limit and not out.done:
		if careful:
			sim.time -= LATE # il juge les rafales d'après sa propre horloge
			guide.steer(sim, f)
			sim.time += LATE
		else:
			_charge(site, f)
		player.combat = {"weapons": ["", ""], "slot": 0, "arrows": 0, "stamina": f.stamina, "shield": 0, "windup": 0.0,
				"stagger": 0.0, "recover": 0.0, "roll_left": 0.0, "cooldown": 0.0, "hp": Rules.MAX_HP, "boots": 0}
		out.blown += await _move(sim, player, not careful and ticks % 25 == 0)
		ticks += 1
		out.seconds += Rules.TICK
		var here := DragonPlan.locate(site, Vector2(player.global_position.x, player.global_position.z))
		out.at = "s %.1f écart %.1f y %.1f" % [here.x, here.y, player.global_position.y]
		if here.x >= 0.0:
			out.best = minf(out.best, here.x)
		out.done = DragonPlan.on_plateau(site, player.global_position) if way < 0 else here.x > float(site.foot) - 2.0
	player.queue_free()
	await physics_frame
	return out


## Le vrai personnage, posé là et connu du serveur.
func _put(sim: MatchSim, data: IslandData, at: Vector2, toward: Vector2) -> Player:
	var f := sim.fighters[0]
	var foot := Vector3(at.x, sim.ground.ground_y(at.x, at.y) + 0.2, at.y)
	var player := Player.new()
	player.local_control = false
	player.data = data
	root.add_child(player)
	player.place(foot, Vector3(toward.x, foot.y, toward.y))
	player.clock = sim.time - LATE
	for i in 10:
		await physics_frame
	f.pos = player.global_position
	f.stamina = Rules.MAX_STAMINA
	f.leap_left = 0.0
	sim._budget.erase(f.id)
	sim._footing.erase(f.id)
	# Le grand saut est annoncé au serveur, comme par le vrai client.
	player.action_requested.connect(func(action: String, angle: int) -> void:
		if action == "jump":
			f.intent.jump = true
			f.intent.jump_dir = Vector3.ZERO if angle < 0 else Vector3.FORWARD.rotated(Vector3.UP, deg_to_rad(angle)))
	return player


## Un tic : il fait ce que veut « f.intent », le serveur reçoit sa position et la juge. Rend le temps (s) où la
## rafale l'emportait.
func _move(sim: MatchSim, player: Player, jumps: bool) -> float:
	var f := sim.fighters[0]
	var blown := 0.0
	for i in 3:
		player.clock = sim.time - LATE + i / 60.0
		player.set_intent(f.intent.move_dir, jumps and i == 0, f.intent.run)
		await physics_frame
		blown += float(player.blown) / 60.0
	f.intent.has_claim = true
	f.intent.claim = player.global_position
	f.hp = Rules.MAX_HP
	sim.refused.clear()
	sim.step()
	_sent += 1
	if f.id in sim.refused:
		_refused += 1
		if _refused < 6:
			var site: Dictionary = sim.data.dragon
			var to := player.global_position
			print("refus : de %s à %s, sommet %s et %s, porte %s et %s, souffle %s" % [f.pos, to, DragonPlan.at_top(site, f.pos),
					DragonPlan.at_top(site, to), DragonPlan.beyond_gate(site, f.pos), DragonPlan.beyond_gate(site, to), player.blown])
		f.pos = player.global_position # pour juger la suite
	return blown


## Il court d'ici vers là, en sautant de temps en temps ; « turn » : ce qu'il tourne à mi-course (radians).
func _rush(sim: MatchSim, data: IslandData, at: Vector2, toward: Vector2, turn: float, count := RUSH) -> Vector3:
	var f := sim.fighters[0]
	var player := await _put(sim, data, at, toward)
	var way := at.direction_to(toward)
	for k in count:
		var go := way if k < RUSH / 2 else way.rotated(turn)
		f.intent.move_dir = Vector3(go.x, 0.0, go.y)
		f.intent.aim = f.intent.move_dir
		f.intent.run = true
		f.stamina = Rules.MAX_STAMINA
		player.combat = {"weapons": ["", ""], "slot": 0, "arrows": 0, "stamina": f.stamina, "shield": 0, "windup": 0.0,
				"stagger": 0.0, "recover": 0.0, "roll_left": 0.0, "cooldown": 0.0, "hp": Rules.MAX_HP, "boots": 0}
		await _move(sim, player, k % 13 == 7)
	var reached := player.global_position
	player.queue_free()
	await physics_frame
	return reached


## Porte close : il a beau courir et sauter contre elle, il ne passe pas.
func _at_the_gate(sim: MatchSim, data: IslandData, where: String) -> void:
	var site: Dictionary = data.dragon
	var client := MatchClient.new()
	client.dragon = {"s": DragonQuest.SEALED, "lit": 0, "egg": 0}
	var view := DragonSiteView.new()
	root.add_child(view)
	view.setup(data, client)
	for side: float in [-1.0, 0.0, 1.0]:
		var across := side * (DragonCatalog.RAMP_HALF - 1.0)
		var reached := await _rush(sim, data, DragonPlan.point(site, float(site.foot) + 4.0, across),
				DragonPlan.point(site, float(site.foot) - 12.0, across), side * 0.6)
		_check(not DragonPlan.beyond_gate(site, reached), "%s : on passe la porte close (écart %.1f)" % [where, across])
	view.free()


## Du bord du plateau, tout autour, puis de la corniche : il court, saute et tombe jusqu'en bas.
func _off_the_edge(sim: MatchSim, data: IslandData, where: String) -> void:
	var site: Dictionary = data.dragon
	var fell := 0
	for k in LEAPS:
		var from := (site.pos as Vector2) + Vector2.from_angle(TAU * k / LEAPS) * (DragonCatalog.PLATEAU - 6.0)
		var out := (site.pos as Vector2).direction_to(from)
		if k % 2 == 1:
			var s := 12.0 + 14.0 * k
			from = DragonPlan.point(site, s, 0.0)
			out = from.direction_to(DragonPlan.point(site, s, DragonCatalog.RAMP_HALF))
		if not sim.ground.is_free(from.x, from.y):
			continue
		var start: float = sim.ground.ground_y(from.x, from.y)
		var reached := await _rush(sim, data, from, from + out * 10.0, 0.0, FALL)
		fell += int(reached.y < start - 12.0)
	_check(fell >= LEAPS / 4, "%s : on ne tombe du bord que %d fois sur %d" % [where, fell, LEAPS])


## Autour des pierres, de la placette au sommet : contre elles, dessus, et jusqu'au bord du vide.
func _around_stones(sim: MatchSim, data: IslandData) -> void:
	var f := sim.fighters[0]
	f.pos = Vector3(data.dragon.pos.x, data.dragon.y, data.dragon.pos.y)
	sim.dragon.claim_ok(sim, f, f.pos) # il est passé par le sommet : les pierres de son bord ne s'atteignent que de là
	var stones := data.buildings.filter(func(b: Dictionary) -> bool: return b.kind == DragonCatalog.SOLID)
	for n in STONES:
		var b: Dictionary = stones[n * stones.size() / STONES]
		var middle := Vector2(b.pos.x, b.pos.z)
		var reach: float = Vector2(b.size.x, b.size.z).length() * 0.5 + 2.0
		for k in RUNS:
			var from := middle + Vector2.from_angle(n + TAU * k / RUNS) * reach
			if sim.ground.is_free(from.x, from.y) and data.slope_at(from.x, from.y) < 0.8:
				await _rush(sim, data, from, middle, 1.2 if k % 2 == 0 else -1.2)


## Droit vers le haut, sans regarder venir les rafales ; il contourne quand même les colonnes.
func _charge(site: Dictionary, f: Fighter) -> void:
	var here := DragonPlan.locate(site, Vector2(f.pos.x, f.pos.z))
	if here.x < 0.0:
		here = Vector2(site.foot, 0.0)
	var next := DragonHunt.round_columns(here, Vector2(here.x - DragonHunt.LOOK, 0.0))
	var to := Vector2(f.pos.x, f.pos.z).direction_to(DragonPlan.point(site, next.x, next.y))
	f.intent.move_dir = Vector3(to.x, 0.0, to.y)
	f.intent.aim = f.intent.move_dir
	f.intent.run = true
	f.stamina = Rules.MAX_STAMINA


## Par la falaise, de tout autour, en montant par petits pas : combien entrent.
func _by_the_cliff(sim: MatchSim, site: Dictionary) -> int:
	var f := sim.fighters[0]
	var climbed := 0
	for k in 72:
		var out := Vector2.from_angle(k * TAU / 72.0)
		var r := 44.0
		var p: Vector2 = site.pos + out * r
		if DragonPlan.beyond_gate(site, Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y)):
			continue
		f.pos = Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y)
		sim._footing.erase(f.id)
		while r > 10.0:
			r -= 0.25
			p = site.pos + out * r
			var claim := Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y)
			# La corniche, en passant, est un chemin permis : ce cas-là ne juge pas la falaise.
			if DragonPlan.beyond_gate(site, claim) and not DragonPlan.on_plateau(site, claim):
				break
			sim._budget[f.id] = 100.0
			if not sim.dragon.claim_ok(sim, f, claim):
				break
			f.pos = claim
			if DragonPlan.on_plateau(site, claim):
				climbed += 1
				break
	return climbed
