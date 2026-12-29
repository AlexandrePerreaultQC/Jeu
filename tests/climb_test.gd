extends SceneTree
## La montée du dragon, sur chacune de ses montagnes : le vrai personnage, avec ses collisions, gagne le sommet
## de colonne en colonne entre deux rafales, puis redescend, sans un refus du serveur ; qui les ignore est
## ramené en bas, sans refus non plus. Il bute contre la porte close, court et saute autour des pierres, de la
## placette au sommet ; ils sautent dans le vide de partout, et ressortent des creux de la roche. Par la falaise,
## personne n'entre sur le plateau.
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
const CREW := 48             ## joueurs à la fois : ceux qui sautent dans le vide, ceux qui sortent des creux
const HOLDS := [16, 45, 90]  ## tics où ils courent, par fournée : qui s'arrête tôt tombe au ras de la paroi
const FALL := 200            ## tics d'une fournée, le temps de tomber et de se poser
const HOLES := 96            ## creux de la roche où l'on pose quelqu'un : les plus encaissés
const RIM := 3.0             ## ce qu'on regarde autour d'un creux pour le dire encaissé (m)
const AWAY := 6.0            ## vu d'en haut, on en est sorti à cette distance (m) : un bond sur place ne compte pas
const TRY := 15              ## tics passés à courir et à sauter vers un côté, avant d'essayer le suivant
const TRIES := 40            ## côtés essayés, au plus, avant de le dire pris
const BROW := Vector2(3.0, 9.0) ## sous le sommet de tant à tant de mètres : le rebord où l'on tombe du plateau
const HOPS := 300            ## tics passés à sauter sur place au pied de sa falaise

var _errors := ErrorCounter.new()
var _failures := 0
var _refused := 0
var _barred := 0   ## refusés parce qu'ils allaient grimper au sommet par la falaise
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
	sim.setup(data, 1, CREW)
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
	_barred = 0
	await _off_the_edge(sim, data, where)
	_check(_refused + _barred == 0, "%s : en sautant dans le vide, %d position(s) honnêtes refusées" % [where, _refused + _barred])
	_refused = 0
	var holes := _holes(data)
	_check(holes.size() >= HOLES, "%s : %d creux seulement" % [where, holes.size()])
	var brow := holes.filter(func(p: Vector2) -> bool: return _under_brow(data, p))
	await _out_of_holes(sim, data, where, holes.slice(0, HOLES))
	await _out_of_holes(sim, data, where + ", sous le bord du sommet", brow)
	_check(_refused == 0, "%s : dans les creux de la roche, %d position(s) honnêtes refusées" % [where, _refused])
	await _at_the_cliff(sim, data, where, brow)
	_refused = 0
	for other in sim.fighters.slice(1):
		other.alive = false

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
	var player := _new_player(sim, data, sim.fighters[0], at, toward)
	for i in 10:
		await physics_frame
	sim.fighters[0].pos = player.global_position
	return player


func _new_player(sim: MatchSim, data: IslandData, f: Fighter, at: Vector2, toward: Vector2) -> Player:
	var foot := Vector3(at.x, sim.ground.ground_y(at.x, at.y) + 0.2, at.y)
	var player := Player.new()
	player.local_control = false
	player.data = data
	root.add_child(player)
	player.place(foot, Vector3(toward.x, foot.y, toward.y))
	player.clock = sim.time - LATE
	f.pos = foot
	f.alive = true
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


