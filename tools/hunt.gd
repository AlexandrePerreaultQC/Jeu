extends SceneTree
## Chasse aux bogues : joue des parties de bots en vérifiant à chaque tic que l'état reste
## possible (vie, sac, place, rangs, compte des vivants, objets), et relève qui reste coincé,
## qui tourne en rond, ce que personne ne peut ramasser et l'équilibre des armes.
## Une ligne JSON par partie dans --out, résumée par tools/hunt_report.py (docs/chasse.md).
##   godot --headless --path . -s tools/hunt.gd -- --first=1 --matches=5 --out=/tmp/a.jsonl
## --mode=duo     mode de jeu, ou « all » : change à chaque partie
## --monkeys=4    joueurs fictifs aux gestes tirés au sort, qui passent par le vrai codage
##                réseau et par MatchClient
## --wild         réglages de partie tirés au sort (match_settings.gd)
## --beach        avec le choix de la plage
## --online       numéro secret et adversaires cachés, comme en réseau
## --dragon       le sentier ouvert d'emblée, des bots et les joueurs fictifs posés sur la
##                montagne avec de bonnes armes, l'œuf brisé après DRAGON_HATCH s
## --trace=ID,DE,A  suit ce combattant ou cette créature entre ces secondes de jeu (rejouer la
##                  même partie avec les mêmes autres options)

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const LocalLink := preload("res://src/net/local_link.gd")
const Wire := preload("res://src/net/wire.gd")
const Codec := preload("res://src/net/codec.gd")
const Trading := preload("res://src/game/trading.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const MAX_TICKS := 28 * 60 * 20
const LOOK_EVERY := 20         ## tics entre deux relevés de place
const WINDOW := 15             ## relevés comparés : 15 s
const STUCK_MOVE := 2.0        ## m : tout le relevé tient là-dedans, on est coincé
const CIRCLE_PATH := 45.0      ## m parcourus sans sortir de CIRCLE_ROOM : on tourne en rond
const CIRCLE_ROOM := 6.0
const EXAMPLES := 6            ## exemples gardés par sorte d'anomalie et par partie
const SINK := 0.6              ## m sous le sol
const HOVER := 1.5             ## m au-dessus
const DRAGON_HATCH := 40.0     ## s de jeu avant que l'œuf se brise (--dragon)
const DRAGON_BOTS := 12        ## bots posés sur la montagne (--dragon)


## Le lien d'un joueur fictif : tout passe par le codage du réseau.
class WireLink extends LocalLink:
	var broken := 0

	func send(msg: Dictionary) -> void:
		super.send(Codec.read(var_to_bytes(msg)))

	func poll() -> Array[Dictionary]:
		var out: Array[Dictionary] = []
		for msg in super.poll():
			var back: Variant = Wire.unpack(Wire.pack(msg))
			if typeof(back) != TYPE_DICTIONARY:
				broken += 1
				continue
			out.append(back)
		return out


var _errors := ErrorCounter.new()
var _started := false
var _found := {}     ## sorte -> {count, examples}
var _server: MatchServer
var _trails := {}    ## numéro -> Array de relevés [place, veut avancer]
var _flagged := {}   ## numéro -> instant du dernier signalement
var _dice := RandomNumberGenerator.new()
var _trace := []     ## [numéro, de, à] de --trace
var _dragon := false ## --dragon


func _process(_delta: float) -> bool:
	if _started:
		quit(1) # _run s'est interrompu : erreur de script
		return true
	_started = true
	_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	var args := {"first": "1", "matches": "1", "mode": Rules.DEFAULT_MODE, "monkeys": "0", "out": ""}
	for arg in OS.get_cmdline_user_args():
		var parts := arg.trim_prefix("--").split("=")
		args[parts[0]] = parts[1] if parts.size() > 1 else "1"
	var out: FileAccess = null
	if args.out != "":
		out = FileAccess.open(args.out, FileAccess.WRITE)
	if args.has("trace"):
		var parts: PackedStringArray = args.trace.split(",")
		_trace = [int(parts[0]), float(parts[1]), float(parts[2])]
	_dragon = args.has("dragon")
	var bad := 0
	for k in int(args.matches):
		var number := int(args.first) + k
		var mode: String = args.mode
		if mode == "all":
			mode = Rules.MODES.keys()[number % Rules.MODES.size()]
		var result := _play(number, mode, int(args.monkeys), args.has("wild"), args.has("beach"),
				args.has("online"))
		bad += int(not result.found.is_empty())
		if out != null:
			out.store_line(JSON.stringify(result))
			out.flush()
		var kinds := []
		for kind: String in result.found:
			kinds.append("%s %d" % [kind, result.found[kind].count])
		print("Partie %d (%s) : %.0f s de jeu, %.0f s réelles, %s" % [number, mode, result.time,
				result.real, "rien" if kinds.is_empty() else ", ".join(kinds)])
	print("RÉSUMÉ : %s partie(s), %d avec anomalie, %d erreur(s) de script" % [args.matches, bad,
			_errors.count])
	quit(0 if _errors.count == 0 else 1)


func _note(kind: String, detail: Dictionary) -> void:
	if not _found.has(kind):
		_found[kind] = {"count": 0, "examples": []}
	_found[kind].count += 1
	if _found[kind].examples.size() < EXAMPLES:
		if _server.sim != null:
			detail["t"] = snappedf(_server.sim.time, 0.1)
		_found[kind].examples.append(detail)


static func _at(p: Vector3) -> Array:
	return [snappedf(p.x, 0.1), snappedf(p.y, 0.1), snappedf(p.z, 0.1)]


func _play(number: int, mode: String, monkeys: int, wild: bool, beach: bool, online: bool) -> Dictionary:
	_found = {}
	_trails.clear()
	_flagged.clear()
	_dice.seed = hash([number, "chasse"])
	var start := Time.get_ticks_msec()
	var settings := MatchSettings.defaults()
	if wild:
		for entry in MatchSettings.SETTINGS:
			if _dice.randf() < 0.5:
				settings[entry.key] = _dice.randi_range(entry.min, entry.max)
		settings = MatchSettings.clean(settings)
	_server = MatchServer.new()
	_server.beach_choice = beach
	var data: IslandData = IslandGenerator.generate(number, settings)
	_server.start(data, number, monkeys, mode, "", number * 7 + 1 if online else 0)
	var sim := _server.sim
	var players: Array = []
	for id in range(1, monkeys + 1):
		var link := WireLink.new(_server, id)
		var client := MatchClient.new()
		client.setup(link, data)
		players.append({"client": client, "link": link, "f": sim.fighters[id - 1], "goal": 0,
				"until": 0.0, "act": {}})
	var errors := _errors.count
	var dragon_fight := _dragon and sim.dragon.active
	var dragon_log := {"start": -1.0, "end": -1.0, "hp": 1.0, "flights": 0, "resets": 0}
	var last_share := 1.0
	var posted := false
	var deaths := []
	var over := 0
	var gates_at := -1.0
	var tick := 0
	var worst := 0.0
	var cap := MAX_TICKS * maxi(MatchSettings.value(settings, "mist_pace"), 100) / 100
	while sim.winner_id == 0 and sim.tick < cap and tick < cap + 3000:
		tick += 1
		for player: Dictionary in players:
			_monkey(player)
		var before := Time.get_ticks_usec()
		_server.tick()
		worst = maxf(worst, (Time.get_ticks_usec() - before) / 1000.0)
		if sim.tick == 0:
			continue # choix de la plage
		if dragon_fight:
			if not posted:
				posted = true
				_post_on_mountain(monkeys)
			if sim.dragon.state < sim.dragon.AWAKE and sim.time >= DRAGON_HATCH:
				sim.dragon.hatch(sim)
				dragon_log.start = sim.time
			var beast: Fighter = sim.dragon.beast
			if beast != null:
				var share: float = beast.hp / float(beast.stats.hp)
				if not beast.pos.is_finite() or is_nan(share) or share > 1.001:
					_note("dragon impossible", {"pos": str(beast.pos), "share": share})
				if share > last_share + 0.3:
					dragon_log.resets += 1
				last_share = share
				dragon_log.hp = snappedf(minf(dragon_log.hp, maxf(share, 0.0)), 0.01)
				dragon_log.flights = maxi(dragon_log.flights, sim.dragon._flights)
				if not beast.alive and dragon_log.end < 0.0:
					dragon_log.end = sim.time
		for e in sim.events:
			if e.t == "died":
				var f: Fighter = sim.fighters[e.id - 1]
				var by := ""
				if e.by != 0:
					by = "bot" if sim.being(e.by).kind == "" else sim.being(e.by).kind
				deaths.append({"id": e.id, "t": snappedf(sim.time, 0.1), "cause": e.cause, "by": by,
						"at": _at(f.pos), "human": f.human, "rank": e.rank})
			elif e.t == "over":
				over += 1
			elif e.t == "gates":
				gates_at = sim.time
		_check_fighters()
		if tick % LOOK_EVERY == 0:
			_look()
		if not _trace.is_empty() and sim.time >= _trace[1] and sim.time <= _trace[2] and tick % 10 == 0:
			_print_trace(sim.being(_trace[0]))
		if _errors.count > errors:
			_note("erreur de script", {"count": _errors.count - errors})
			errors = _errors.count
			if _found["erreur de script"].count > 5:
				break
	if sim.winner_id == 0:
		_note("partie sans fin", {"alive": sim.alive_count})
	elif over != 1:
		_note("annonces de fin", {"count": over})
	_check_ranks()
	_check_loot()
	for player: Dictionary in players:
		player.client.update(1.0)
		_check_client(player)
	var winner := {}
	if sim.winner_id != 0:
		var f: Fighter = sim.fighters[sim.winner_id - 1]
		winner = {"id": f.id, "weapons": f.weapons, "armor": f.armor, "shield": f.shield,
				"boots": f.boots, "kills": f.kills, "human": f.human}
	var stock := {}
	for item: Dictionary in sim.loot.values():
		var key: String = item.item if item.kind == "weapon" else item.kind
		stock[key] = stock.get(key, 0) + 1
	var result := {"island": number, "mode": mode, "monkeys": monkeys, "settings": settings if wild else {},
			"time": sim.time, "gates": gates_at, "deaths": deaths, "winner": winner, "counts": sim.counts,
			"left": stock, "found": _found, "worst_ms": worst, "tally": _tally(),
			"real": (Time.get_ticks_msec() - start) / 1000.0}
	if dragon_fight:
		result["dragon"] = dragon_log
	return result


## Pose les joueurs fictifs sur le plateau, et des bots sur la placette, la corniche et le
## sommet, pour voir ce qu'ils y font (ils n'y montent pas d'eux-mêmes).
func _post_on_mountain(monkeys: int) -> void:
	var sim := _server.sim
	var dragon: Dictionary = sim.data.dragon
	sim.dragon.open(sim)
	var ids: Array = range(1, monkeys + 1)
	for k in DRAGON_BOTS:
		ids.append(monkeys + 1 + k)
	for k in ids.size():
		var f: Fighter = sim.fighters[ids[k] - 1]
		var p: Vector2
		var y: float = dragon.y
		if f.human or k % 3 == 0: # le plateau
			p = (dragon.pos as Vector2) + Vector2.from_angle(k * 2.4) * (10.0 + k % 3 * 3.0)
		else: # la corniche, du haut jusqu'à la placette
			var along := _dice.randf() * (float(dragon.foot) + 8.0)
			p = DragonPlan.point(dragon, along, _dice.randf_range(-4.0, 4.0))
			y = DragonPlan.ramp_y(dragon, along)
		if not sim.ground.is_free(p.x, p.y, y):
			continue
		f.pos = Vector3(p.x, sim.ground.ground_y(p.x, p.y, y), p.y)
		if f.human or k % 3 == 0:
			f.weapons[0] = "sword"
			f.armor = 3
			f.shield = 2


func _tally() -> Dictionary:
	var sum := {}
	for f in _server.sim.fighters:
		for key: String in f.tally:
			if f.tally[key] is float or f.tally[key] is int:
				sum[key] = snappedf(sum.get(key, 0.0) + float(f.tally[key]), 0.1)
	return sum


# --- Ce qui doit toujours être vrai ------------------------------------------

func _check_fighters() -> void:
	var sim := _server.sim
	var alive := 0
	for f in sim.fighters:
		if not f.alive:
			if f.rank == 0 and sim.members(f.team).all(func(m: Fighter) -> bool: return not m.alive):
				_note("mort sans rang", {"id": f.id})
			continue
		alive += 1
		if not f.pos.is_finite() or maxf(absf(f.pos.x), absf(f.pos.z)) > IslandData.HALF:
			_note("place impossible", {"id": f.id, "pos": str(f.pos)})
		if is_nan(f.hp) or f.hp <= 0.0 or f.hp > Rules.MAX_HP + 0.001:
			_note("vie impossible", {"id": f.id, "hp": f.hp})
		if is_nan(f.stamina) or f.stamina < 0.0 or f.stamina > Rules.MAX_STAMINA + 0.001:
			_note("endurance impossible", {"id": f.id, "stamina": f.stamina})
		if f.arrows < 0 or f.arrows > Rules.MAX_ARROWS:
			_note("flèches impossibles", {"id": f.id, "arrows": f.arrows})
		var bag := 0
		for kind: String in f.supplies:
			var count: int = f.supplies[kind]
			bag += count
			if count < 0 or count > int(Rules.CONSUMABLES[kind].stack):
				_note("sac impossible", {"id": f.id, "kind": kind, "count": count})
		if bag > Rules.BAG_SIZE:
			_note("sac trop plein", {"id": f.id, "supplies": f.supplies.duplicate()})
		for key: String in f.weapons:
			if key != "" and not Rules.WEAPONS.has(key):
				_note("arme inconnue", {"id": f.id, "weapon": key})
		if f.mount != null and (not f.mount.alive or f.mount.rider != f.id
				or f.mount.pos.distance_to(f.pos) > 2.0):
			_note("monture perdue", {"id": f.id, "alive": f.mount.alive, "rider": f.mount.rider,
					"gap": f.mount.pos.distance_to(f.pos)})
		if f.rank != 0 and sim.winner_id == 0:
			_note("vivant déjà classé", {"id": f.id, "rank": f.rank})
	if alive != sim.alive_count:
		_note("compte des vivants", {"count": sim.alive_count, "real": alive})


## Relevé d'une fois par seconde : coincés, enfoncés, volants, dans un mur.
func _look() -> void:
	var sim := _server.sim
	for f in sim.fighters:
		if not f.alive:
			_trails.erase(f.id)
			continue
		_look_ground(f)
		if f.human:
			continue
		var brain: RefCounted = _server.bots.brains.get(f.id)
		if brain == null:
			continue
		var wants: bool = f.intent.move_dir != Vector3.ZERO and brain.mode != brain.Mode.FIGHT
		_trail(f, wants, "bot", {"mode": brain.Mode.keys()[brain.mode], "move": brain.Move.keys()[brain._move],
				"goal": str(brain._goal), "loot": brain._loot, "chest": brain._chest,
				"tries": brain._stuck_count, "gates": sim.gate_time >= 0.0,
				"lead": brain.team.leader.id if brain.team.leader != null else 0})
	for c in sim.population.list:
		if not c.alive or c.span_ticks == 0 or c.rider != 0:
			_trails.erase(c.id)
			continue
		if not c.pos.is_finite() or is_nan(c.hp):
			_note("créature impossible", {"kind": c.kind, "pos": str(c.pos), "hp": c.hp})
			continue
		_look_ground(c)
		_trail(c, c.intent.move_dir != Vector3.ZERO and c.foe == 0, "créature", {"kind": c.kind,
				"home": str(c.home), "place": c.place, "duty": c.duty})


func _look_ground(f: Fighter) -> void:
	var sim := _server.sim
	var what := {"id": f.id, "kind": f.kind, "pos": _at(f.pos), "human": f.human}
	var floor_y: float = sim.ground.ground_y(f.pos.x, f.pos.z, f.pos.y)
	if f.human: # il nage et saute
		floor_y = maxf(floor_y, sim.SWIM_Y)
	if f.pos.y < floor_y - SINK:
		_once("sous le sol", f, what)
	elif f.pos.y > floor_y + HOVER and not f.human and not (f.kind != "" and f.boss.get("aloft", false)):
		_once("en l'air", f, what)
	if not f.human and f.mount == null and not sim.ground.is_free(f.pos.x, f.pos.z, f.pos.y):
		var key := "mur%d" % f.id
		_flagged[key] = _flagged.get(key, 0) + 1
		if _flagged[key] == 10: # dix secondes d'affilée
			_note("dans un obstacle", what)
	else:
		_flagged.erase("mur%d" % f.id)


## Un signalement par corps et par minute.
func _once(kind: String, f: Fighter, detail: Dictionary) -> void:
	var key := kind + str(f.id)
	if _server.sim.time - _flagged.get(key, -100.0) >= 60.0:
		_flagged[key] = _server.sim.time
		_note(kind, detail)


func _trail(f: Fighter, wants: bool, who: String, detail: Dictionary) -> void:
	var trail: Array = _trails.get_or_add(f.id, [])
	if not wants: # arrêt voulu ou combat : on repart de zéro
		trail.clear()
		return
	trail.append(Vector2(f.pos.x, f.pos.z))
	if trail.size() <= WINDOW:
		return
	trail.pop_front()
	var room := Rect2(trail[0], Vector2.ZERO)
	var path := 0.0
	for k in range(1, trail.size()):
		room = room.expand(trail[k])
		path += trail[k].distance_to(trail[k - 1])
	var wide := maxf(room.size.x, room.size.y)
	detail.merge({"id": f.id, "pos": _at(f.pos), "wide": snappedf(wide, 0.1), "path": snappedf(path, 0.1),
			"near": _near(f.pos)})
	if wide < STUCK_MOVE:
		_note(who + " coincé", detail)
		trail.clear()
	elif wide < CIRCLE_ROOM and path > CIRCLE_PATH:
		_note(who + " en rond", detail)
		trail.clear()


## Ce qui se trouve ici : maison, pont, château, grotte, eau.
func _near(p: Vector3) -> String:
	var sim := _server.sim
	var out := []
	var home: Dictionary = sim.ground.homes.at(p.x, p.z)
	if not home.is_empty():
		out.append("maison %d %s" % [home.index, sim.data.buildings[home.index].get("kind", "")])
	if sim.ground.on_bridge(p.x, p.z):
		out.append("pont")
	if maxf(absf(p.x), absf(p.z)) < 64.0:
		out.append("château")
	if not sim.data.dragon.is_empty() and Vector2(p.x, p.z).distance_to(sim.data.dragon.pos) < 90.0:
		out.append("montagne")
	if sim.data.height_at(p.x, p.z) < 0.0:
		out.append("eau")
	if sim.ground.decks.raised(p):
		out.append("hauteur")
	return ", ".join(out)


func _check_ranks() -> void:
	var sim := _server.sim
	if sim.winner_id == 0:
		return
	var teams := {}
	for f in sim.fighters:
		if f.rank == 0:
			_note("sans rang à la fin", {"id": f.id, "alive": f.alive})
		if teams.has(f.team) and teams[f.team] != f.rank:
			_note("équipe aux rangs différents", {"team": f.team})
		teams[f.team] = f.rank
	var ranks := teams.values()
	ranks.sort()
	if ranks != range(1, teams.size() + 1):
		_note("rangs en double", {"ranks": ranks})


## Objets que personne ne peut ramasser : sous le sol, hors de l'île ou loin de toute
## case où l'on marche.
func _check_loot() -> void:
	var sim := _server.sim
	for item: Dictionary in sim.loot.values():
		var p: Vector3 = item.pos
		var what := {"kind": item.kind, "item": item.item, "pos": _at(p), "near": _near(p), "owner": item.owner}
		if not p.is_finite() or item.kind != "weapon" and item.amount <= 0:
			_note("objet impossible", what)
			continue
		if p.y < sim.ground.ground_y(p.x, p.z, p.y) - SINK:
			_note("objet enterré", what)
		var reached := false
		for ring: float in [0.0, 0.8, 1.6]:
			for turn in (1 if ring == 0.0 else 8):
				var q := Vector2(p.x, p.z) + Vector2.from_angle(turn * TAU / 8.0) * ring
				reached = reached or sim.ground.is_free(q.x, q.y, p.y)
		if not reached:
			_note("objet hors d'atteinte", what)


func _check_client(player: Dictionary) -> void:
	var sim := _server.sim
	if player.link.broken > 0:
		_note("message illisible", {"count": player.link.broken})
	if player.client.winner_id != sim.winner_id:
		_note("le client ignore la fin", {"id": player.f.id, "client": player.client.winner_id})
	if absi(player.client.alive - sim.alive_count) > 0:
		_note("le client compte mal les vivants", {"id": player.f.id, "client": player.client.alive,
				"real": sim.alive_count})


func _print_trace(f: Fighter) -> void:
	var sim := _server.sim
	var line := "%.1f pos %s vivant %s libre %s dir %s v %.1f" % [sim.time, _at(f.pos), f.alive,
			sim.ground.is_free(f.pos.x, f.pos.z, f.pos.y), f.intent.move_dir.snappedf(0.01), f.speed]
	if f.kind != "":
		line += " chemin %s@%d/%d chez %s adversaire %d devoir %s" % [f.path.slice(f.path_at,
				f.path_at + 3), f.path_at, f.path.size(), f.home, f.foe, f.duty]
	else:
		var b: RefCounted = _server.bots.brains.get(f.id)
		if b != null:
			line += " %s/%s but %s chemin %s@%d/%d meneur %s" % [b.Mode.keys()[b.mode],
					b.Move.keys()[b._move], b._goal, b._path.slice(b._path_at, b._path_at + 3),
					b._path_at, b._path.size(), _at(b.team.leader.pos) if b.team.leader != null else []]
	print(line + " [" + _near(f.pos) + "]")


# --- Joueur fictif ------------------------------------------------------------

## Va de but en but et presse tout ce qui se presse, au hasard mais pareil à chaque essai.
func _monkey(player: Dictionary) -> void:
	var sim := _server.sim
	var client: MatchClient = player.client
	var f: Fighter = player.f
	client.update(Rules.TICK)
	if not client.landing.is_empty():
		if _dice.randf() < 0.05:
			client.send_beach(_dice.randi_range(-2, 40))
		if _dice.randf() < 0.02:
			client.send_skip()
		return
	if not f.alive:
		if _dice.randf() < 0.02:
			client.request_watch(_dice.randi_range(-1, 1))
		return
	var act: Dictionary = player.act
	if sim.time >= player.until:
		player.until = sim.time + _dice.randf_range(0.2, 2.5)
		if _dice.randf() < 0.1:
			player.goal = _dice.randi()
		act = {"stop": _dice.randf() < 0.15, "run": _dice.randf() < 0.7, "attack": _dice.randf() < 0.35,
				"block": _dice.randf() < 0.25, "crouch": _dice.randf() < 0.15,
				"turn": _dice.randf_range(-0.6, 0.6)}
		player.act = act
	if _dice.randf() < 0.08:
		var action: String = MatchServer.ACTIONS[_dice.randi_range(0, MatchServer.ACTIONS.size() - 1)]
		var value := _dice.randi_range(0, 5)
		match action:
			"roll":
				value = _dice.randi_range(0, 359)
			"pickup":
				value = Rules.PICK_NEAREST if _dice.randf() < 0.8 or client.loot.is_empty() \
						else client.loot.keys()[_dice.randi_range(0, client.loot.size() - 1)]
			"drop":
				value = _dice.randi_range(0, 5) if _dice.randf() < 0.2 else -1
			"trade":
				value = _dice.randi_range(0, Trading.DEALS - 1)
		client.send_action(action, value)
	if _dice.randf() < 0.01:
		client.send_ping(f.pos + Vector3(_dice.randf_range(-50, 50), 0, _dice.randf_range(-50, 50)))
	# Vers l'ennemi visible le plus proche, sinon vers un lieu.
	var here := Vector2(f.pos.x, f.pos.z)
	var enemy: Fighter = null
	var gap := 25.0
	for other in sim.fighters_near(f.pos, gap):
		var dist := f.pos.distance_to(other.pos)
		if not Fighter.allied(f, other) and other != f and dist < gap:
			gap = dist
			enemy = other
	var target := Vector2.ZERO
	var beast: Fighter = sim.dragon.beast
	if beast != null and beast.alive and DragonPlan.on_plateau(sim.data.dragon, f.pos) \
			and _dice.randf() < 0.9:
		target = Vector2(beast.pos.x, beast.pos.z)
		enemy = beast
		gap = f.pos.distance_to(beast.pos)
	elif enemy != null and _server.nav.straight_clear(here, Vector2(enemy.pos.x, enemy.pos.z)):
		target = Vector2(enemy.pos.x, enemy.pos.z)
	else:
		if sim.gate_time < 0.0:
			var stops: Array = sim.data.villages
			target = stops[player.goal % stops.size()].pos
			if target.length() > float(sim.mist.next_radius) or here.distance_to(target) < 6.0:
				player.goal += 1
				target = sim.data.gate_fronts()[player.goal % 4]
		var next := _server.nav.field_to(target)
		var cell := sim.data.index_at(here.x, here.y)
		if next[cell] >= 0 and next[cell] != cell:
			target = sim.data.cell_pos(next[cell])
	var dir := Vector3.ZERO
	if not act.stop and here.distance_to(target) > 1.0:
		var d := (target - here).normalized()
		dir = Vector3(d.x, 0, d.y)
	var aim := dir if dir != Vector3.ZERO else Vector3.FORWARD
	if enemy != null:
		aim = (enemy.pos - f.pos).normalized() if gap > 0.1 else aim
	aim = aim.rotated(Vector3.UP, act.turn * (0.3 if enemy != null else 1.0))
	var step := dir * Rules.TICK
	if f.mount != null:
		step *= 5.0
	elif f.roll_left > 0.0:
		step = f.roll_dir * Rules.ROLL_SPEED * Rules.TICK
	else:
		step *= Rules.move_speed(act.run and not f.winded, f.heal_left > 0.0, f.guard, f.swing != "",
				f.stagger_left > 0.0, f.aiming, f.draw >= 0.0, f.crouched, f.hp, f.boots) \
				* Rules.pace_factor(dir, aim)
	var to := f.pos + step
	if not sim.ground.can_move(f.pos, to) and sim.ground.is_free(f.pos.x, f.pos.z, f.pos.y):
		if sim.ground.can_move(f.pos, Vector3(to.x, f.pos.y, f.pos.z)):
			to = Vector3(to.x, f.pos.y, f.pos.z)
		elif sim.ground.can_move(f.pos, Vector3(f.pos.x, f.pos.y, to.z)):
			to = Vector3(f.pos.x, f.pos.y, to.z)
		else:
			to = f.pos
	to.y = maxf(sim.ground.walk_y(f.pos, to), sim.SWIM_Y)
	client.send_move(dir, act.run, aim, act.attack, to, act.block, act.crouch)
