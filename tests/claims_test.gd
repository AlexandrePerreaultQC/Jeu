extends SceneTree
## Un joueur honnête n'est jamais repoussé par le contrôle des positions : le vrai
## personnage, avec ses collisions, court, saute et longe les maisons, les remparts et le
## château ; le serveur reçoit sa position 20 fois par seconde. La montée du dragon : climb_test.gd.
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
const DragonCatalog := preload("res://src/world/dragon_catalog.gd")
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
		if b.kind == DragonCatalog.SOLID: # porte close, personne n'est au sommet pour en sortir
			sim.dragon.open(sim)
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
	var across := _across_rock()
	var slopes := await _slopes()
	var hung := _hung(sim, data, rng)
	var steep := _steep(sim, data)
	var gate := _over_the_gate(data)
	var ok := across and slopes and mountain and bridges and hung and steep and gate and survived and stalls and sent > 2000 and refused == 0 and booted > 0 and fast == booted and _errors.count == 0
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


## Un pas qui part et arrive sur un sol libre, avec la roche entre les deux, n'est pas accepté.
func _across_rock() -> bool:
	const STEP := 5.0
	const ENOUGH := 40
	var tried := 0
	var taken := 0
	for seed_value: int in [4, 7]:
		var data := IslandGenerator.generate(seed_value)
		var sim := MatchSim.new()
		sim.setup(data, 1, 1)
		var f := sim.fighters[0]
		var here := 0
		for i in data.blocked.size():
			if here >= ENOUGH:
				break
			var mid := data.cell_pos(i)
			if not Massif.is_wall(data, Vector3(mid.x, 0.0, mid.y)):
				continue
			for k in 8:
				var way := Vector2.from_angle(k * TAU / 8.0) * STEP * 0.5
				var a := mid - way
				var b := mid + way
				var from := Vector3(a.x, sim.ground.ground_y(a.x, a.y), a.y)
				var to := Vector3(b.x, sim.ground.ground_y(b.x, b.y), b.y)
				if Massif.is_wall(data, from) or Massif.is_wall(data, to) or absf(to.y - from.y) > 1.0:
					continue
				here += 1
				f.pos = from
				sim._footing.erase(f.id)
				sim._perch.erase(f.id)
				sim._budget[f.id] = 100.0
				taken += int(sim._apply_claim(f, to))
		tried += here
	print("pas avec la roche en travers : %d essais, %d acceptés" % [tried, taken])
	return tried > 10 and taken == 0


## Immobile sur une paroi raide de la caverne du troll, on glisse dans les cases de roche : la position reste acceptée.
func _slopes() -> bool:
	const PLACES := {4: [[112, 24.0], [112, 24.4], [304, 27.6], [304, 28.0]], 7: [[172, 27.2], [216, 27.6]]}
	const WAIT := 90
	var tried := 0
	var rocky := 0
	var frozen := 0
	for seed_value: int in PLACES:
		var data := IslandGenerator.generate(seed_value)
		var view := IslandView.new()
		root.add_child(view)
		view.build(data)
		var sim := MatchSim.new()
		sim.setup(data, 1, 1)
		for c in sim.population.list:
			c.alive = false
		var f := sim.fighters[0]
		for lair: Dictionary in data.lairs.filter(func(l: Dictionary) -> bool: return l.kind == "troll_cave"):
			for place: Array in PLACES[seed_value]:
				var p: Vector2 = lair.pos + Vector2.from_angle(deg_to_rad(place[0])) * float(place[1])
				var at := Vector3(p.x, sim.ground.ground_y(p.x, p.y) + 0.1, p.y)
				var player := Player.new()
				player.local_control = false
				player.data = data
				root.add_child(player)
				player.place(at, at + Vector3.FORWARD)
				f.pos = at
				sim._footing.erase(f.id)
				sim._perch.erase(f.id)
				var streak := 0
				for i in WAIT:
					player.set_intent(Vector3.ZERO, false, false)
					await physics_frame
					if i % 3 == 2:
						sim._budget.erase(f.id)
						streak = 0 if sim._apply_claim(f, player.global_position) else streak + 1
				tried += 1
				rocky += int(Massif.is_wall(data, player.global_position))
				frozen += int(streak > 0)
				player.queue_free()
				await physics_frame
		view.queue_free()
		await physics_frame
	print("immobile sur les parois : %d places, %d dans la roche, %d figées" % [tried, rocky, frozen])
	return tried == 6 and rocky > 2 and frozen == 0


