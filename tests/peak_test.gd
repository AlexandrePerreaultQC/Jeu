extends "res://tests/dragon_test.gd"
## La montagne de chaque dragon : sa place, son plateau, sa corniche, les rochers où se couvrir, le vent de la
## montée et ses abris, le chemin des joueurs automatiques, et tout ce qui s'y allume et bouge.
## godot --headless --path . -s tests/peak_test.gd

const DragonWind := preload("res://src/world/dragon_wind.gd")
const Layouts := preload("res://src/world/dragon_layouts.gd")
const DragonHunt := preload("res://src/bots/dragon_hunt.gd")
const SitePart := preload("res://src/view/site_part.gd")

const ISLANDS := [1, 3, 4, 2, 8]
const PEAKS := [1, 3, 4]           ## une île par montagne, donc par dragon
const WIND := DragonCatalog.WIND

var _islands := {}


func _run() -> void:
	for seed_value: int in ISLANDS:
		_test_mountain(seed_value)
	_test_wind()
	_data = _island(PEAKS[0])
	_test_cliff()
	_test_wall_foot()
	_test_bots_path()
	_test_around_rock()
	_test_site()
	for seed_value: int in PEAKS.slice(1): # celle de l'île 1 : dragon_test.gd
		_data = _island(seed_value)
		_test_bot_quest()


## Une île se bâtit en quelques secondes : chacune une seule fois.
func _island(seed_value: int) -> IslandData:
	if not _islands.has(seed_value):
		_islands[seed_value] = IslandGenerator.generate(seed_value)
	return _islands[seed_value]


## La montagne : toujours la même pour un numéro d'île, un plateau assez grand, la placette
## accessible, le sommet fermé tant que la porte l'est.
func _test_mountain(seed_value: int) -> void:
	var d := _island(seed_value)
	var site: Dictionary = d.dragon
	_check(not site.is_empty(), "île %d : pas de montagne du dragon" % seed_value)
	if site.is_empty():
		return
	var again: Dictionary = IslandGenerator.generate(seed_value).dragon
	_check(again.pos == site.pos and again.statues == site.statues and again.foot == site.foot, "île %d : la montagne change" % seed_value)
	var top: float = site.y
	var flat := true
	var highest := -INF
	for a in 12:
		for r: float in [0.0, DragonCatalog.PLATEAU * 0.5, DragonCatalog.PLATEAU - 4.0]:
			var p: Vector2 = site.pos + Vector2.from_angle(a * TAU / 12.0) * r
			flat = flat and absf(d.height_at(p.x, p.y) - top) < 0.6
	for i in d.heights.size():
		highest = maxf(highest, d.heights[i])
	_check(flat, "île %d : le plateau n'est pas plat" % seed_value)
	_check(top >= highest - 0.6, "île %d : le sommet du dragon n'est pas le plus haut (%.1f pour %.1f)" % [seed_value, top, highest])
	_check(site.kind in DragonCatalog.KINDS and again.kind == site.kind, "île %d : dragon inconnu ou changeant" % seed_value)
	var walk := d.walk_field()
	var court: Vector2 = site.court
	_check(walk[d.index_at(court.x, court.y)] >= 0, "île %d : la placette est inaccessible" % seed_value)
	_check(walk[d.index_at(site.pos.x, site.pos.y)] < 0, "île %d : on monte au sommet sans ouvrir la porte" % seed_value)
	for k in site.statues.size():
		var at: Vector2 = site.statues[k]
		_check(at.distance_to(court) <= DragonPlan.COURT + 4.0, "île %d : statue hors de la placette" % seed_value)
	# La corniche monte sans marche infranchissable, du pied au plateau.
	var steep := 0.0
	var s := 2.0
	while s < float(site.foot) - 2.0:
		var a := DragonPlan.point(site, s, 0.0)
		var b := DragonPlan.point(site, s + 2.0, 0.0)
		steep = maxf(steep, absf(d.height_at(a.x, a.y) - d.height_at(b.x, b.y)) / maxf(a.distance_to(b), 0.01))
		s += 2.0
	_check(steep < IslandData.MAX_WALK_SLOPE, "île %d : sentier trop raide (%.2f)" % [seed_value, steep])
	_check(site.rocks.size() == DragonCatalog.ROCKS and site.rocks.all(func(rock: Vector2) -> bool:
		return rock.distance_to(site.pos) < DragonCatalog.PLATEAU and d.buildings.any(func(b: Dictionary) -> bool:
			return b.kind == DragonCatalog.SOLID and Vector2(b.pos.x, b.pos.z).distance_to(rock) < 1.5 and absf(b.pos.y - top) < 2.0 and b.size.y > 1.8)),
			"île %d : pas de rochers où se couvrir" % seed_value)
	print("Île %d : sommet à %.0f m, sentier de %.0f m, pente au plus %.2f" % [seed_value, top, float(site.foot), steep])


