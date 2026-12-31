extends SceneTree
## Maisons où l'on entre, buissons où l'on se cache, heure et météo.
## godot --headless --fixed-fps 60 --path . -s tests/world_test.gd -- --seed=1

const IslandData := preload("res://src/world/island_data.gd")
const BridgeApproach := preload("res://src/world/bridge_approach.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const Decks := preload("res://src/world/decks.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Weather := preload("res://src/world/weather.gd")
const Player := preload("res://src/player/player.gd")
const Rules := preload("res://src/game/rules.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const Homes := preload("res://src/world/homes.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")
const BotDirector := preload("res://src/bots/bot_director.gd")
const Ambience := preload("res://src/view/ambience.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const UPSTAIRS := 2.0 ## m au-dessus du plancher : il a pris l'escalier, les murs et les meubles du bas ne sont plus à sa hauteur

var _errors := ErrorCounter.new()
var _failures := 0
var _checks := 0
var _seed := 1
var _data: IslandData
var _sim: MatchSim
var _nav: NavGrid


func _initialize() -> void:
	OS.add_logger(_errors)
	_run()


func _check(ok: bool, what: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC île %d : %s" % [_seed, what])


func _run() -> void:
	await process_frame
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			_seed = arg.substr(7).to_int()
	_data = IslandGenerator.generate(_seed)
	_sim = MatchSim.new()
	_sim.setup(_data, 3, 1)
	_nav = NavGrid.new()
	_nav.setup(_data)
	_test_weather()
	_test_bridges()
	_test_walls()
	_test_paths()
	_test_reach()
	_test_hiding()
	_test_planks()
	var view := IslandView.new()
	root.add_child(view)
	view.build(_data)
	for i in 3:
		await physics_frame
	_test_rays(view)
	await _test_walk()
	await _test_walk_planks()
	await _test_ambience(view)
	view.queue_free()
	await process_frame
	print("RÉSUMÉ : île %d, %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_seed, _checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


## Un chemin qui passe un pont continue tout droit à ses deux bouts.
func _test_bridges() -> void:
	var crossed := 0
	for bridge: Dictionary in _data.bridges:
		var centre := Vector2(bridge.pos.x, bridge.pos.z)
		var along := BridgeApproach.axis(bridge)
		# Tout chemin qui coupe le travers du tablier, même loin de son milieu.
		var across := along.orthogonal() * 7.0
		if not _road_cuts(centre - across, centre + across):
			continue
		crossed += 1
		for end: float in [-1.0, 1.0]:
			var p := centre + along * end * (float(bridge.length) * 0.5 + 6.0)
			_check(_road_gap(p) < 1.5, "chemin dans l'axe du pont en %s" % str(centre.round()))
	_check(crossed > 0, "aucun pont sur un chemin")


func _road_cuts(a: Vector2, b: Vector2) -> bool:
	for road: PackedVector2Array in _data.roads:
		for k in road.size() - 1:
			if Geometry2D.segment_intersects_segment(a, b, road[k], road[k + 1]) != null:
				return true
	return false


func _road_gap(p: Vector2) -> float:
	var best := INF
	for road: PackedVector2Array in _data.roads:
		for k in road.size() - 1:
			best = minf(best, Geometry2D.get_closest_point_to_segment(p, road[k], road[k + 1]).distance_to(p))
	return best


func _test_weather() -> void:
	var seen := {}
	for s in range(1, 41):
		var a := Weather.new()
		var b := Weather.new()
		a.setup(s, 7)
		b.setup(s, 7)
		var dark := false
		var last := a.at(0.0)
		_check(last.rain == 0.0 and last.night == 0.0, "la partie %d commence de nuit ou sous la pluie" % s)
		for t in range(0, 1700, 5):
			var now := a.at(t)
			seen[now.kind] = true
			dark = dark or now.night > 0.95
			if now != b.at(t):
				_check(false, "deux météos pour la même partie")
			for key: String in ["night", "rain", "fog", "cloud"]:
				if now[key] < 0.0 or now[key] > 1.0 or absf(now[key] - last[key]) > 0.4:
					_check(false, "%s saute de %.2f à %.2f à %d s" % [key, last[key], now[key], t])
			var sight := Weather.sight(now)
			if sight < Weather.LEAST_SIGHT or sight > 1.0:
				_check(false, "portée de vue %.2f" % sight)
			last = now
		_check(dark, "pas de nuit dans la partie %d" % s)
	_check(seen.size() == Weather.KINDS.size(), "temps jamais vus : %s" % [seen.keys()])


## Aucun mur de la maison, à cette hauteur au-dessus de son plancher, ne coupe ce pas.
func _clear_above(home: Dictionary, from: Vector2, to: Vector2, up: float) -> bool:
	var a: Vector3 = home.inv * Vector3(from.x, home.floor_y + up + 1.0, from.y)
	var b: Vector3 = home.inv * Vector3(to.x, home.floor_y + up + 1.0, to.y)
	var wide := Vector3(1, 0, 1) * (Homes.BODY - 0.01) * 2.0 # l'épaisseur de son corps, à un frôlement près
	return not (home.solids as Array).any(func(box: AABB) -> bool:
			return AABB(box.position - wide * 0.5, box.size + wide).intersects_segment(a, b) != null)


## Aucun combattant ne traverse un mur, éveillé (pas de 0,05 s) ou endormi (0,2 s).
func _test_walls() -> void:
	var ground := _sim.ground
	var open := 0
	for home in ground.homes.list:
		for box: AABB in home.solids:
			if box.position.y > 0.5 or box.end.y < 1.0:
				continue
			for u: float in [0.1, 0.5, 0.9]:
				var p: Vector3 = home.xf * (box.position + box.size * Vector3(u, 0, 1.0 - u))
				open += int(ground.is_free(p.x, p.z))
	_check(open == 0, "%d points de mur ou de meuble libres" % open)
	var bot := _sim.fighters[1]
	var crossed := 0
	for home in ground.homes.list:
		for k in 8:
			var way := Vector3.FORWARD.rotated(Vector3.UP, k * TAU / 8.0 + home.id)
			for dt: float in [Rules.TICK, Rules.TICK * Rules.SLEEP_TICKS]:
				bot.pos = Vector3(home.middle.x, home.floor_y, home.middle.y) # une table occupe souvent le centre exact
				bot.intent.move_dir = way
				bot.intent.run = true
				for n in ceili(3.0 / dt):
					var before := Vector2(bot.pos.x, bot.pos.z)
					_sim._move(bot, dt)
					var after := Vector2(bot.pos.x, bot.pos.z)
					var up: float = bot.pos.y - home.floor_y
					crossed += int(before != after and not (ground.homes.walk_clear(before, after) if up < UPSTAIRS
							else _clear_above(home, before, after, up)))
	bot.intent.move_dir = Vector3.ZERO
	_check(crossed == 0, "%d pas à travers un mur" % crossed)


## Les bots savent aller à chaque point de butin et en ressortir.
func _test_paths() -> void:
	var homes := _nav.homes
	var failed := 0
	var legs := 0
	for home in homes.list:
		# Un lieu isolé n'a pas de village : on part de dehors, devant sa porte.
		var village: Vector2 = home.outside + Vector2(home.outside - home.inside).normalized() * 6.0 \
				if home.village < 0 else _data.villages[home.village].pos
		for spot: Vector2 in home.plan.spots:
			var p: Vector3 = home.xf * Vector3(spot.x, 0, spot.y)
			var goal := Vector2(p.x, p.z)
			if not _sim.ground.is_free(goal.x, goal.y):
				_check(false, "point de butin dans un meuble (%s)" % _data.buildings[home.index].kind)
			var pos := village
			for target: Vector2 in [goal, village]:
				legs += 1
				var path := _nav.path(pos, target, 4000)
				pos = _follow(pos, path)
				if pos.distance_to(target) > 1.5:
					failed += 1
			# Et le champ de déplacement fait sortir.
			var next := _nav.follow(_nav.gate_field(), goal)
			if next == Vector2.INF or not homes.walk_clear(goal, next):
				_check(false, "le champ ne fait pas sortir de la maison %d" % home.id)
	# De n'importe où dans une maison, meubles compris, le champ ramène dehors.
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var trapped := 0
	for home in homes.list:
		for k in 12:
			var p: Vector3 = home.xf * Vector3(rng.randf_range(-1, 1) * home.half.x, 0, rng.randf_range(-1, 1) * home.half.y)
			var pos := Vector2(p.x, p.z)
			if not homes.is_free(pos.x, pos.y):
				continue
			for n in 200:
				if homes.at(pos.x, pos.y).is_empty():
					break
				pos = _follow(pos, PackedVector2Array([_nav.follow(_nav.gate_field(), pos)]), 1, 0.01)
			trapped += int(not homes.at(pos.x, pos.y).is_empty())
	_check(trapped == 0, "%d bot(s) coincés dans une maison" % trapped)
	_check(failed * 50 <= legs, "%d trajets manqués sur %d" % [failed, legs])


## Suit un chemin comme un bot éveillé (BotBrain), murs compris : dans une maison, chaque point est atteint de près.
func _follow(pos: Vector2, path: PackedVector2Array, steps := 3000, near := 0.8) -> Vector2:
	var pace := Rules.RUN_SPEED * Rules.TICK
	var at := 0
	for n in steps:
		while at < path.size() and pos.distance_to(path[at]) \
				<= (minf(near, BotDirector.BotBrain.INDOOR_SLACK) if _nav.indoors(path[at]) else near):
			at += 1
		if at >= path.size():
			break
		var to := pos + (path[at] - pos).limit_length(pace)
		if _sim.ground.is_free(to.x, to.y):
			pos = to
		elif _sim.ground.is_free(to.x, pos.y):
			pos.x = to.x
		elif _sim.ground.is_free(pos.x, to.y):
			pos.y = to.y
		else:
			break
	return pos


## Le butin d'une maison ne se prend pas à travers les murs.
func _test_reach() -> void:
	var through := 0
	for home in _sim.ground.homes.list:
		var half: Vector2 = home.half
		for spot: Vector2 in home.plan.spots:
			# Le plus proche point du dehors où tient un corps.
			var gap := minf(half.x - absf(spot.x), half.y - absf(spot.y)) + 0.35
			var made: bool = HomeCatalog.HOMES[_data.buildings[home.index].kind].get("made", false)
			through += int(gap <= Rules.PICKUP_RANGE and (not made or _reached(home, spot)))
	_check(through == 0, "%d objets à portée du dehors" % through)


## Un corps tient-il vraiment dehors, contre le mur, à portée de ce point ? Pour les maisons au modèle d'un seul
## tenant (« made ») : un talus ou une poupe pleine en écartent.
func _reached(home: Dictionary, spot: Vector2) -> bool:
	var goal: Vector3 = home.xf * Vector3(spot.x, 0, spot.y)
	const STEP := 0.2
	var wall: Vector2 = home.half + Vector2.ONE * (Homes.BODY - 0.01)
	var around := ceili(Rules.PICKUP_RANGE / STEP)
	for ix in range(-around, around + 1):
		for iz in range(-around, around + 1):
			var p := Vector2(goal.x + ix * STEP, goal.z + iz * STEP)
			var local: Vector3 = home.inv * Vector3(p.x, 0, p.y)
			if p.distance_to(Vector2(goal.x, goal.z)) <= Rules.PICKUP_RANGE and _sim.ground.is_free(p.x, p.y) \
					and (absf(local.x) > wall.x or absf(local.z) > wall.y):
				return true
	return false


func _test_hiding() -> void:
	_check(_data.bushes.size() > 800, "%d buissons" % _data.bushes.size())
	# Un buisson dégagé, avec du terrain praticable à l'ouest.
	var bush := Vector3.INF
	for b in _data.bushes:
		var clear := true
		for k in range(0, 13):
			var x: float = b.pos.x - k
			clear = clear and _sim.ground.is_free(x, b.pos.z) and (k < 3 or not _sim.ground.in_bush(
					Vector3(x, _data.height_at(x, b.pos.z), b.pos.z)))
		if clear and _sim.ground.line_clear(b.pos + Vector3(-9, 1.4 + _data.height_at(b.pos.x - 9, b.pos.z) - b.pos.y, 0),
				b.pos + Vector3.UP * 1.4):
			bush = b.pos
			break
	_check(bush != Vector3.INF, "aucun buisson dégagé")
	if bush == Vector3.INF:
		return
	var prey := _sim.fighters[0]
	var bot := _sim.fighters[1]
	for f in _sim.fighters:
		if f != prey and f != bot:
			f.alive = false
	_sim.time = 700.0
	_sim.tick = 14000
	_sim.sky = {"night": 0.0, "rain": 0.0, "fog": 0.0}
	prey.pos = bush
	prey.speed = 0.0
	_check(_sim.is_hidden(prey), "immobile dans un buisson, mais pas caché")
	prey.speed = Rules.RUN_SPEED
	_check(not _sim.is_hidden(prey), "caché en courant")
	prey.speed = 0.0
	prey.last_hurt_time = 699.0
	_check(not _sim.is_hidden(prey), "caché juste après un coup reçu")
	prey.last_hurt_time = -1000.0
	_sim._struck_at[prey.id] = 698.0
	_check(not _sim.is_hidden(prey), "caché juste après un coup donné")
	_sim._struck_at.clear()
	prey.weapons[prey.active_slot] = "bow"
	prey.arrows = 1
	prey.draw = 0.5
	prey.intent.attack = false
	_check(_sim.is_hidden(prey), "bander l'arc sans tirer révèle le joueur")
	_sim._hold_bow(prey, Rules.TICK)
	_check(prey.arrows == 0 and not _sim.is_hidden(prey), "caché juste après un tir à l'arc")
	_sim._struck_at.clear()
	_sim._arrows.clear()
	prey.weapons[prey.active_slot] = ""

	bot.weapons[0] = "sword"
	var spotted := func(gap: float, hidden: bool, night := 0.0) -> bool:
		prey.speed = 0.0 if hidden else Rules.RUN_SPEED
		_sim.sky.night = night
		bot.pos = Vector3(bush.x - gap, _sim.ground.ground_y(bush.x - gap, bush.z), bush.z)
		var director := BotDirector.new()
		director.setup(_sim, _nav)
		var brain := BotDirector.BotBrain.new()
		brain.setup(_sim, bot, director)
		brain._look(_sim, Vector2(bot.pos.x, bot.pos.z))
		return brain._enemy == prey
	_check(spotted.call(9.0, false), "un bot ne voit pas un joueur qui court à 9 m")
	_check(not spotted.call(9.0, true), "un bot voit à 9 m un joueur caché")
	_check(spotted.call(3.0, true), "un bot ne voit pas à 3 m un joueur caché")
	prey.pos = Vector3(bush.x + 0.1, bush.y, bush.z)
	# De loin : la nuit réduit la portée.
	var day := Weather.sight({"night": 0.0, "rain": 0.0, "fog": 0.0})
	_check(day == 1.0 and Weather.sight({"night": 1.0, "rain": 0.0, "fog": 0.0}) == 0.5, "portée de nuit")


## Mêmes murs pour la simulation et pour la collision du joueur.
func _test_rays(view: Node3D) -> void:
	var space := view.get_world_3d().direct_space_state
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var wrong := 0
	var hits := 0
	var total := 0
	for home in _sim.ground.homes.list:
		for k in 12:
			var inside: Vector3 = home.xf * Vector3(0, 1.4, 0)
			var way := Vector3.FORWARD.rotated(Vector3.UP, rng.randf() * TAU)
			var out := inside + way * (Vector2(home.half).length() + 1.0) + Vector3.UP * rng.randf_range(-0.2, 6.0)
			var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(inside, out, 1))
			var length := inside.distance_to(out)
			var real := inside.distance_to(hit.position) if not hit.is_empty() else length
			# Murs de la maison, et planchers ou escaliers de son étage.
			var sim: float = minf(_sim.ground.homes.ray_hit(inside, out),
					_sim.ground.decks.ray_hit(inside, out)) * length
			total += 1
			hits += int(sim < length - 0.01)
			if absf(real - sim) > 0.45:
				wrong += 1
	_check(wrong * 100 <= total, "%d rayons sur %d ne s'arrêtent pas au même mur" % [wrong, total])
	_check(hits > total * 0.7 and hits < total, "%d rayons arrêtés sur %d : ni murs ni ouvertures" % [hits, total])
	for home in _sim.ground.homes.list:
		var plan: Dictionary = home.plan
		var a: Vector3 = home.xf * Vector3(plan.door_x, 1.4, 0)
		var b: Vector3 = home.xf * Vector3(plan.door_x, 1.4, home.half.y + 1.5)
		if not _sim.ground.line_clear(a, b):
			_check(false, "porte de la maison %d fermée à la vue" % home.id)


## Un vrai personnage entre et ressort, dans plusieurs maisons de chaque sorte.
func _test_walk() -> void:
	var player := Player.new()
	player.local_control = false
	player.data = _data
	root.add_child(player)
	var done := {}
	for home in _sim.ground.homes.list:
		var kind: String = _data.buildings[home.index].kind
		if done.get(kind, 0) >= 6:
			continue
		done[kind] = done.get(kind, 0) + 1
		var spot: Vector3 = home.xf * Vector3(home.plan.spots[1].x, 0, home.plan.spots[1].y)
		var start: Vector2 = home.outside
		player.place(Vector3(start.x, _data.height_at(start.x, start.y) + 0.2, start.y), spot)
		var way := PackedVector2Array([home.inside]) # puis autour des tables, comme un bot
		way.append_array(_nav.path(home.inside, Vector2(spot.x, spot.z)))
		way.append_array(_nav.path(Vector2(spot.x, spot.z), home.inside))
		way.append(home.outside)
		for target in way:
			var frames := 0
			while frames < 240:
				var to := target - Vector2(player.global_position.x, player.global_position.z)
				if to.length() < 0.3:
					break
				player.set_intent(Vector3(to.x, 0, to.y).normalized(), false, false)
				await physics_frame
				frames += 1
			if frames >= 240:
				_check(false, "%s %d : le personnage n'atteint pas %s" % [kind, home.id, target])
				break
			if target == Vector2(spot.x, spot.z):
				_check(absf(player.global_position.y - home.floor_y) < 0.15, "%s : pieds à %.2f m du plancher" % [
						kind, player.global_position.y - home.floor_y])
	_check(done.size() == HomeCatalog.HOMES.size(), "sortes de maisons essayées : %s" % [done])
	player.queue_free()


## Les passerelles des marais portent : même les pieds au fond de la mare, on est dessus.
func _test_planks() -> void:
	var planks := _data.details.filter(func(d: Dictionary) -> bool: return d.kind == "plank")
	var sunk := 0
	var lost := 0
	for plank: Dictionary in planks:
		var top: float = plank.pos.y + Decks.plank_box().end.y
		var bed := _data.height_at(plank.pos.x, plank.pos.z)
		var ground := _sim.ground.ground_y(plank.pos.x, plank.pos.z, bed)
		if ground < top - 0.01:
			sunk += 1
		elif _data.water_depth(Vector3(plank.pos.x, ground, plank.pos.z)) > 0.0:
			sunk += 1
		# Un bot qui s'y trouve demande son chemin : la grille répond, pas les planchers.
		var way: Variant = _sim.ground.decks.route(Vector3(plank.pos.x, top, plank.pos.z),
				Vector3(plank.pos.x + 40.0, top, plank.pos.z))
		if way == null or not (way as Dictionary).is_empty():
			lost += 1
	_check(lost == 0, "passerelle : %d chemins de bot faux" % lost)
	_check(not planks.is_empty() and sunk == 0, "%d tronçons de passerelle sur %d traversés" % [sunk, planks.size()])


## Le personnage monte depuis l'eau sur la passerelle et la suit sans passer au travers.
func _test_walk_planks() -> void:
	var planks := _data.details.filter(func(d: Dictionary) -> bool: return d.kind == "plank")
	var first := -1
	for k in planks.size() - 4:
		if _data.water_depth(Vector3(planks[k].pos.x, _data.height_at(planks[k].pos.x, planks[k].pos.z),
				planks[k].pos.z)) > 0.3:
			first = k
			break
	if first < 0:
		_check(false, "aucune passerelle au-dessus de l'eau")
		return
	var player := Player.new()
	player.local_control = false
	player.data = _data
	root.add_child(player)
	var at: Vector3 = planks[first].pos
	# Depuis le côté du tronçon, au fond de la mare ou au sec.
	var side := at + Basis(Vector3.UP, planks[first].rot) * Vector3(2.6, 0, 0)
	player.place(Vector3(side.x, _data.height_at(side.x, side.z) + 0.1, side.z), at)
	for i in 30:
		await physics_frame
	var low := 0.0
	for k in range(first, first + 4):
		var target: Vector3 = planks[k].pos
		var frames := 0
		while frames < 240:
			var to := Vector2(target.x - player.global_position.x, target.z - player.global_position.z)
			if to.length() < 0.3:
				break
			player.set_intent(Vector3(to.x, 0, to.y).normalized(), false, false)
			await physics_frame
			frames += 1
		_check(frames < 240, "passerelle : le personnage n'atteint pas le tronçon %d" % k)
		low = minf(low, player.global_position.y - (target.y + Decks.plank_box().end.y))
	_check(low > -0.08, "passerelle : pieds %.2f m sous les planches" % low)
	player.queue_free()


func _test_ambience(view: Node3D) -> void:
	var weather := Weather.new()
	weather.setup(_seed, 3)
	var ambience := Ambience.new()
	root.add_child(ambience)
	ambience.setup(_data, view, weather)
	var eye: Vector3 = _sim.ground.homes.list[0].xf * Vector3(0, 2, 0)
	var day_light := 0.0
	var night_light := 10.0
	for t in range(0, 900, 6):
		ambience.update(t, 1.0, eye, eye)
		var light: float = view.sun.light_energy + view.environment.ambient_light_energy
		_check(is_finite(light) and view.sun.basis.is_finite(), "lumière invalide à %d s" % t)
		day_light = maxf(day_light, light)
		night_light = minf(night_light, light)
	_check(night_light < day_light * 0.5, "la nuit n'assombrit pas : %.2f contre %.2f" % [night_light, day_light])
	_check(night_light > 0.25, "nuit trop noire : %.2f" % night_light)
	_check(ambience._lamps[0].visible, "feu éteint dans la maison où l'on est")
	ambience.queue_free()
	await process_frame