## Refusé sans fin en l'air, un joueur honnête est reposé : au sol, sous lui, s'il tombait d'une falaise ; sur son
## dernier appui s'il est tout près. Un jeu trafiqué, qui court sans jamais se poser puis se fait refuser exprès, n'en
## tire pas un raccourci vers l'endroit d'où il est parti.
func _hung(sim: MatchSim, data: IslandData, rng: RandomNumberGenerator) -> bool:
	const FAR := 45.0
	const HIGH := 1.5
	var f := sim.fighters[0]
	var reach := MatchSim.CLAIM_HUNG * Rules.RUN_SPEED
	var tried := 0
	var wrong := {"raccourci": 0, "chute": 0, "appui": 0}
	for k in 4000:
		if tried == 12:
			break
		var from := Vector2(rng.randf_range(-600.0, 600.0), rng.randf_range(-600.0, 600.0))
		var way := Vector2.from_angle(rng.randf() * TAU)
		var line: Array[Vector3] = []
		for n in int(FAR / (Rules.RUN_SPEED * Rules.TICK)):
			var p := from + way * Rules.RUN_SPEED * Rules.TICK * n
			if not sim.ground.is_free(p.x, p.y) or data.height_at(p.x, p.y) < 1.0 or data.slope_at(p.x, p.y) > 0.3:
				break
			line.append(Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y))
		if line.size() < int(FAR / (Rules.RUN_SPEED * Rules.TICK)):
			continue
		tried += 1
		var end := line[-1]
		# Le jeu trafiqué : il court à 1,5 m du sol, puis envoie n'importe quoi.
		f.pos = line[0]
		sim._stand(f, line[0])
		sim._budget.erase(f.id)
		for p in line:
			_send(sim, f, p + Vector3.UP * HIGH, way)
		var before := f.pos
		_insist(sim, f, before + Vector3(500.0, 0.0, 0.0), way)
		wrong.raccourci += int(before.distance_to(line[0]) < FAR * 0.8 or Vector2(f.pos.x - before.x, f.pos.z - before.z).length() > reach + 0.01
				or f.pos.y - sim.ground.support_y(f.pos.x, f.pos.z, f.pos.y) > MatchSim.CLAIM_STANDING)
		# Tombé de 40 m, et figé là-haut.
		sim._stand(f, end + Vector3(-3.0, 40.0, 0.0))
		f.pos = end + Vector3.UP * 30.0
		_insist(sim, f, f.pos + Vector3(500.0, 0.0, 0.0), way)
		wrong.chute += int(f.pos.distance_to(end) > MatchSim.CLAIM_STANDING)
		# Monté sur un rocher que le serveur ne connaît pas, à trois pas de là.
		sim._stand(f, line[-10])
		f.pos = end + Vector3.UP * 2.0
		_insist(sim, f, f.pos + Vector3(500.0, 0.0, 0.0), way)
		wrong.appui += int(f.pos != line[-10])
	sim.refused.clear()
	print("figés en l'air : %d endroits, mal reposés %s" % [tried, wrong])
	return tried == 12 and wrong.values().max() == 0