## Sur chacune des trois montagnes : la rafale emporte vers le bas tout ce qui n'est pas derrière une colonne,
## puis laisse le temps d'atteindre la suivante, même en marchant ; et personne ne monte sans s'abriter.
func _test_wind() -> void:
	for seed_value: int in PEAKS:
		_data = _island(seed_value)
		_check_gusts("île %d (%s)" % [seed_value, _data.dragon.layout])
		_check_shelters("île %d (%s)" % [seed_value, _data.dragon.layout])
		_check_climb("île %d (%s)" % [seed_value, _data.dragon.layout])
	_data = _island(PEAKS[0])
	_check_wind_rules()


## Partout sur le sentier, et en l'air au-dessus ; jamais en silence : on la voit se lever avant.
func _check_gusts(where: String) -> void:
	var site: Dictionary = _data.dragon
	var tried := 0
	var astray := 0    # poussée ailleurs que vers le bas
	var weak := 0      # moins vite qu'on ne court
	var never := 0     # un endroit sans rafale, ou sans calme assez long
	var unseen := 0    # emporté sans l'avoir vue venir
	var untold := 0    # wait() dit autre chose que push()
	var spared := 0    # épargné ailleurs que là où elle naît et meurt, ou emporté là où elle ne se voit pas
	var s := float(WIND.from) + 1.0
	while s < float(WIND.to) - 0.5:
		for across: float in [-DragonCatalog.RAMP_HALF + 1.0, 0.0, DragonCatalog.RAMP_HALF - 1.0]:
			if DragonWind.sheltered(Vector2(s, across)):
				continue
			tried += 1
			var p := _on_path(Vector2(s, across))
			var down := DragonPlan.point(site, s + 0.5, across) - DragonPlan.point(site, s - 0.5, across)
			var strongest := 0.0
			var calm := 0.0
			var longest := 0.0
			var seen := 0.0
			for k in roundi(2.0 * float(WIND.every) / 0.1):
				var time := START + k * 0.1
				var push := DragonWind.push(site, p, time)
				var speed := push.length()
				if speed == 0.0:
					calm += 0.1
					longest = maxf(longest, calm)
					untold += int(DragonWind.wait(site, s, time) <= 0.0 and DragonWind.pressure(site, s, time) > 0.0)
				else:
					untold += int(DragonWind.wait(site, s, time) > 0.0)
					var ends := s < float(WIND.from) + float(WIND.soft) or s > float(WIND.to) - float(WIND.soft) # elle y naît, elle y meurt
					unseen += int(calm > 0.0 and k > 20 and seen < float(WIND.swell) * (0.45 if ends else 0.7))
					calm = 0.0
					astray += int(push.y != 0.0 or Vector2(push.x, push.z).normalized().dot(down.normalized()) < 0.97)
					astray += int(not DragonWind.push(site, p + Vector3.UP * 3.0, time).is_equal_approx(push)) # sauter n'y change rien
				seen = DragonWind.strength(site, s, time)
				strongest = maxf(strongest, speed)
			if not DragonWind.blows(s):
				spared += int(strongest > 0.0 or minf(s - float(WIND.from), float(WIND.to) - s) > float(WIND.soft) * 0.5)
				continue
			weak += int(strongest <= Rules.RUN_SPEED)
			never += int(strongest == 0.0 or longest < 4.0)
		s += 3.0
	_check(tried > 80, "%s : presque partout à l'abri (%d endroits exposés)" % [where, tried])
	_check(astray == 0, "%s : la rafale n'emporte pas vers le bas du sentier (%d fois)" % [where, astray])
	_check(weak == 0, "%s : on remonte la rafale en courant (%d endroits)" % [where, weak])
	_check(spared == 0, "%s : la rafale n'emporte pas là où elle se voit, et seulement là (%d endroits)" % [where, spared])
	_check(never == 0, "%s : sans rafale ou sans calme (%d endroits)" % [where, never])
	_check(unseen == 0, "%s : la rafale frappe sans s'être levée (%d fois)" % [where, unseen])
	_check(untold == 0, "%s : l'attente annoncée est fausse (%d fois)" % [where, untold])
	_check(DragonWind.push(site, _on_path(Vector2(60.0, 0.0), float(WIND.high) + 1.0), _moment(60.0, true)) == Vector3.ZERO,
			"%s : le vent du sentier souffle jusque dans le ciel" % where)


