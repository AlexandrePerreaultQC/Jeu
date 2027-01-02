extends RefCounted
## Les animaux et les habitants d'une partie : placement, recherche, crimes et morts.
## MatchSim les fait agir ; creature_director.gd décide pour eux.

const BossWake := preload("res://src/creatures/boss_wake.gd")
const Stats := preload("res://src/game/stats.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Music := preload("res://src/game/music.gd")
const Tunes := preload("res://src/audio/tunes.gd")
const Riding := preload("res://src/game/riding.gd")
const Trading := preload("res://src/game/trading.gd")
const StableCatalog := preload("res://src/world/stable_catalog.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Breeds := preload("res://src/creatures/breeds.gd")
const Folk := preload("res://src/creatures/folk.gd")
const Archery := preload("res://src/creatures/archery.gd")
const CampRaids := preload("res://src/creatures/camp_raids.gd")
const Leash := preload("res://src/creatures/leash.gd")
const Routine := preload("res://src/creatures/routine.gd")
const Alarm := preload("res://src/creatures/alarm.gd")
const Convoy := preload("res://src/creatures/convoy.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const CoastPlan := preload("res://src/world/coast_plan.gd")
const CaveNet := preload("res://src/world/cave_net.gd")

const FIRST_ID := 1001
const HASH := 16.0           ## côté des cases de recherche : un village en tient des dizaines
const GARRISON_GROUP := 999
const CREW_GROUP := 2000     ## bande des habitants du premier lieu ; puis un par lieu
const STABLE_GROUP := 6000 ## les chevaux attachés aux écuries
const LAIR_GROUP := 3000
const CAVE_GROUP := 4000     ## bande de la première grotte ; puis une par grotte
const ROOM_SHARE := 0.65     ## les monstres d'une salle se tiennent dans cette part du milieu
const HUMAN_WAKE := 140.0     ## un humain à cette distance : il vit à chaque tic
const BOT_WAKE := 55.0        ## un bot : un tic sur Rules.SLEEP_TICKS
const WAKE_EVERY := 10        ## tics entre deux vérifications
## Un paisible (habitant, cheval) au calme, sans humain à HUMAN_WAKE ni bot à BOT_CLOSE,
## vit encore plus lentement : personne ne peut le voir, il n'a rien à décider de pressé.
const CALM_TEMPERS := ["meek", "tame"]
const BOT_CLOSE := 25.0
const CALM_TICKS := Rules.SLEEP_TICKS * 2

var list: Array[Creature] = []   ## vivants et morts, dans l'ordre des numéros
var bosses: Array[Creature] = [] ## les mini-boss, dans l'ordre des repaires
var casters: Array[Creature] = [] ## tout ce qui a des attaques annoncées (boss_moves.gd)
var _yielded := false            ## la garnison s'est retirée devant la brume finale
var rng := RandomNumberGenerator.new()
var routine := Routine.new()     ## la journée des habitants
var alarm := Alarm.new()         ## ce qu'ils font quand on se bat au village
var convoy := Convoy.new()       ## la charrette à attaquer et son escorte

var _sim: WeakRef                ## MatchSim, qui nous détient
var _cells := {}                 ## Vector2i -> Array des vivants
var _infos := {}                 ## numéro -> ce que voient les clients, pour ce tic
var _infos_tick := -1
var _assaults: Array[Array] = [] ## [victime, coupable] du tic


## reach : IslandData.walk_field(), déjà calculé pour le butin.
func setup(sim: RefCounted, match_seed: int, reach: PackedInt32Array) -> void:
	_sim = weakref(sim)
	list.clear()
	bosses.clear()
	casters.clear()
	_yielded = false
	_cells.clear()
	_assaults.clear()
	# Un hasard à part : changer la faune ne déplace pas le butin.
	rng.seed = sim.seed_for("population")
	_place_wildlife(sim, reach)
	_place_villagers(sim, reach)
	_place_garrison(sim)
	_place_crews(sim)
	_place_bosses(sim)
	for c in casters:
		BossWake.start(sim, c)
	_place_taverns(sim)
	# En dernier et avec leur propre hasard : les autres gardent numéros et places.
	var kept := rng.state
	rng.seed = sim.seed_for("habitants")
	_place_newcomers(sim, reach)
	_arm_guards()
	rng.seed = sim.seed_for("bandes")
	_ready_camps(sim)
	rng.seed = sim.seed_for("faune ajoutée")
	_place_wildlife(sim, reach, true)
	rng.seed = sim.seed_for("grottes")
	_place_caves(sim)
	rng.seed = sim.seed_for("sheep")
	_place_livestock(sim)
	rng.seed = sim.seed_for("ecuries")
	_place_stabled(sim)
	rng.seed = sim.seed_for("races")
	Breeds.assign(list, _lairs(), rng, sim.data)
	rng.seed = sim.seed_for("gens")
	Folk.assign(list, rng)
	rng.state = kept
	for c in list:
		if c.stats.temper == "guard" and c.village >= 0:
			Leash.bind(c, sim.data.villages[c.village])
	routine.setup(sim, list, reach)
	alarm.setup(sim, match_seed, list, reach)
	convoy.setup(sim, match_seed)
	_wake_all(sim, range(list.size()))


# --- Placement ---------------------------------------------------------------

## « late » : les entrées ajoutées depuis, placées à la fin avec leur propre hasard.
func _place_wildlife(sim: RefCounted, reach: PackedInt32Array, late := false) -> void:
	var data: IslandData = sim.data
	var group := 2000 if late else 1000 # les villages prennent les premiers numéros
	for line in Catalog.WILDLIFE:
		if line.get("late", false) != late:
			continue
		var risky: bool = Catalog.KINDS[line.kind].temper in Catalog.DANGEROUS
		var share := MatchSettings.factor(data.settings,
				"horses" if Catalog.KINDS[line.kind].temper == "tame" else "animals")
		for n in roundi(int(line.groups) * share):
			group += 1
			var centre := _wild_spot(data, reach, line, risky)
			if centre == Vector2.INF:
				continue
			for k in rng.randi_range(line.size[0], line.size[1]):
				var p := _near(sim, reach, centre, 7.0)
				if p != Vector2.INF:
					_add(sim, line.kind, p, group, -1)


func _wild_spot(data: IslandData, reach: PackedInt32Array, line: Dictionary, risky: bool) -> Vector2:
	for attempt in 400:
		var i := rng.randi_range(0, IslandData.N * IslandData.N - 1)
		if reach[i] < 0 or data.inland[i] < line.from or data.inland[i] > line.to:
			continue
		var p := data.cell_pos(i)
		if maxf(absf(p.x), absf(p.y)) < IslandData.CASTLE_HALF + 25.0:
			continue
		var ok := true
		for v in data.villages:
			ok = ok and p.distance_to(v.pos) > float(v.radius) + Catalog.WILD_VILLAGE_GAP
		if ok and risky:
			for s in data.spawns:
				ok = ok and Vector2(s.x, s.z).distance_to(p) > Catalog.WILD_SPAWN_GAP
		if ok:
			return p
	return Vector2.INF


func _place_villagers(sim: RefCounted, reach: PackedInt32Array) -> void:
	var data: IslandData = sim.data
	for index in data.villages.size():
		var v := data.villages[index]
		var rooms: Array[Vector2] = []
		for home: Dictionary in sim.ground.homes.list:
			if home.village == index and not home.vacant and sim.ground.homes.open_cell(data, home.outside, reach) >= 0:
				rooms.append(home.middle)
		var crew: Dictionary = CoastPlan.folk(v) if v.has("coast") else Catalog.VILLAGERS[v.tier]
		for kind: String in crew:
			var share := MatchSettings.factor(data.settings,
					"guards" if Catalog.KINDS[kind].temper == "guard" else "villagers")
			for n in roundi(int(crew[kind]) * share):
				var p := Vector2.INF
				if Catalog.KINDS[kind].temper == "meek" and not rooms.is_empty() \
						and rng.randf() < Catalog.INDOORS:
					p = rooms.pop_at(rng.randi_range(0, rooms.size() - 1))
				else:
					for attempt in 10: # personne n'habite une maison abandonnée
						p = _near(sim, reach, v.pos, float(v.radius) * 0.75)
						if not sim.ground.homes.at(p.x, p.y).get("vacant", false):
							break
				if p != Vector2.INF:
					_add(sim, kind, p, index, index)


## D'autres habitants ordinaires (Catalog.CIVILIANS), à côté de ceux déjà placés.
func _place_newcomers(sim: RefCounted, reach: PackedInt32Array) -> void:
	var data: IslandData = sim.data
	var settled := list.duplicate()
	for index in data.villages.size():
		var v := data.villages[index]
		var civilians := 0
		for c: Creature in settled:
			if c.village == index and c.stats.temper == "meek" and not c.stats.has("plays"):
				civilians += 1
		var rooms: Array[Vector2] = [] # maisons habitées où il n'y a encore personne
		for home: Dictionary in sim.ground.homes.list:
			if home.village == index and not home.vacant \
					and sim.ground.homes.open_cell(data, home.outside, reach) >= 0 \
					and not settled.any(func(c: Creature) -> bool: return c.home == home.middle):
				rooms.append(home.middle)
		var kinds: Array = Catalog.NEWCOMERS[v.tier]
		for n in roundi(civilians * (float(Catalog.CIVILIANS.factor) - 1.0)):
			var p := Vector2.INF
			if not rooms.is_empty() and rng.randf() < Catalog.INDOORS:
				p = rooms.pop_at(rng.randi_range(0, rooms.size() - 1))
			else:
				for attempt in 10:
					p = _near(sim, reach, v.pos, float(v.radius) * 0.75)
					if p != Vector2.INF and not sim.ground.homes.at(p.x, p.y).get("vacant", false):
						break
			if p == Vector2.INF: # place introuvable : près de la place du village
				p = _near(sim, reach, v.pos, float(v.radius))
			if p != Vector2.INF:
				_add(sim, kinds[n % kinds.size()], p, index, index)


## Une part des gardes de chaque village, et de la garnison, prend une arme à distance.
func _arm_guards() -> void:
	var data: IslandData = _sim.get_ref().data
	for index in data.villages.size():
		Archery.equip(list.filter(func(c: Creature) -> bool:
			return c.village == index and c.stats.temper == "guard"), data.villages[index].tier, rng)
	Archery.equip(list.filter(func(c: Creature) -> bool:
		return c.group == GARRISON_GROUP and not c.stats.get("boss", false)), "castle", rng)


## Le seigneur et sa garde, dans la salle du trône (hors de walk_field : elle est fermée).
func _place_garrison(sim: RefCounted) -> void:
	for line: Array in Catalog.CASTLE.crew:
		var c := _add(sim, line[0], line[1], GARRISON_GROUP, -1)
		c.heading = PI # face à la porte
		if c.stats.has("moves"):
			c.steady_until = INF
			casters.append(c)


## La brume finale gagne la salle : la garnison s'en va, sans butin.
func _yield_hall(sim: RefCounted) -> void:
	_yielded = true
	var gone := false
	for c in list.duplicate():
		if c.alive and c.stats.has("domain"):
			gone = true
			c.boss.erase("cast")
			remove(c)
	if gone:
		sim.events.append({"t": "yield"})


## Les habitants des lieux (PlaceCatalog « crew »), chacun à sa place.
func _place_crews(sim: RefCounted) -> void:
	for k in sim.data.places.size():
		var place: Dictionary = sim.data.places[k]
		for line: Array in PlaceCatalog.PLACES[place.kind].get("crew", []):
			if Catalog.KINDS[line[0]].get("livestock", false) or rng.randf() >= float(line[2]):
				continue
			var p: Vector2 = place.pos + (line[1] as Vector2).rotated(-place.rot)
			for attempt in 40: # un meuble ou un arbre à cette place : juste à côté
				if sim.ground.is_free(p.x, p.y):
					break
				p += Vector2.from_angle(rng.randf() * TAU) * 0.5
			_add(sim, line[0], p, CREW_GROUP + k, -1)


## Le tireur et les sorties de chaque bande de camp (camp_raids.gd).
func _ready_camps(sim: RefCounted) -> void:
	for k in sim.data.places.size():
		var band := list.filter(func(c: Creature) -> bool: return c.group == CREW_GROUP + k)
		if not band.is_empty():
			CampRaids.setup(sim, sim.data.places[k], band, rng)


## Les chevaux attachés devant les écuries, de la qualité de la zone (stable_catalog.gd),
## les meilleurs près du centre. Leur nombre suit le réglage « horses ».
func _place_stabled(sim: RefCounted) -> void:
	var data: IslandData = sim.data
	var share := MatchSettings.factor(data.settings, "horses")
	var best := StableCatalog.best(data.stables)
	for n in data.stables.size():
		var stable: Dictionary = data.stables[n]
		var kinds: Array = StableCatalog.BEST if n in best \
				else StableCatalog.mounts(data.inland[data.index_at(stable.pos.x, stable.pos.y)])
		var count := roundi(rng.randi_range(StableCatalog.HORSES[0], StableCatalog.HORSES[1]) * share)
		var first := rng.randi_range(0, StableCatalog.HITCH.size() - 1)
		for k in mini(count, StableCatalog.HITCH.size()):
			var kind: String = kinds[rng.randi_range(0, kinds.size() - 1)]
			var local: Vector2 = StableCatalog.HITCH[(first + k) % StableCatalog.HITCH.size()] + Vector2(0, StableCatalog.BACK[kind])
			var p: Vector2 = stable.pos + local.rotated(-stable.rot)
			var c := _add(sim, kind, p, STABLE_GROUP + n, -1)
			c.roam_now = StableCatalog.TETHER
			var to: Vector2 = stable.pos + Vector2(local.x, 0.0).rotated(-stable.rot) - p
			c.heading = atan2(-to.x, -to.y)


## Le bétail des lieux (« livestock »), à part et en dernier : il ne déplace personne d'autre.
## Son nombre suit le réglage « animals ».
func _place_livestock(sim: RefCounted) -> void:
	var share := MatchSettings.factor(sim.data.settings, "animals")
	for k in sim.data.places.size():
		var place: Dictionary = sim.data.places[k]
		for line: Array in PlaceCatalog.PLACES[place.kind].get("crew", []):
			if not Catalog.KINDS[line[0]].get("livestock", false) or rng.randf() >= float(line[2]) * share:
				continue
			var p: Vector2 = place.pos + (line[1] as Vector2).rotated(-place.rot)
			for attempt in 40:
				if sim.ground.is_free(p.x, p.y):
					break
				p += Vector2.from_angle(rng.randf() * TAU) * 0.5
			_add(sim, line[0], p, CREW_GROUP + k, -1)


## Un mini-boss au milieu de chaque repaire.
func _place_bosses(sim: RefCounted) -> void:
	for k in sim.data.lairs.size():
		var lair: Dictionary = sim.data.lairs[k]
		var c := _add(sim, lair.boss, lair.pos, LAIR_GROUP + k, -1)
		c.steady_until = INF # rien ne le fait vaciller : ses coups vont au bout
		bosses.append(c)
		casters.append(c)


## Les boss de l'île -> place de leur repaire.
func _lairs() -> Dictionary:
	var out := {}
	for c in bosses:
		out[c.kind] = c.home
	return out


## Les monstres des grottes (CaveCatalog « crew »), selon le niveau du secteur, chacun dans une
## salle de son rôle. « patrol » : une bande qui fait le tour de toutes les salles.
func _place_caves(sim: RefCounted) -> void:
	var share := MatchSettings.factor(sim.data.settings, "animals")
	for k in sim.data.caves.size():
		var cave: Dictionary = sim.data.caves[k]
		for line: Array in cave.spec.crew[cave.tier]:
			var rooms: Array = CaveNet.rooms(cave, line[2])
			var round := {}
			if line[2] == "patrol":
				var stops := PackedVector2Array()
				for room: Dictionary in rooms:
					stops.append(CaveNet.spot(cave, Vector2(room.at)))
				round = {"stops": stops, "at": rng.randi_range(0, stops.size() - 1), "until": -1.0}
			for n in roundi(int(line[1]) * share):
				var room: Dictionary = rooms[n % rooms.size() if round.is_empty() else round.at]
				for attempt in 40:
					var p := CaveNet.spot(cave, Vector2(room.at) + Vector2(room.half) * ROOM_SHARE
							* Vector2(rng.randf_range(-1.0, 1.0), rng.randf_range(-1.0, 1.0)))
					if sim.ground.is_free(p.x, p.y):
						var c := _add(sim, line[0], p, CAVE_GROUP + k, -1)
						c.round = round
						if c.stats.has("archer"):
							Archery.arm(c, c.stats.archer)
						break


## Qui se tient dans les bâtiments des villages (HomeCatalog « crew ») : le musicien sur son
## estrade, face à la salle, et les habitués tournés vers lui.
func _place_taverns(sim: RefCounted) -> void:
	for home: Dictionary in sim.ground.homes.list:
		var crew: Array = home.plan.get("crew", [])
		if home.village < 0 or home.vacant or crew.is_empty():
			continue
		var player := Vector2.INF
		for seat: Dictionary in crew:
			var at: Vector3 = home.xf * Vector3(seat.at.x, 0, seat.at.y)
			var c := _add(sim, seat.kind, Vector2(at.x, at.z), home.village, home.village)
			c.perch = seat.lift
			for spot: Vector2 in home.plan.spots:
				var safe: Vector3 = home.xf * Vector3(spot.x, 0, spot.y)
				c.refuges.append(Vector2(safe.x, safe.z))
			if c.stats.has("plays"):
				player = c.home
				c.post_heading = atan2(-home.xf.basis.z.x, -home.xf.basis.z.z) # vers la porte
				c.lift = c.perch
				var songs := Tunes.of(c.stats.plays)
				c.tune_next = rng.randi_range(0, songs.size() - 1)
				Music.start(sim, c, songs[c.tune_next])
			elif player != Vector2.INF:
				var to := player - c.home
				c.post_heading = atan2(-to.x, -to.y)
			c.heading = c.post_heading


## Y a-t-il un hors-la-loi vivant à moins de radius de ce point ?
func outlaws_near(p: Vector2, radius: float) -> bool:
	for c in near(Vector3(p.x, 0.0, p.y), radius):
		if c.stats.get("outlaw", false):
			return true
	return false


## Le hors-la-loi vivant qui loge le plus près de ce point, à moins de radius ; null sinon.
func outlaw_by(p: Vector2, radius: float) -> Creature:
	var found: Creature = null
	for c in near(Vector3(p.x, 0.0, p.y), radius):
		if c.stats.get("outlaw", false) and (found == null
				or p.distance_squared_to(c.home) < p.distance_squared_to(found.home)):
			found = c
	return found


## Un point libre et accessible à pied autour de centre.
func _near(sim: RefCounted, reach: PackedInt32Array, centre: Vector2, radius: float) -> Vector2:
	for attempt in 60:
		var p := centre + Vector2.from_angle(rng.randf() * TAU) * radius * sqrt(rng.randf())
		if reach[sim.data.index_at(p.x, p.y)] >= 0 and sim.ground.is_free(p.x, p.y):
			return p
	return Vector2.INF


## Une créature de plus, ajoutée en cours de partie (entraînement, essais). ranged : son arme de
## tireur (Catalog.RANGED), donnée avant de choisir son apparence.
func add(sim: RefCounted, kind: String, p: Vector2, group: int, village: int, ranged := "") -> Creature:
	var c := _add(sim, kind, p, group, village)
	if ranged != "":
		Archery.arm(c, ranged)
	Folk.join(c, list)
	return c


## La fait disparaître : ni butin, ni événement. Un cavalier doit d'abord être descendu.
func remove(c: Creature) -> void:
	c.alive = false
	c.span_ticks = 0
	_cells[c.cell].erase(c)


func _add(sim: RefCounted, kind: String, p: Vector2, group: int, village: int) -> Creature:
	var c := Creature.new()
	c.setup(FIRST_ID + list.size(), kind, Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y))
	c.group = group
	c.village = village
	c.heading = rng.randf() * TAU
	c.deals = Trading.stock(kind, rng)
	list.append(c)
	_enter(c)
	return c


# --- Recherche ---------------------------------------------------------------

func find(id: int) -> Creature:
	return list[id - FIRST_ID]


static func is_creature(id: int) -> bool:
	return id >= FIRST_ID


## Vivants à moins de radius (distance horizontale).
func near(pos: Vector3, radius: float) -> Array[Creature]:
	var found: Array[Creature] = []
	for cx in range(floori((pos.x - radius) / HASH), floori((pos.x + radius) / HASH) + 1):
		for cz in range(floori((pos.z - radius) / HASH), floori((pos.z + radius) / HASH) + 1):
			var cell: Variant = _cells.get(Vector2i(cx, cz))
			if cell == null:
				continue
			for c: Creature in cell:
				var at := c.pos
				var dx := at.x - pos.x
				var dz := at.z - pos.z
				if dx * dx + dz * dz <= radius * radius:
					found.append(c)
	return found


## Ce qu'un joueur voit des créatures autour de lui. Le même dictionnaire sert à tous les
## joueurs d'un tic : le lire seulement.
func infos(pos: Vector3, radius: float) -> Array[Dictionary]:
	var tick: int = _sim.get_ref().tick
	if tick != _infos_tick:
		_infos_tick = tick
		_infos = {}
	var out: Array[Dictionary] = []
	for c in near(pos, radius):
		if not _infos.has(c.id):
			_infos[c.id] = {"id": c.id, "kind": c.kind, "pos": c.pos, "heading": c.heading,
					"speed": c.speed, "weapon": c.weapon(), "armor": c.armor, "shield": c.shield,
					"guard": c.guard, "stagger": c.stagger_left > 0.0, "rider": c.rider}
			if c.breed > 0: # la première race va sans dire
				_infos[c.id]["breed"] = c.breed
			if c.draw >= 0.0:
				_infos[c.id]["draw"] = c.draw
			if c.tune >= 0:
				_infos[c.id]["air"] = c.tune
				_infos[c.id]["air_t"] = c.tune_since
			if c.lift > 0.0 and c.stats.has("post"):
				_infos[c.id]["lift"] = c.lift
			if c.asleep:
				_infos[c.id]["sleep"] = true
			if c.cowering:
				_infos[c.id]["crouch"] = true
			if c.stats.get("boss", false):
				_infos[c.id]["health"] = c.hp / float(c.stats.hp)
				if c.foe != 0:
					_infos[c.id]["fight"] = true # sa musique (audio/music_director.gd)
				if BossWake.busy(c):
					_infos[c.id]["wake"] = BossWake.progress(_sim.get_ref(), c)
		out.append(_infos[c.id])
	return out


static func _key(pos: Vector3) -> Vector2i:
	return Vector2i(floori(pos.x / HASH), floori(pos.z / HASH))


func _enter(c: Creature) -> void:
	c.cell = _key(c.pos)
	if not _cells.has(c.cell):
		_cells[c.cell] = []
	_cells[c.cell].append(c)


## Absent (boss_wake.gd) : personne ne le voit ni ne le touche, jusqu'à « show ».
func hide(c: Creature) -> void:
	c.unseen = true
	_cells.get(c.cell, []).erase(c)


func show(c: Creature) -> void:
	if not c.unseen:
		return
	c.unseen = false
	_enter(c)


## Pose une créature ailleurs, sans marcher : seulement quand personne ne peut le voir.
func relocate(c: Creature, p: Vector2) -> void:
	c.pos = Vector3(p.x, _sim.get_ref().ground.ground_y(p.x, p.y), p.y)
	c.path = PackedVector2Array()
	c.speed = 0.0
	moved(c)


## À appeler après tout déplacement.
func moved(c: Creature) -> void:
	if not c.unseen and _key(c.pos) != c.cell:
		_cells[c.cell].erase(c)
		_enter(c)


# --- Tour de jeu -------------------------------------------------------------

## Durée du pas de ce tic, 0 s'il attend. Vaut pour le tic qui vient (sim.tick + 1).
func step_dt(c: Creature, sim: RefCounted) -> float:
	if not c.alive or c.rider != 0:
		return 0.0
	if c.span_ticks == 1 or sim.time < c.engaged_until:
		return Rules.TICK
	if c.span_ticks > 1 and (sim.tick + 1 + c.id) % c.span_ticks == 0:
		return Rules.TICK * c.span_ticks
	return 0.0


## Réveille ou endort, par petits lots.
func update_awake(sim: RefCounted) -> void:
	if not _yielded and sim.gate_time >= 0.0 and float(Catalog.CASTLE.yield_radius) > 0.0 \
			and float(sim.mist.radius) <= float(Catalog.CASTLE.yield_radius):
		_yield_hall(sim)
	_wake_all(sim, range(sim.tick % WAKE_EVERY, list.size(), WAKE_EVERY))


## Les places des combattants sont relevées une fois pour tout le lot.
func _wake_all(sim: RefCounted, indexes: Array) -> void:
	var humans := PackedVector3Array()
	var anyone := PackedVector3Array()
	for f: Fighter in sim.fighters:
		if f.alive:
			anyone.append(f.pos)
	for f: Fighter in sim.watched():
		humans.append(f.pos)
	for k: int in indexes:
		if list[k].alive:
			_wake(list[k], humans, anyone)


func _wake(c: Creature, humans: PackedVector3Array, anyone: PackedVector3Array) -> void:
	var at := c.pos
	for p in humans:
		if p.distance_squared_to(at) < HUMAN_WAKE * HUMAN_WAKE:
			c.span_ticks = 1
			return
	c.span_ticks = 0
	var calm: bool = c.foe == 0 and c.duty == "" and c.stats.temper in CALM_TEMPERS
	for p in anyone:
		var gap := p.distance_squared_to(at)
		if gap < BOT_WAKE * BOT_WAKE:
			c.span_ticks = CALM_TICKS if calm else Rules.SLEEP_TICKS
			if not calm or gap < BOT_CLOSE * BOT_CLOSE:
				c.span_ticks = Rules.SLEEP_TICKS
				break
	if c.foe != 0 or c.duty in ["ring", "look"]: # en chasse ou en alerte, même loin de tous
		c.span_ticks = Rules.SLEEP_TICKS


# --- Crimes ------------------------------------------------------------------

## Un combattant vient de prendre un objet qui appartient au village.
func theft(f: Fighter) -> void:
	Stats.add(f, "thefts")
	if theft_seen(f): # même déjà recherché : le nouveau crime repousse l'oubli
		_accuse(f, "theft")
	else:
		Stats.add(f, "unseen_thefts")


## Un habitant le voit-il voler ? Accroupi, il faut être bien plus près.
func theft_seen(f: Fighter) -> bool:
	return seen(f, Catalog.WITNESS_SIGHT * (Rules.CROUCH_WITNESS if f.crouched else 1.0))


## Un habitant voit-il ce combattant ?
func seen(f: Fighter, radius: float, except: Creature = null) -> bool:
	var sim: RefCounted = _sim.get_ref()
	if sim.is_hidden(f):
		return false
	for c in near(f.pos, radius):
		if c != except and c.is_resident() and not c.asleep and not c.stats.get("outlaw", false) \
				and not c.stats.has("convoy") \
				and _notices(c, f, sim):
			return true
	return false


func _notices(c: Creature, f: Fighter, sim: RefCounted) -> bool:
	var to := Vector2(f.pos.x - c.pos.x, f.pos.z - c.pos.z)
	if to.length() > Catalog.WITNESS_NEAR * (Rules.CROUCH_WITNESS if f.crouched else 1.0):
		var ahead := Vector2(0, -1).rotated(-c.heading)
		if absf(ahead.angle_to(to)) > deg_to_rad(Catalog.WITNESS_ANGLE):
			return false
	return sim.ground.line_clear(c.pos + Vector3.UP * Rules.SHOT_HEIGHT,
			f.pos + Vector3.UP * Rules.SHOT_HEIGHT)


## Coup porté à un habitant ou à un animal, jugé à la fin du tic.
func struck(c: Creature, by: int) -> void:
	_assaults.append([c, by])


## Frapper un habitant est un crime si la victime survit ou si un autre le voit.
func judge() -> void:
	_forget()
	if _assaults.is_empty():
		return
	var sim: RefCounted = _sim.get_ref()
	for pair in _assaults:
		var victim: Creature = pair[0]
		if victim.stats.has("convoy"): # un crime aux yeux de la seule escorte
			if not is_creature(pair[1]):
				convoy.accuse(sim, pair[1])
			continue
		if not victim.is_resident() or victim.stats.has("domain") or victim.stats.get("outlaw", false) \
				or is_creature(pair[1]):
			continue
		var f: Fighter = sim.being(pair[1])
		if (victim.alive or seen(f, Catalog.ASSAULT_SIGHT, victim)):
			_accuse(f, "assault")
	_assaults.clear()


## Faute de nouveau crime, les gardes finissent par oublier.
func _forget() -> void:
	var sim: RefCounted = _sim.get_ref()
	for f: Fighter in sim.fighters:
		if f.alive and f.wanted and sim.time >= f.wanted_until:
			f.wanted = false
			sim.events.append({"t": "forgiven", "id": f.id})


## Recherché par tous les gardes de l'île, pour WANTED_SECONDS ; un nouveau crime repart de zéro.
func _accuse(f: Fighter, crime: String) -> void:
	var sim: RefCounted = _sim.get_ref()
	var known := f.wanted
	f.wanted = true
	f.wanted_until = sim.time + Catalog.WANTED_SECONDS
	for c in near(f.pos, Catalog.ALARM_RADIUS):
		if c.stats.temper == "guard" and c.foe == 0 and Leash.allows(c, f, false):
			c.foe = f.id
			c.in_reach_since = -1.0
			c.span_ticks = maxi(c.span_ticks, 1)
	if not known:
		sim.events.append({"t": "crime", "id": f.id, "crime": crime})


# --- Mort --------------------------------------------------------------------

func kill(c: Creature, by: int) -> void:
	var sim: RefCounted = _sim.get_ref()
	c.alive = false
	if c.rider != 0:
		Riding.dismount(sim, sim.being(c.rider), true)
	if c.mate != 0:
		Riding.leave(sim, sim.being(c.mate))
	c.speed = 0.0
	c.swing = ""
	c.guard = false
	remove(c)
	sim.events.append({"t": "slain", "id": c.id, "by": by, "kind": c.kind})
	# Un boss abattu compte pour toute l'équipe de qui porte le dernier coup (challenges.gd).
	if c.stats.get("boss", false) and by >= 1 and by <= sim.fighters.size():
		for mate: Fighter in sim.members(sim.fighters[by - 1].team):
			sim.events.append({"t": "boss_beaten", "id": mate.id, "kind": c.kind})
	for drop: Array in c.stats.drops:
		if rng.randf() < float(drop[3]):
			sim._drop(c.pos, drop[0], drop[1], drop[2])