## Tous à la fois, un tic : chacun fait ce que veut son intention, le serveur juge les positions ; refusé, un joueur
## est remis où le serveur le croit, comme dans une vraie partie.
func _move_all(sim: MatchSim, crew: Array[Player], jumps: bool) -> void:
	for i in 3:
		for n in crew.size():
			var f := sim.fighters[n]
			crew[n].clock = sim.time - LATE + i / 60.0
			crew[n].set_intent(f.intent.move_dir, jumps and i == 0, f.intent.run)
		await physics_frame
	for n in crew.size():
		var f := sim.fighters[n]
		f.intent.has_claim = true
		f.intent.claim = crew[n].global_position
		f.hp = Rules.MAX_HP
		f.stamina = Rules.MAX_STAMINA
	sim.refused.clear()
	sim.step()
	_sent += crew.size()
	for n in crew.size():
		var f := sim.fighters[n]
		if f.id in sim.refused:
			if DragonPlan.at_top(sim.data.dragon, crew[n].global_position) and not sim.dragon.claim_ok(sim, f, crew[n].global_position):
				_barred += 1
			else:
				_refused += 1
			if _refused > 0 and _refused < 6:
				print("refus : de %s à %s, à %.1f m du sol" % [f.pos, crew[n].global_position,
						crew[n].global_position.y - sim.ground.ground_y(crew[n].global_position.x, crew[n].global_position.z)])
			crew[n].global_position = f.pos + Vector3.UP * 0.1
			crew[n].velocity = Vector3.ZERO


func _aim(f: Fighter, way: Vector2, runs: bool) -> void:
	f.intent.move_dir = Vector3(way.x, 0.0, way.y) if runs else Vector3.ZERO
	f.intent.aim = Vector3(way.x, 0.0, way.y)
	f.intent.run = runs


## Du bord du plateau, tout autour, et de la corniche : ils courent, sautent et tombent jusqu'en bas.
func _off_the_edge(sim: MatchSim, data: IslandData, where: String) -> void:
	var site: Dictionary = data.dragon
	var leaps := 0
	var fell := 0
	for turn in HOLDS.size():
		var crew: Array[Player] = []
		var ways: Array[Vector2] = []
		var starts: Array[float] = []
		var part := float(turn) / HOLDS.size()
		for k in CREW:
			var out := Vector2.from_angle(TAU * (k + part) / CREW)
			var from := (site.pos as Vector2) + out * (DragonCatalog.PLATEAU - 6.0)
			if k % 3 == 2:
				var s := 10.0 + (float(site.foot) - 20.0) * (k + part) / CREW
				from = DragonPlan.point(site, s, 0.0)
				out = from.direction_to(DragonPlan.point(site, s, DragonCatalog.RAMP_HALF))
			if sim.ground.is_free(from.x, from.y):
				crew.append(_new_player(sim, data, sim.fighters[crew.size()], from, from + out * 10.0))
				ways.append(out)
				starts.append(crew[-1].global_position.y)
		for t in FALL:
			for n in crew.size():
				_aim(sim.fighters[n], ways[n], t < HOLDS[turn])
			await _move_all(sim, crew, t == 14)
		for n in crew.size():
			fell += int(crew[n].global_position.y < starts[n] - 12.0)
			crew[n].queue_free()
		leaps += crew.size()
		await physics_frame
	_check(leaps > 50 and fell * 4 >= leaps, "%s : on ne tombe du bord que %d fois sur %d" % [where, fell, leaps])
	print("%s : %d sauts, %d chutes" % [where, leaps, fell])


## Au fond de ces creux de la roche : en courant et en sautant de tous côtés, chacun en ressort.
func _out_of_holes(sim: MatchSim, data: IslandData, where: String, holes: Array) -> void:
	var stuck := 0
	for first in range(0, holes.size(), CREW):
		var crew := await _settled(sim, data, holes.slice(first, first + CREW))
		var starts: Array[Vector3] = []
		var out := {} # ceux qui en sont sortis
		for player in crew:
			starts.append(player.global_position)
		for t in TRY * TRIES:
			for n in crew.size():
				_aim(sim.fighters[n], Vector2.from_angle(TAU * float(((t / TRY) * 7 + n) % 16) / 16.0), not out.has(n))
				if Vector2(crew[n].global_position.x - starts[n].x, crew[n].global_position.z - starts[n].z).length() > AWAY:
					out[n] = true
			if out.size() == crew.size():
				break
			await _move_all(sim, crew, t % TRY == 2 or t % TRY == 9)
		for n in crew.size():
			if not out.has(n):
				stuck += 1
				print("%s : pris en %s, à %.0f m du milieu" % [where, starts[n], Vector2(starts[n].x, starts[n].z).distance_to(data.dragon.pos)])
			crew[n].queue_free()
		await physics_frame
	_check(stuck == 0, "%s : on reste pris dans %d creux sur %d" % [where, stuck, holes.size()])