## Derrière chaque colonne, jamais rien ; devant et de l'autre côté du sentier, si. Et la colonne arrête, laisse
## passer à côté d'elle, et l'on tient debout derrière.
func _check_shelters(where: String) -> void:
	var site: Dictionary = _data.dragon
	var server := MatchServer.new()
	server.start(_data, 1, 1)
	var ground: RefCounted = server.sim.ground
	server.sim.dragon.open(server.sim)
	for k in Layouts.COLUMNS.size():
		var behind := DragonWind.shelter(k)
		var gust := _moment(behind.x, true)
		for t in 200:
			if DragonWind.push(site, _on_path(behind), START + t * 0.1) != Vector3.ZERO:
				_check(false, "%s : derrière la colonne %d, la rafale emporte" % [where, k])
				break
		var ahead := Vector2(float(Layouts.COLUMNS[k][0]) - Layouts.COLUMN.z, behind.y)
		_check(DragonWind.push(site, _on_path(ahead), gust) != Vector3.ZERO, "%s : devant la colonne %d, on est à l'abri" % [where, k])
		_check(DragonWind.push(site, _on_path(Vector2(behind.x, -behind.y)), gust) != Vector3.ZERO, "%s : loin de la colonne %d, on est à l'abri" % [where, k])
		var stand := _on_path(behind)
		_check(ground.is_free(stand.x, stand.z), "%s : pas de place derrière la colonne %d" % [where, k])
		var middle := _on_path(Vector2(Layouts.COLUMNS[k][0], behind.y))
		_check(not ground.is_free(middle.x, middle.z), "%s : on traverse la colonne %d" % [where, k])
		var beside := _on_path(Vector2(Layouts.COLUMNS[k][0], 0.0))
		_check(ground.is_free(beside.x, beside.z), "%s : la colonne %d barre le sentier" % [where, k])


## Du pied au sommet, de colonne en colonne, en suivant les pas des joueurs automatiques : chaque calme suffit
## pour atteindre la suivante en marchant. Et d'une traite, même à cheval, la rafale vous prend toujours.
func _check_climb(where: String) -> void:
	var stops: Array[Vector2] = [Vector2(float(WIND.to) + 1.0, 0.0)]
	for k in range(Layouts.COLUMNS.size() - 1, -1, -1):
		stops.append(DragonWind.shelter(k))
	stops.append(Vector2(float(WIND.from) - 0.5, 0.0))
	for k in stops.size() - 1:
		for turn in 6: # six rafales de suite : elles n'ont pas toutes la même durée
			var from := START + turn * float(WIND.every)
			var ways := range(0, 90).filter(func(t: int) -> bool: return _hop(stops[k], stops[k + 1], Rules.WALK_SPEED, from + t * 0.1))
			_check(not ways.is_empty(), "%s : en marchant, on n'atteint pas l'abri suivant depuis %s (rafale %d)" % [where, stops[k], turn])
	for pace: float in [Rules.RUN_SPEED, 13.0]:
		var through := range(0, 180).filter(func(t: int) -> bool: return _hop(stops[0], stops[-1], pace, START + t * 0.1))
		_check(through.is_empty(), "%s : à %.1f m/s, on monte d'une traite sans que le vent vous prenne" % [where, pace])


## Aller de là à là sans qu'aucune rafale n'emporte, parti à cette heure.
func _hop(from: Vector2, to: Vector2, pace: float, time: float) -> bool:
	var at := from
	for step in 400:
		if DragonWind.push(_data.dragon, _on_path(at), time) != Vector3.ZERO:
			return false
		if at.distance_to(to) < 0.4:
			return true
		at = at.move_toward(DragonHunt.round_columns(at, to), pace * 0.05)
		time += 0.05
	return false


