extends SceneTree
## Un joueur honnête n'est jamais repoussé par le contrôle des positions : le vrai
## personnage, avec ses collisions, court, saute et longe les maisons, les remparts et le
## château ; le serveur reçoit sa position 20 fois par seconde.
## godot --headless --fixed-fps 60 --path . -s tests/claims_test.gd -- --seed=1

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const Player := preload("res://src/player/player.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Rules := preload("res://src/game/rules.gd")
const LairCatalog := preload("res://src/world/lair_catalog.gd")
const Massif := preload("res://src/world/massif.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const PER_KIND := 6        ## bâtiments essayés de chaque sorte
const RUNS := 6            ## directions par bâtiment
const FRAMES := 150        ## par course

var _errors := ErrorCounter.new()


func _initialize() -> void:
	_run()


func _run() -> void:
	OS.add_logger(_errors)
	await process_frame
	var seed_value := 1
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.substr(7).to_int()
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
	var f := sim.fighters[0]
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var done := {}
	var sent := 0
	var refused := 0
	var booted := 0
	var fast := 0
	var places := {}
	for b: Dictionary in data.buildings:
		if done.get(b.kind, 0) >= PER_KIND or b.kind == "field":
			continue
		done[b.kind] = done.get(b.kind, 0) + 1
		var centre: Vector3 = b.pos
		var reach: float = Vector2(b.size.x, b.size.z).length() * 0.5 + 2.0
		for k in RUNS:
			var angle := TAU * k / RUNS + rng.randf() * 0.5
			var at := centre + Vector3(cos(angle), 0, sin(angle)) * reach
			# Ni dans un obstacle, ni sur une paroi où personne ne tient debout.
			if not sim.ground.is_free(at.x, at.z) or _too_steep(data, at):
				continue
			at.y = sim.ground.ground_y(at.x, at.z) + 0.2
			var player := Player.new()
			player.local_control = false
			player.data = data
			root.add_child(player)
			player.place(at, Vector3(centre.x, at.y, centre.z))
			for i in 10:
				await physics_frame
			f.pos = player.global_position
			sim._budget.erase(f.id)
			sim._footing.erase(f.id)
			# Une course et une marche sur trois avec les meilleures bottes.
			f.boots = Rules.BOOT_PACE.size() - 1 if k % 3 == 0 else 0
			player.combat = {} if f.boots == 0 else {"weapons": ["", ""], "slot": 0, "arrows": 0,
					"stamina": Rules.MAX_STAMINA, "shield": 0, "windup": 0.0, "stagger": 0.0,
					"recover": 0.0, "roll_left": 0.0, "cooldown": 0.0, "hp": Rules.MAX_HP,
					"boots": f.boots}
			booted += int(f.boots > 0)
			fast += int(f.boots > 0 and player._ground_speed() >= Rules.walk_speed(f.boots))
			# Vers le bâtiment, un peu de travers, en sautant de temps en temps.
			var dir := Vector3(centre.x - at.x, 0, centre.z - at.z).normalized() \
					.rotated(Vector3.UP, rng.randf_range(-0.6, 0.6))
			# Le grand saut est annoncé au serveur, comme par le vrai client.
			player.action_requested.connect(func(action: String, angle: int) -> void:
				if action == "jump":
					f.intent.jump = true
					f.intent.jump_dir = Vector3.ZERO if angle < 0 \
							else Vector3.FORWARD.rotated(Vector3.UP, deg_to_rad(angle)))
			f.leap_left = 0.0
			for i in FRAMES:
				if i % 45 == 44:
					dir = dir.rotated(Vector3.UP, rng.randf_range(-1.8, 1.8))
				player.set_intent(dir, i % 40 == 20, k % 2 == 0)
				await physics_frame
				if i % 3 == 2:
					f.intent.move_dir = dir
					f.intent.run = k % 2 == 0
					f.intent.aim = dir
					f.intent.has_claim = true
					f.intent.claim = player.global_position
					f.stamina = Rules.MAX_STAMINA # le client de l'essai ne s'essouffle pas non plus
					f.hp = Rules.MAX_HP # la brume ne doit pas l'abattre : mort, plus rien n'est jugé
					sim.refused.clear()
					sim.step()
					sent += 1
					if f.id in sim.refused:
						refused += 1
						places[b.kind] = places.get(b.kind, 0) + 1
						f.pos = player.global_position # pour juger la suite
			player.queue_free()
			await physics_frame
	var survived := f.alive
	f.boots = 0
	print("courses bottées : %d, à la vitesse des bottes : %d" % [booted, fast])
	var stalls := await _stalls(sim, data)
	var bridges := _bridges(sim, data)
	var mountain := _mountain()
	var summit := await _summit(sim, data)
	var ok := summit and mountain and bridges and survived and stalls and sent > 2000 and refused == 0 and booted > 0 and fast == booted and _errors.count == 0
	if not ok:
		print("ÉCHEC : %d positions honnêtes refusées %s" % [refused, places])
	print("RÉSUMÉ : joueur honnête, île %d, %d positions, %d refusée(s), sortes %s, %d erreur(s) de script" % [
			seed_value, sent, refused, done.keys(), _errors.count])
	quit(0 if ok else 1)


## La pente sous les pieds, sur un pas, dépasse-t-elle ce qu'un joueur peut tenir ?
func _too_steep(data: IslandData, at: Vector3) -> bool:
	const STEP := 0.25
	var dx := data.height_at(at.x + STEP, at.z) - data.height_at(at.x - STEP, at.z)
	var dz := data.height_at(at.x, at.z + STEP) - data.height_at(at.x, at.z - STEP)
	return Vector2(dx, dz).length() / (2.0 * STEP) > tan(deg_to_rad(Player.MAX_FLOOR_ANGLE))


## Gel du serveur de 1 à 3 s : le joueur honnête court (autour d'une maison aussi), ses
## messages arrivent d'un coup, et le serveur ne rattrape que trois tics. Sans le temps
## rendu, il serait repoussé : la preuve que le cas est bien éprouvé.
func _stalls(sim: MatchSim, data: IslandData) -> bool:
	var server := MatchServer.new()
	server.sim = sim
	var f := sim.fighters[0]
	f.intent.has_claim = false
	var tried := 0
	var wrong := 0
	var unexcused := 0
	var houses := data.buildings.filter(func(b: Dictionary) -> bool: return b.kind == "house")
	for seconds: float in [1.0, 2.0, 3.0]:
		for b: Dictionary in houses.slice(0, 6):
			for excuse: bool in [true, false]:
				var reach: float = Vector2(b.size.x, b.size.z).length() * 0.5 + 1.5
				var at: Vector3 = b.pos + Vector3(reach, 0, 0)
				if not sim.ground.is_free(at.x, at.z):
					continue
				at.y = sim.ground.ground_y(at.x, at.z) + 0.2
				var player := Player.new()
				player.local_control = false
				player.data = data
				root.add_child(player)
				player.place(at, at + Vector3.FORWARD)
				for i in 10:
					await physics_frame
				f.pos = player.global_position
				f.alive = true
				f.hp = Rules.MAX_HP
				sim._budget.erase(f.id)
				sim._footing.erase(f.id)
				sim._grace.clear()
				sim.tick = 100 # tôt dans la partie : la brume est encore loin
				var from := f.pos
				for i in roundi(seconds * 60.0):
					# Autour de la maison, puis tout droit.
					var out: Vector3 = player.global_position - b.pos
					var dir := Vector3(-out.z, 0, out.x).normalized()
					player.set_intent(dir, false, true)
					await physics_frame
					if i % 3 == 2:
						server.receive(f.id, {"k": "move", "dir": dir, "run": true, "aim": dir,
								"attack": false, "pos": player.global_position})
				sim.refused.clear()
				if excuse:
					sim.excuse_stall(seconds - Rules.TICK * 3)
				var blocked := false
				for i in 3:
					sim.step()
					blocked = blocked or f.id in sim.refused
				if excuse:
					tried += 1
					wrong += int(blocked or f.pos.distance_to(player.global_position) > 0.5)
				else:
					unexcused += int(blocked and f.pos.distance_to(from) < 5.0)
				player.queue_free()
				await physics_frame
	# Le temps rendu s'éteint : une seconde plus tard, un bond est de nouveau refusé.
	for i in MatchSim.CLAIM_STALL_TICKS + 1:
		sim.step()
	sim.refused.clear()
	var here := f.pos
	sim._apply_claim(f, here + Vector3(8, 0, 0))
	var expired := f.pos == here
	print("gel du serveur : %d essais, %d refus à tort ; %d refus sans le temps rendu ; éteint %s" % [
			tried, wrong, unexcused, expired])
	sim.refused.clear()
	return tried >= 9 and wrong == 0 and unexcused > 0 and expired


## Au bord d'un pont bas, la tête d'un joueur debout sur la berge rase le tablier et le milieu de son corps passe un peu
## dessous : la position est acceptée, au sol. Plus bas que la berge, elle reste refusée.
func _bridges(sim: MatchSim, data: IslandData) -> bool:
	const INSIDE := 0.02
	var f := sim.fighters[0]
	var tried := 0
	var wrong := 0
	var buried := 0
	for bridge: Dictionary in data.bridges:
		var xf := Transform3D(Basis(Vector3.UP, bridge.rot), bridge.pos)
		for x: float in range(-int(bridge.length * 0.5) + 1, int(bridge.length * 0.5)):
			for side: float in [-1.0, 1.0]:
				var out := xf * Vector3(x, 0, side * (IslandData.BRIDGE_HALF_WIDTH + 0.2))
				var under := xf * Vector3(x, 0, side * (IslandData.BRIDGE_HALF_WIDTH - INSIDE))
				out.y = data.height_at(out.x, out.z)
				under.y = data.height_at(under.x, under.z)
				if bridge.pos.y - under.y < 2.0 or under.y < 0.0 or not sim.ground.is_free(out.x, out.z):
					continue
				tried += 1
				for ends: Array in [[under, true], [under + Vector3.DOWN * 2.5, false]]:
					f.pos = out
					sim._budget.erase(f.id)
					sim._footing.erase(f.id)
					var taken: bool = sim._apply_claim(f, ends[0])
					wrong += int(ends[1] and not taken)
					buried += int(taken and not ends[1])
	sim.refused.clear()
	print("bord des ponts : %d places, %d refusée(s) à tort, %d acceptée(s) sous terre" % [tried, wrong, buried])
	return tried > 0 and wrong == 0 and buried == 0


## Îles 4 et 7 : en marchant vers la montagne, de dehors comme de la salle, aucune position
## n'est acceptée dans sa roche ; qui s'y trouve déjà bouge et en sort.
func _mountain() -> bool:
	var walls := 0
	var entered := 0
	var stuck := 0
	var flats := 0
	var flat_refused := 0
	for seed_value: int in [4, 7]:
		var data := IslandGenerator.generate(seed_value)
		var sim := MatchSim.new()
		sim.setup(data, 1, 1)
		var f := sim.fighters[0]
		# Sol plat au bord de la roche : on y marche, quel que soit le côté où elle se trouve.
		for i in data.blocked.size():
			var corner := data.cell_pos(i)
			if data.blocked[i] != 1 or not data.mountains.any(func(m: Dictionary) -> bool:
					return corner.distance_to(m.pos) < 80.0):
				continue
			for side: Vector2 in [Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]:
				var far: Vector2 = corner + side * IslandData.CELL
				var h := data.height_at(corner.x, corner.y)
				if data.blocked[data.index_at(far.x, far.y)] != 0 or data.height_at(far.x, far.y) != h \
						or data.height_at(far.x, corner.y) != h or data.height_at(corner.x, far.y) != h:
					continue
				var p: Vector2 = corner + side * IslandData.CELL * 0.25
				flats += 1
				f.pos = Vector3(far.x, sim.ground.ground_y(far.x, far.y), far.y)
				sim._footing.erase(f.id)
				sim._budget[f.id] = 100.0
				flat_refused += int(not sim._apply_claim(f, Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y)))
		for lair: Dictionary in data.lairs:
			if not LairCatalog.LAIRS[lair.kind].has("massif"):
				continue
			var massif: Dictionary = LairCatalog.LAIRS[lair.kind].massif
			for k in 72:
				var dir := Vector2.from_angle(k * TAU / 72.0)
				for way: Array in [[float(massif.foot), -0.25], [float(massif.floor) - 4.0, 0.25]]:
					var r: float = way[0]
					var p: Vector2 = lair.pos + dir * r
					f.pos = Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y)
					sim._footing.erase(f.id)
					while r >= float(massif.floor) - 4.0 and r <= float(massif.foot):
						r += float(way[1])
						if not _claim(sim, f, lair.pos + dir * r):
							break
						entered += int(Massif.is_wall(data, f.pos))
				var inside: Vector2 = lair.pos + dir * (float(massif.rim) + 1.0)
				if not Massif.is_wall(data, Vector3(inside.x, 0.0, inside.y)):
					continue
				walls += 1
				f.pos = Vector3(inside.x, sim.ground.ground_y(inside.x, inside.y), inside.y)
				sim._footing.erase(f.id)
				var out := false
				for step in range(1, 120):
					var next := inside + dir * 0.25 * step # vers la crête, loin de l'enceinte
					if not _claim(sim, f, next):
						break
					out = out or not Massif.is_wall(data, f.pos)
					if out:
						break
				stuck += int(not out)
	print("montagnes des îles 4 et 7 : %d entrées acceptées, %d sorties refusées sur %d" % [entered, stuck, walls])
	print("sol plat au pied de la roche : %d pas, %d refusé(s)" % [flats, flat_refused])
	return walls > 50 and entered == 0 and stuck == 0 and flats > 50 and flat_refused == 0