## Sur les pentes raides, le relief qu'on voit passe parfois plus de CLAIM_UNDER sous celui du serveur : qui s'y
## tient est accepté, un jeu trafiqué qui passe dessous ne l'est pas. Ou bien au-dessus : figé là en l'air, on
## est reposé sur le relief, pas dans la roche.
func _steep(sim: MatchSim, data: IslandData) -> bool:
	const AROUND := 90
	const EVERY := 40       # un endroit sur tant, parmi ceux où le relief passe au-dessus
	var f := sim.fighters[0]
	var found := 0
	var frozen := 0
	var under := 0
	var above := 0
	var inside := 0
	for mountain: Dictionary in data.mountains:
		for i in range(-AROUND, AROUND):
			for j in range(-AROUND, AROUND):
				var p := Vector2(mountain.pos.x + i, mountain.pos.y + j)
				var seen := data.surface_at(p.x, p.y)
				if seen < 1.0 or not sim.ground.is_free(p.x, p.y) or Massif.is_wall(data, Vector3(p.x, seen, p.y)):
					continue
				if seen - sim.ground.support_y(p.x, p.y, seen + 1.0) > 1.0:
					above += 1
					if above % EVERY == 0:
						sim._stand(f, Vector3(p.x, seen + 20.0, p.y))
						f.pos = Vector3(p.x, seen + 1.0, p.y)
						_insist(sim, f, f.pos + Vector3(500.0, 0.0, 0.0), Vector2.RIGHT)
						inside += int(f.pos.y < seen - 0.01 or f.pos.y > seen + 0.99)
				if sim.ground.ground_y(p.x, p.y, seen) - seen <= MatchSim.CLAIM_UNDER:
					continue
				found += 1
				for deep: float in [0.0, MatchSim.CLAIM_UNDER]:
					f.pos = Vector3(p.x, seen + 0.3, p.y)
					sim._footing.erase(f.id)
					sim._stand(f, f.pos)
					sim._budget.erase(f.id)
					var kept := sim._apply_claim(f, Vector3(p.x, seen - deep, p.y))
					frozen += int(deep == 0.0 and not kept)
					under += int(deep > 0.0 and kept)
	sim.refused.clear()
	print("relief vu bien sous celui du serveur : %d endroits, %d figés, %d entrées sous terre ; au-dessus : %d endroits, %d mal reposés" % [
			found, frozen, under, above, inside])
	return found > 20 and frozen == 0 and under == 0 and above > EVERY * 5 and inside == 0


## Porte du dragon close : un jeu trafiqué, resté en l'air au-dessus du sentier, se fait refuser exprès. Il n'est pas
## reposé derrière la porte.
func _over_the_gate(data: IslandData) -> bool:
	var site: Dictionary = data.dragon
	var sim := MatchSim.new()
	sim.setup(data, 1, 1)
	var f := sim.fighters[0]
	var tried := 0
	var passed := 0
	for behind: float in [6.0, 9.0, 12.0, 15.0]:
		for across: float in [-3.0, 0.0, 3.0]:
			var s := float(site.foot) - DragonPlan.GATE_BACK - behind
			var p := DragonPlan.point(site, s, across)
			f.pos = Vector3(p.x, DragonPlan.ramp_y(site, s) + DragonPlan.ON_PATH + absf(across) + 0.2, p.y)
			var foot := DragonPlan.point(site, float(site.foot) + 2.0, across)
			sim._stand(f, Vector3(foot.x, sim.ground.ground_y(foot.x, foot.y), foot.y))
			tried += int(not DragonPlan.beyond_gate(site, f.pos))
			_insist(sim, f, f.pos + Vector3(500.0, 0.0, 0.0), Vector2.RIGHT)
			passed += int(DragonPlan.beyond_gate(site, f.pos))
	print("par-dessus la porte close : %d essais, %d reposés derrière elle" % [tried, passed])
	return tried == 12 and passed == 0


## Il annonce cette place impossible, le temps que le serveur se décide.
func _insist(sim: MatchSim, f: RefCounted, to: Vector3, way: Vector2) -> void:
	for i in ceili(MatchSim.CLAIM_HUNG / Rules.TICK) + 2:
		_send(sim, f, to, way)


func _send(sim: MatchSim, f: RefCounted, to: Vector3, way: Vector2) -> void:
	f.intent.has_claim = true
	f.intent.claim = to
	f.intent.run = true
	f.intent.move_dir = Vector3(way.x, 0.0, way.y)
	f.intent.aim = f.intent.move_dir
	f.hp = Rules.MAX_HP
	f.stamina = Rules.MAX_STAMINA
	sim.step()


func _claim(sim: MatchSim, f: RefCounted, p: Vector2) -> bool:
	sim._budget.erase(f.id)
	return sim._apply_claim(f, Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y))