## Ce que le serveur accepte, et ce que le vent fait aux joueurs, aux montures et aux bots.
func _check_wind_rules() -> void:
	var f := _begin()
	var sim := _server.sim
	var site: Dictionary = _data.dragon
	sim.dragon.open(sim)
	var here := Vector2(60.0, 0.0)
	var flat := DragonPlan.along(site, here.x, here.y)
	var down := Vector3(flat.x, 0.0, flat.y)
	var far := float(WIND.slack) + 0.5
	var stand := func(where: Vector2, time: float, up := 0.0) -> void:
		sim.time = time
		f.pos = _on_path(where, up)
		sim.dragon.claim_ok(sim, f, f.pos + down * 5.0) # remet le compte à zéro
	var gust := _moment(here.x, true)
	var calm := _moment(here.x, false)
	for crouched: bool in [false, true]:
		f.crouched = crouched
		f.intent.crouch = crouched
		stand.call(here, gust)
		_check(not sim.dragon.claim_ok(sim, f, f.pos - down * far), "on remonte contre la rafale (accroupi : %s)" % crouched)
		stand.call(here, gust, 2.0)
		_check(not sim.dragon.claim_ok(sim, f, f.pos - down * far), "en sautant, on remonte contre la rafale (accroupi : %s)" % crouched)
		stand.call(here, calm)
		_check(sim.dragon.claim_ok(sim, f, f.pos - down * far), "entre deux rafales, on ne monte pas (accroupi : %s)" % crouched)
	f.crouched = false
	f.intent.crouch = false
	# Par petits pas non plus.
	stand.call(here, gust)
	var gained := 0.0
	for step in 40:
		if not sim.dragon.claim_ok(sim, f, f.pos - down * 0.3):
			break
		f.pos -= down * 0.3
		gained += 0.3
	_check(gained <= float(WIND.slack), "par petits pas, on remonte %.1f m contre la rafale" % gained)
	stand.call(here, gust)
	_check(sim.dragon.claim_ok(sim, f, f.pos + down * 3.0), "la rafale emporte sans que le serveur l'accepte")
	_check(sim.dragon.run_bonus(sim, f) >= float(WIND.push), "emporté, on passe pour un tricheur")
	stand.call(here, calm + 1.0)
	_check(sim.dragon.run_bonus(sim, f) == 0.0, "le serveur accorde la vitesse du vent sans vent")
	stand.call(DragonWind.shelter(4) + Vector2(1.5, 0.0), _moment(DragonWind.shelter(4).x, true))
	_check(sim.dragon.claim_ok(sim, f, _on_path(DragonWind.shelter(4) - Vector2(0.4, 0.0))), "à l'abri, on ne bouge plus")
	# Ni bottes, ni monture ne remontent ; personne n'est retenu dans la descente, et l'on choisit son côté.
	var push := DragonWind.push(site, _on_path(here), gust)
	var aside := flat.orthogonal() * 4.0
	for pace: float in [Rules.RUN_SPEED, 13.0, 30.0]:
		_check(DragonWind.blown(push, -flat * pace).dot(flat) >= float(WIND.push) - 0.001, "à %.0f m/s, on remonte la rafale" % pace)
	_check(DragonWind.blown(push, flat * 13.0).is_equal_approx(flat * 13.0), "la rafale freine la descente")
	_check(DragonWind.blown(push, aside).distance_to(aside + flat * float(WIND.push)) < 0.01, "dans la rafale, on ne se déplace plus de côté")
	_check(DragonWind.blown(Vector3.ZERO, aside) == aside, "sans rafale, le vent change l'allure")
	# Un bot immobile y est emporté, un bot qui monte aussi ; derrière sa colonne, il tient.
	for climbing: float in [0.0, 1.0]:
		stand.call(here, gust)
		var before := f.pos
		f.pos -= down * climbing
		sim.dragon.carry(sim, f, before, 0.25)
		_check((f.pos - before).dot(down) > 1.5, "la rafale n'emporte pas un bot (qui monte : %s)" % (climbing > 0.0))
		_check(absf(f.pos.y - _data.surface_at(f.pos.x, f.pos.z)) < 0.05, "emporté, un bot quitte le sol")
	# On l'entend du sentier, moins à l'abri, pas de loin, et elle s'annonce avant d'emporter.
	var din := func(where: Vector3, time: float) -> Vector2: return DragonWind.heard(site, where, time)
	var open: Vector2 = din.call(_on_path(here), gust)
	var lee: Vector2 = din.call(_on_path(DragonWind.shelter(4)), _moment(DragonWind.shelter(4).x, true))
	_check(open.x > 0.9 and lee.x > 0.2 and lee.x < open.x * 0.8, "la rafale s'entend à %.2f sur le sentier et à %.2f derrière sa colonne" % [open.x, lee.x])
	_check((din.call(_on_path(here), calm + 1.0) as Vector2).x < 0.3, "entre deux rafales, le vent s'entend autant")
	_check(din.call(_on_path(here) + down * 400.0, gust) == Vector2.ZERO, "la rafale s'entend à 400 m")
	var warned := false
	for k in 20:
		warned = warned or ((din.call(_on_path(here), gust - 1.0 - k * 0.1) as Vector2).y > 0.4
				and DragonWind.push(site, _on_path(here), gust - 1.0 - k * 0.1) == Vector3.ZERO)
	_check(warned, "la rafale emporte sans s'être annoncée")
	stand.call(DragonWind.shelter(4), _moment(DragonWind.shelter(4).x, true))
	var kept := f.pos
	sim.dragon.carry(sim, f, kept, 0.25)
	_check(f.pos == kept, "la rafale emporte un bot à l'abri")
	_check(DragonWind.threatens(site, _on_path(here), gust) and not DragonWind.threatens(site, _on_path(DragonWind.shelter(4)), gust)
			and not DragonWind.threatens(site, _on_path(here), calm + 0.5), "le conseil de s'abriter ne vient pas au bon moment")