## Des joueurs posés là depuis assez longtemps pour que le serveur ne les dise plus tombés du sommet.
func _settled(sim: MatchSim, data: IslandData, spots: Array) -> Array[Player]:
	var crew: Array[Player] = []
	for at: Vector2 in spots:
		crew.append(_new_player(sim, data, sim.fighters[crew.size()], at, at + Vector2.RIGHT))
	for i in 60: # posé contre la roche, il s'en écarte d'abord
		await physics_frame
	for n in crew.size():
		var f := sim.fighters[n]
		f.pos = crew[n].global_position
		sim._footing.erase(f.id)
		sim.dragon._topped.erase(f.id)
	return crew


## Le rebord où finit qui tombe du plateau, hors du sentier.
func _under_brow(data: IslandData, p: Vector2) -> bool:
	var site: Dictionary = data.dragon
	var y := data.surface_at(p.x, p.y)
	return p.distance_to(site.pos) < DragonCatalog.PLATEAU + DragonPlan.TOP_RIM and y > site.y - BROW.y and y < site.y - BROW.x \
			and not DragonPlan.beyond_gate(site, Vector3(p.x, y, p.y))


## Au pied de la falaise du sommet, on saute sur place : plus haut que le bord, sans jamais être retenu en l'air.
func _at_the_cliff(sim: MatchSim, data: IslandData, where: String, brow: Array) -> void:
	# Ailleurs que sur les Orgues, la falaise tombe presque partout tout droit : il n'y a guère de rebord à son pied.
	_check(brow.size() >= CREW or data.dragon.layout != "orgues", "%s : %d creux seulement sous le bord du sommet" % [where, brow.size()])
	var crew := await _settled(sim, data, brow.slice(0, CREW))
	_refused = 0
	_barred = 0
	for t in HOPS:
		for n in crew.size():
			_aim(sim.fighters[n], Vector2.RIGHT, false)
		await _move_all(sim, crew, t % 40 == 5)
	_check(_refused + _barred == 0, "%s : au pied de la falaise du sommet, %d saut(s) sur place refusés" % [where, _refused + _barred])
	for player in crew:
		player.queue_free()
	await physics_frame


## Les fonds de la roche, là où l'on finit en tombant : pas plus hauts que ce qui les entoure. Les plus encaissés d'abord.
func _holes(data: IslandData) -> Array[Vector2]:
	var peak: RefCounted = data.peak
	var out: Array[Vector2] = []
	var deep := {}
	for iz in range(2, peak.deep - 2):
		for ix in range(2, peak.wide - 2):
			var here: float = peak.heights[iz * peak.wide + ix]
			if here <= peak.NONE:
				continue
			var least := INF
			var most := -INF
			for side: int in [1, -1, peak.wide, -peak.wide, 1 + peak.wide, 1 - peak.wide, peak.wide - 1, -1 - peak.wide]:
				var h: float = peak.heights[iz * peak.wide + ix + side]
				least = minf(least, h)
				most = maxf(most, h)
			if least >= here and most > here + 1.5:
				var p: Vector3 = peak.frame * Vector3(peak.first.x + ix * peak.step, 0.0, peak.first.y + iz * peak.step)
				var at := Vector2(p.x, p.z)
				out.append(at)
				deep[at] = _depth(data, at)
	out.sort_custom(func(a: Vector2, b: Vector2) -> bool: return deep[a] > deep[b] or (deep[a] == deep[b] and (a.x < b.x or (a.x == b.x and a.y < b.y))))
	return out


## Ce qu'il faut franchir au moins pour s'éloigner d'ici de RIM mètres, tout droit (m).
func _depth(data: IslandData, at: Vector2) -> float:
	var least := INF
	for k in 16:
		var wall := -INF
		for n in roundi(RIM / 0.5):
			var p := at + Vector2.from_angle(TAU * k / 16.0) * 0.5 * (n + 1)
			wall = maxf(wall, data.surface_at(p.x, p.y))
		least = minf(least, wall)
	return least - data.surface_at(at.x, at.y)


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