## La montagne du dragon, porte ouverte : le vrai personnage monte la corniche jusqu'au
## sommet et la redescend sans un refus ; par la falaise, personne n'entre sur le plateau.
func _summit(sim: MatchSim, data: IslandData) -> bool:
	var site: Dictionary = data.dragon
	var f := sim.fighters[0]
	sim.dragon.open(sim)
	var player := Player.new()
	player.local_control = false
	player.data = data
	root.add_child(player)
	var refused := 0
	var sent := 0
	var arrived := 0
	for across: float in [-1.0, 0.0, 2.0]:
		var foot: float = site.foot
		var start := DragonPlan.point(site, foot + 2.0, across)
		var at := Vector3(start.x, sim.ground.ground_y(start.x, start.y) + 0.2, start.y)
		player.place(at, Vector3(site.pos.x, at.y, site.pos.y))
		for i in 10:
			await physics_frame
		f.pos = player.global_position
		sim._budget.erase(f.id)
		sim._footing.erase(f.id)
		var goals: Array[Vector2] = []
		var s := foot - 4.0
		while s > 0.0:
			goals.append(DragonPlan.point(site, s, across))
			s -= 4.0
		# Le plateau jusqu'à son milieu, puis le retour par la corniche.
		goals.append_array([DragonPlan.point(site, 0.0, -5.0)])
		var up := goals.size()
		s = 6.0
		while s < 40.0:
			goals.append(DragonPlan.point(site, s, across))
			s += 4.0
		var next := 0
		for i in 20000:
			if next >= goals.size():
				break
			var here := Vector2(player.global_position.x, player.global_position.z)
			if here.distance_to(goals[next]) < 2.0:
				next += 1
				continue
			var to := (goals[next] - here).normalized()
			var dir := Vector3(to.x, 0.0, to.y)
			# Debout, le verglas l'emporterait : on ne s'accroupit que dessus.
			var icy := DragonPlan.slide(data, player.global_position, false) != Vector3.ZERO
			for patch: Dictionary in site.ice:
				icy = icy or here.distance_to(patch.pos) < float(patch.radius) + 1.0
			player.wants_crouch = icy
			player.set_intent(dir, false, false)
			await physics_frame
			if i % 3 == 2:
				f.intent.aim = dir
				f.intent.crouch = player.crouching
				f.intent.run = false
				f.intent.has_claim = true
				f.intent.claim = player.global_position
				f.hp = Rules.MAX_HP
				sim.refused.clear()
				sim.step()
				sent += 1
				if f.id in sim.refused:
					refused += 1
					if refused < 6:
						var w := DragonPlan.locate(site, here)
						print("sommet du dragon, refus : s %.1f écart %.1f y %.1f haut %s porte %s monte %s" % [w.x, w.y,
								player.global_position.y, DragonPlan.at_top(site, f.pos), DragonPlan.beyond_gate(site, f.pos),
								sim.dragon.claim_ok(sim, f, player.global_position)])
					f.pos = player.global_position
		arrived += int(next >= up)
		if next < goals.size():
			var w := DragonPlan.locate(site, Vector2(player.global_position.x, player.global_position.z))
			var g := DragonPlan.locate(site, goals[next])
			print("corniche : arrêté au point %d sur %d (%.0f à côté), en s %.1f écart %.1f y %.1f, but s %.1f écart %.1f" % [
					next, goals.size(), across, w.x, w.y, player.global_position.y, g.x, g.y])
	player.queue_free()
	# Par la falaise, de tout autour, en montant par petits pas.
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
	print("sommet du dragon : %d positions honnêtes, %d refusée(s), %d/3 montées ; %d entrées par la falaise" % [
			sent, refused, arrived, climbed])
	return sent > 500 and refused == 0 and arrived == 3 and climbed == 0


func _claim(sim: MatchSim, f: RefCounted, p: Vector2) -> bool:
	sim._budget.erase(f.id)
	return sim._apply_claim(f, Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y))