## Un point du sentier, « up » mètres au-dessus.
func _on_path(where: Vector2, up := 0.0) -> Vector3:
	var at := DragonPlan.point(_data.dragon, where.x, where.y)
	return Vector3(at.x, DragonPlan.ramp_y(_data.dragon, where.x) + up, at.y)


## La prochaine heure où la rafale souffle là depuis un moment et pour un moment encore ; ou, calme, celle où
## elle vient de retomber.
func _moment(s: float, blowing: bool) -> float:
	var time := START
	while time < START + 3.0 * float(WIND.every):
		time += 0.05
		var wait := DragonWind.wait(_data.dragon, s, time)
		var before := DragonWind.wait(_data.dragon, s, time - 1.0)
		if (wait == 0.0 and before == 0.0 and DragonWind.wait(_data.dragon, s, time + 0.8) == 0.0) if blowing else (wait > 0.0 and before == 0.0):
			return time
	_check(false, "à %.0f m du sommet, jamais de %s" % [s, "rafale" if blowing else "calme"])
	return START


## Porte ouverte : le sommet se gagne par la corniche, pas par la falaise.
func _test_cliff() -> void:
	var f := _begin()
	var sim := _server.sim
	var site: Dictionary = _data.dragon
	sim.dragon.open(sim)
	var out := Vector2.from_angle(float(site.turn0) + PI)
	var low: Vector2 = site.pos + out * (DragonCatalog.PLATEAU + DragonPlan.TOP_RIM + 6.0)
	var edge: Vector2 = site.pos + out * (DragonCatalog.PLATEAU - 1.0)
	var top := Vector3(edge.x, site.y, edge.y)
	f.pos = Vector3(low.x, _data.height_at(low.x, low.y), low.y)
	_check(not sim.dragon.claim_ok(sim, f, top), "on entre sur le plateau depuis la falaise")
	var ledge := DragonPlan.point(site, 6.0, 0.0)
	f.pos = Vector3(ledge.x, DragonPlan.ramp_y(site, 6.0), ledge.y)
	var arrival := DragonPlan.point(site, 0.0, -DragonCatalog.RAMP_HALF)
	_check(sim.dragon.claim_ok(sim, f, Vector3(arrival.x, site.y, arrival.y)), "la corniche ne mène plus au sommet")
	var rim: Vector2 = site.pos + out * (DragonCatalog.PLATEAU + 3.0)
	f.pos = Vector3(rim.x, site.y - 2.0, rim.y)
	_check(sim.dragon.claim_ok(sim, f, top), "du bord du plateau, on ne revient pas")


## Sur toute la largeur de la corniche, le sol est celui du sentier, celui que montre le modèle, et le serveur y
## admet un joueur : ni bosse au pied de la paroi, ni trou au bord du vide.
func _test_wall_foot() -> void:
	for seed_value: int in ISLANDS:
		_data = _island(seed_value)
		var site: Dictionary = _data.dragon
		var f := _begin()
		var sim := _server.sim
		sim.dragon.open(sim)
		var worst := 0.0
		var refused := 0
		var tried := 0
		var s := 4.0
		while s < float(site.foot) - 1.0:
			for across: float in [-1.0, -0.75, -0.4, 0.0, 0.4, 0.75, 1.0]:
				var at := DragonPlan.point(site, s, across * (DragonCatalog.RAMP_HALF - 0.5))
				if not sim.ground.is_free(at.x, at.y):
					continue # une colonne, un rocher
				tried += 1
				var ground := sim.ground.ground_y(at.x, at.y)
				worst = maxf(worst, absf(ground - DragonPlan.ramp_y(site, s)))
				f.pos = Vector3(at.x, ground, at.y)
				sim._budget.erase(f.id)
				sim._footing.erase(f.id)
				refused += int(not sim._apply_claim(f, f.pos))
			s += 1.0
		_check(tried > 800, "île %d : la corniche est encombrée (%d places libres)" % [seed_value, tried])
		_check(worst < 0.8, "île %d : le sol s'écarte du sentier de %.1f m" % [seed_value, worst])
		_check(refused == 0, "île %d : %d places refusées à un joueur sur la corniche" % [seed_value, refused])


## La porte ouverte, les bots trouvent le chemin du sommet, sur chaque île, pas à pas permis.
func _test_bots_path() -> void:
	for seed_value: int in ISLANDS:
		var d := _island(seed_value)
		var server := MatchServer.new()
		server.start(d, 1, 1)
		var nav: RefCounted = server.nav
		var court: int = nav.nearest_walkable(d.dragon.court)
		var top: int = d.index_at(d.dragon.pos.x, d.dragon.pos.y)
		_check(nav.field_to(d.dragon.pos)[court] < 0, "île %d : les bots montent porte close" % seed_value)
		server.sim.dragon.open(server.sim)
		server.tick()
		var field: PackedInt32Array = nav.field_to(d.dragon.pos)
		_check(nav.dragon_open and field[court] >= 0, "île %d : porte ouverte, les bots ne trouvent pas le sommet" % seed_value)
		var c := court
		var walked := true
		while field[court] >= 0 and c != field[c] and walked:
			var a := d.cell_pos(c)
			var b := d.cell_pos(field[c])
			for k in range(1, 9):
				var p := a.lerp(b, k / 8.0)
				walked = walked and server.sim.ground.is_free(p.x, p.y)
			c = field[c]
		_check(walked, "île %d : le chemin des bots traverse un obstacle" % seed_value)
		_check(field[court] < 0 or d.cell_pos(c).distance_to(d.cell_pos(top)) < 8.0, "île %d : le chemin n'arrive pas" % seed_value)


## Un bot en état, parti pour la quête : il lit la stèle, ouvre la porte, monte et brise l'œuf.
## Derrière un rocher, le bot blessé en fait le tour au lieu de pousser contre lui.
func _test_around_rock() -> void:
	for seed_value: int in PEAKS:
		_data = _island(seed_value)
		_begin()
		_server.sim.dragon.open(_server.sim)
		var ground: RefCounted = _server.sim.ground
		var site: Dictionary = _data.dragon
		_check(site.rock_closed.count(false) >= 4, "île %d : %d rochers où se cacher du dragon" % [seed_value, site.rock_closed.count(false)])
		for n: int in site.rocks.size():
			var rock: Vector2 = site.rocks[n]
			for k in 8:
				var side := Vector2.from_angle(TAU * k / 8.0)
				var pos := rock + side * (float(site.rock_reach[n]) + 0.6)
				var goal := DragonHunt.cover(site, n, rock + side * 10.0)
				if not DragonHunt.open_at(site, n, goal) or not DragonHunt.open_at(site, n, pos):
					continue # une pierre du bord ferme ce côté-là : personne n'y va, ni n'en vient
				var struck := 0
				for step in 200:
					pos = pos.move_toward(DragonHunt.around(site, pos, goal), 0.2)
					struck += int(not ground.is_free(pos.x, pos.y))
				_check(pos.distance_to(goal) < 0.5 and struck == 0, "île %d, rocher %d, côté %d : arrivé à %.1f m, %d pas dans un rocher"
						% [seed_value, n, k, pos.distance_to(goal), struck])


## Sur chaque montagne : un écho juste éveille son gardien, son feu court jusqu'à la porte ; une erreur éteint
## tout ; l'énigme résolue, la porte s'enfonce de toute sa hauteur ; l'œuf brisé, le nid s'affaisse.
func _test_site() -> void:
	for seed_value: int in PEAKS:
		_data = _island(seed_value)
		_begin()
		var where := "île %d (%s)" % [seed_value, _data.dragon.layout]
		var client := MatchClient.new()
		client.dragon = {"s": DragonQuest.SEALED, "lit": 0, "egg": 0, "order": [2, 0, 1]}
		var site := DragonSiteView.new()
		root.add_child(site)
		site.setup(_data, client)
		var pass_time := func(seconds: float) -> void:
			for k in roundi(seconds / 0.05):
				site._process(0.05)
		pass_time.call(1.0)
		for k in 3:
			var at: Vector2 = _data.dragon.statues[k]
			var foot: Vector3 = site._statues[k].foot()
			_check(Vector2(foot.x, foot.z).distance_to(at) < 2.6, "%s : le gardien %d est dessiné à %.1f m de l'endroit où on le frappe" % [where, k, Vector2(foot.x, foot.z).distance_to(at)])
			_check(not site._crystals[k].visible and site._statues[k].wake < 0.3, "%s : le gardien %d luit avant son écho" % [where, k])
			_check(site._trails[k].farthest(foot) > 8.0, "%s : le feu du gardien %d ne va nulle part" % [where, k])
		var egg: Vector3 = site._egg.foot()
		_check(egg.distance_to(_data.dragon.egg) < 1.6, "%s : l'œuf est dessiné à %.1f m de l'endroit où on le frappe" % [where, egg.distance_to(_data.dragon.egg)])
		var dull: float = site._gate.wake
		client.dragon.lit = 1
		client.dragon_news.emit("echo", {"k": 2, "ok": true, "n": 1, "pos": Vector3.ZERO})
		pass_time.call(0.1)
		_check(site._crystals[2].visible and site._running.has(2) and site._statues[2].wake > 1.0, "%s : l'écho juste n'éveille pas son gardien" % where)
		_check(absf(site._gate.wake - dull) < 0.02, "%s : la porte s'éveille avant que le feu l'atteigne" % where)
		pass_time.call(3.0)
		_check(site._running.is_empty() and site._gate.wake > dull + 0.1, "%s : le feu n'atteint pas la porte" % where)
		client.dragon.lit = 0
		client.dragon_news.emit("echo", {"k": 0, "ok": false, "n": 0, "pos": Vector3.ZERO})
		pass_time.call(2.0)
		_check(not site._crystals.any(func(n: Node3D) -> bool: return n.visible) and site._statues[2].wake < 0.3
				and absf(site._gate.wake - dull) < 0.02, "%s : une erreur n'éteint pas tout" % where)
		client.dragon = {"s": DragonQuest.OPEN, "lit": 3, "egg": 2}
		pass_time.call(0.1)
		_check(site._open and (not is_instance_valid(site._wall) or site._wall.is_queued_for_deletion()) and site._gate.visible,
				"%s : la porte ouverte barre encore, ou disparaît d'un coup" % where)
		var top: float = site._gate.position.y + site._gate.tall()
		pass_time.call(1.4)
		_check(site._gate.position.y + site._gate.tall() < top - 0.5, "%s : la porte ne s'enfonce pas" % where)
		pass_time.call(2.5)
		_check(not site._gate.visible, "%s : la porte reste là" % where)
		client.dragon = {"s": DragonQuest.AWAKE, "lit": 3, "egg": 3}
		pass_time.call(1.5)
		_check(not site._egg.visible and site._shell.visible and site._nest.scale.y < 0.5, "%s : l'œuf brisé ou le nid écrasé ne se voient pas" % where)
		site.free()
