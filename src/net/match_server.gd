extends RefCounted
## Fait tourner une partie et parle aux joueurs.

const IslandPrint := preload("res://src/world/island_print.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Rules := preload("res://src/game/rules.gd")
const Rank := preload("res://src/game/rank.gd")
const BotLevels := preload("res://src/bots/bot_levels.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Riding := preload("res://src/game/riding.gd")
const Trading := preload("res://src/game/trading.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")
const BotDirector := preload("res://src/bots/bot_director.gd")
const CreatureDirector := preload("res://src/creatures/creature_director.gd")
const Tracks := preload("res://src/game/tracks.gd")
const Spectate := preload("res://src/game/spectate.gd")
const Stats := preload("res://src/game/stats.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const BossCatalog := preload("res://src/creatures/boss_catalog.gd")
const Routine := preload("res://src/creatures/routine_catalog.gd")
const Visibility := preload("res://src/net/visibility.gd")
const Crown := preload("res://src/game/crown.gd")
const Landing := preload("res://src/game/landing.gd")
const LandingRules := preload("res://src/game/landing_rules.gd")

const TRACK_TICKS := 5 ## tics entre deux envois des nouvelles traces proches

const ACTIONS := ["pickup", "slot", "heal", "roll", "swap", "drop", "mount", "trade", "power"]
const PUBLIC_EVENTS := ["died", "gates", "over", "crown", "yield", "convoy", "revived", "dragon_cry", "meteor", "meteor_impact"]
const PRIVATE_EVENTS := ["tired", "interrupted", "crime", "forgiven", "traded", "heal_refused", "warded", "convoy_crime", "ritual_begin", "ritual_broken", "boss_beaten"]

var sim: MatchSim
var bots: BotDirector
var creatures: CreatureDirector
var nav: NavGrid
var snapshot_ticks := Rules.SNAPSHOT_TICKS ## 1 hors ligne, où rien n'est à économiser

var _queues := {}  ## id -> Array[Dictionary]
var _hops := {}  ## humain -> numéro de son dernier grand saut
var _rolls := {} ## humain -> numéro de sa dernière roulade
var _held := {}    ## id -> attaque maintenue selon le dernier message
var _clicked := {} ## id -> attaque vue depuis le dernier tic (un clic bref compte)
var _sent := {}    ## id -> traces déjà envoyées (Tracks.new_sent)
var _spectate := Spectate.new() ## ce que regardent les joueurs morts
var looks := {}    ## id -> apparence (Cosmetics.encode), pour tous les combattants
var _elos := {}              ## id -> cote déclarée
var fixed_damage := false    ## vrai : la cote ne change pas les dégâts des bots (parties en ligne)
var _chosen := {}  ## id -> true : ce joueur a déjà choisi
## En réseau : ne pas envoyer les adversaires lointains et cachés (visibility.gd).
var hide_unseen := false
## Option de partie : choisir sa plage avant de commencer (à fixer avant start()).
var beach_choice := false
var landing: Landing ## null sans cette option
var _landing_ticks := 0
var _sight := Visibility.new()
var _shots := {}   ## flèche -> {id -> true} : à qui son départ a été envoyé


## Les deux numéros d'une partie en réseau, sans lien entre eux : [secret (64 bits, ne
## quitte pas l'hôte), public (envoyé aux joueurs)].
static func draw_seeds() -> Array[int]:
	var bytes := Crypto.new().generate_random_bytes(12)
	return [bytes.decode_s64(0) | 1, 1 + bytes.decode_u32(8) % 999999]


## En réseau, donner « public_seed » (voir draw_seeds) ; 0 : hors ligne et tests, où
## match_seed est le seul numéro et rejoue la même partie.
func start(data: IslandData, match_seed: int, humans: int,
		mode := Rules.DEFAULT_MODE, crowned := "", public_seed := 0) -> void:
	sim = _new_sim()
	sim.setup(data, match_seed, humans, mode, public_seed)
	sim.crown.inherit(sim, crowned, match_seed) # « crowned » : voir Crown.load_memory
	_sent.clear()
	nav = NavGrid.new()
	nav.setup(data)
	bots = _new_bots()
	bots.setup(sim, nav)
	creatures = CreatureDirector.new()
	creatures.setup(sim, nav)
	_queues.clear()
	_held.clear()
	_hops.clear()
	_rolls.clear()
	_clicked.clear()
	_spectate.clear()
	looks.clear()
	_chosen.clear()
	_elos.clear()
	_sight.clear()
	_shots.clear()
	hide_unseen = public_seed != 0
	for f in sim.fighters:
		looks[f.id] = Cosmetics.encode(Cosmetics.default_look() if f.human
				else Cosmetics.random_look(sim.public_seed, f.id))
	_dress_teams()
	var island := IslandPrint.of(data)
	for f in sim.fighters:
		if f.human:
			_queues[f.id] = [{"k": "welcome", "island": island, "id": f.id, "seed": data.seed_value,
					"match_seed": sim.public_seed, "mode": sim.mode,
					"fighters": sim.fighters.size(), "rules": data.settings.duplicate()}, {"k": "looks", "all": looks.duplicate()},
					{"k": "fix", "pos": f.pos}, _snapshot(f)]
	landing = null
	_landing_ticks = 0
	if beach_choice:
		landing = _new_landing()
		landing.start(sim)
		for id: int in _queues:
			_queues[id].append(landing.message(id))


## Tenue commune : toute l'équipe porte celle de son premier membre (modes « uniform »).
func _dress_teams() -> void:
	if Rules.MODES[sim.mode].get("uniform", false):
		for f in sim.fighters:
			looks[f.id] = Cosmetics.team_dress(looks[f.id], looks[_uniform_source(f.team)])


## Le membre dont l'équipe porte la tenue.
func _uniform_source(team: int) -> int:
	return sim.members(team)[0].id


## Remplacé par le serveur de recherche (finder_match.gd).
func _new_landing() -> Landing:
	return Landing.new()


## Remplacés par l'entraînement (src/training/training_server.gd).
func _new_sim() -> MatchSim:
	return MatchSim.new()


func _new_bots() -> BotDirector:
	return BotDirector.new()


func tick() -> void:
	if sim.winner_id != 0:
		return
	if landing != null and landing.active():
		_tick_landing()
		return
	sim.hold_still()
	bots.update()
	creatures.update()
	sim.spectated = _spectate.targets()
	sim.step()
	for id: int in _clicked.keys():
		sim.fighters[id - 1].intent.attack = _held.get(id, false)
	_clicked.clear()
	_sight.observe(sim)
	for id: int in _queues.keys():
		var f := sim.fighters[id - 1]
		if not f.human:
			_queues.erase(id) # parti : un bot l'a remplacé
			_spectate.forget(id)
			continue
		var events: Array[Dictionary] = []
		var urgent := sim.winner_id != 0
		for e in sim.events:
			if _concerns(e, f):
				var sent := e.duplicate()
				if e.t == "arrow" and e.by == f.id:
					sent["at"] = sim.time # l'heure de l'instantané de ce tic (bow_guess.gd)
				# Mes statistiques partent avec ma mort et avec la fin : envois fiables.
				if e.t == "over" or (e.t == "died" and e.id == f.id):
					sent["stats"] = Stats.report(sim, f)
					sent["feats"] = Stats.feats(f)
				events.append({"k": "event", "e": sent})
				urgent = urgent or e.t == "died" or e.t == "revived" or e.t == "picked" or e.t == "opened"
		var queue: Array = _queues[id]
		if id in sim.refused or sim.events.any(func(e: Dictionary) -> bool:
				return e.t == "revived" and e.id == id):
			queue.append({"k": "fix", "pos": f.pos})
		# L'instantané d'abord : l'interface lit « me » quand les signaux partent.
		# Pas d'étalement par joueur : essayé, online_test échoue (« marche à distance »).
		if urgent or sim.tick % snapshot_ticks == 0:
			queue.append(_snapshot(f))
		queue.append_array(events)
		if (sim.tick + id) % TRACK_TICKS == 0: # chacun son tic : pas d'à-coup à 50 joueurs
			if not _sent.has(id):
				_sent[id] = Tracks.new_sent()
			var found := sim.tracks.message(_viewpoint(f), sim.team_ids(f), _sent[id])
			if not found.is_empty():
				queue.append(found)
	for e in sim.events:
		if e.t == "arrow_end":
			_shots.erase(e.arrow)


## Avant la partie (landing.gd) : la simulation attend.
func _tick_landing() -> void:
	var landed := landing.step(Rules.TICK)
	_landing_ticks += 1
	var tell := landing.changed or _landing_ticks % LandingRules.RESEND_TICKS == 0
	landing.changed = false
	for id: int in _queues.keys():
		var f := sim.fighters[id - 1]
		if not f.human:
			_queues.erase(id)
			continue
		if landed:
			_queues[id].append_array([{"k": "fix", "pos": f.pos}, _snapshot(f)])
		if tell:
			_queues[id].append(landing.message(id))


## Ce joueur peut-il recevoir ce combattant ? Un mort dont toute l'équipe est tombée
## regarde sans filtre : il n'a plus personne à renseigner.
func _sees(f: Fighter, other: Fighter) -> bool:
	var eye := _eye(f)
	if not hide_unseen or other == f or other == eye or Fighter.allied(f, other) \
			or (not f.alive and not sim.members(f.team).any(
					func(m: Fighter) -> bool: return m.alive)):
		return Vector2(other.pos.x - eye.pos.x, other.pos.z - eye.pos.z).length() \
				<= Rules.SEE_FIGHTERS
	return _sight.sees(sim, eye, other)


func _concerns(e: Dictionary, f: Fighter) -> bool:
	if e.t in PRIVATE_EVENTS:
		return e.id == f.id
	if e.t == "arrow":
		return _concerns_arrow(e, f)
	if e.t == "arrow_end" and hide_unseen and e.get("by", 0) != f.id \
			and not _shots.get(e.arrow, {}).has(f.id):
		return false
	if e.t in PUBLIC_EVENTS or e.get("id", 0) == f.id or e.get("by", 0) == f.id:
		return true
	var pos: Vector3
	var hearing := Rules.SEE_FIGHTERS
	if e.has("reach"): # ce qui s'entend d'un lieu, jusqu'à cette distance
		var from := _viewpoint(f)
		return Vector2(e.pos.x - from.x, e.pos.z - from.z).length() <= float(e.reach)
	match e.t:
		"din": # un combat de boss s'entend de loin
			pos = e.pos
			hearing = BossCatalog.HEAR
		"bell": # la cloche d'un village s'entend de loin
			pos = e.pos
			hearing = Routine.BELL.hear
		"arrow_end":
			pos = e.pos
		_:
			var actor: Fighter = sim.being(e.id)
			if actor.kind == "" and not _sees(f, actor):
				return false
			pos = actor.pos
	var eye := _viewpoint(f)
	return Vector2(pos.x - eye.x, pos.z - eye.z).length() <= hearing


## Le départ d'une flèche donne la place du tireur : seulement s'il est déjà connu, ou si
## elle passe près du joueur.
func _concerns_arrow(e: Dictionary, f: Fighter) -> bool:
	var eye := _viewpoint(f)
	var sent: bool = e.by == f.id
	if not sent and Vector2(e.from.x - eye.x, e.from.z - eye.z).length() <= Rules.SEE_FIGHTERS:
		var shooter: Fighter = sim.being(e.by)
		sent = shooter.kind != "" or _sees(f, shooter) or Visibility.passes_near(e, eye)
	if sent and hide_unseen:
		if not _shots.has(e.arrow):
			_shots[e.arrow] = {}
		_shots[e.arrow][f.id] = true
	return sent


## D'où ce joueur regarde : son corps, ou celui qu'il suit s'il est tombé.
func _viewpoint(f: Fighter) -> Vector3:
	return _eye(f).pos


func _eye(f: Fighter) -> Fighter:
	var seen := _spectate.watched(sim, f)
	return f if seen == null else seen


## L'état des coéquipiers, où qu'ils soient, vivants ou non.
func _allies(f: Fighter) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for mate in sim.members(f.team):
		if mate != f:
			out.append({"id": mate.id, "pos": mate.pos, "heading": mate.heading, "alive": mate.alive,
					"crown": sim.crown.has(mate.id),
					"hp": mate.hp, "armor": mate.armor, "boots": mate.boots, "shield": mate.shield,
					"weapons": mate.weapons.duplicate(), "slot": mate.active_slot})
	return out


func _snapshot(f: Fighter) -> Dictionary:
	var eye := _viewpoint(f)
	var horse := Riding.available(sim, f)
	var ride_along := Riding.ride_along(sim, f) if horse == null else null
	var others: Array[Dictionary] = []
	for o in sim.fighters_near(eye, Rules.SEE_FIGHTERS):
		if o != f and _sees(f, o):
			others.append({"id": o.id, "pos": o.pos, "heading": o.heading, "speed": o.speed,
					"weapon": o.weapon(), "armor": o.armor, "boots": o.boots, "shield": o.shield,
					"guard": o.guard, "stagger": o.stagger_left > 0.0, "draw": o.draw, "charge": o.charge,
					"crouch": o.crouched, "crown": sim.crown.has(o.id),
					"power": o.power, "gliding": sim.gliding(o), "sprint": o.sprint_left > 0.0, "cast": o.cast_left > 0.0,
					"leap": o.leap_left > (float(Rules.JUMP.lag) if o.human else 0.0),
					"channel": o.channel >= 0.0,
					"stowed": o.weapons[1 - o.active_slot],
					"mount": o.mount.kind if o.mount != null else ""})
			if o.mount != null: # le cavalier vise où il veut, ses jambes suivent la monture
				others[-1]["mount_heading"] = o.mount.heading
			if o.aboard != null:
				others[-1]["aboard"] = o.aboard.kind
				others[-1]["aboard_id"] = o.aboard.id
			# Musique : présent seulement pendant qu'il joue (numéro de l'air et début).
			if o.tune >= 0:
				others[-1]["air"] = o.tune
				others[-1]["air_t"] = o.tune_since
	var loot: Array[Dictionary] = []
	for item in sim.loot_near(eye, Rules.SEE_LOOT):
		loot.append(item.duplicate())
	var me := {"hp": f.hp, "armor": f.armor, "boots": f.boots, "weapons": f.weapons.duplicate(), "slot": f.active_slot,
			"arrows": f.arrows, "bandages": f.bandages, "supplies": f.supplies.duplicate(),
			"heal_left": f.heal_left, "heal_item": f.heal_item,
			"cooldown": f.cooldown, "draw": f.draw, "charge": f.charge, "kills": f.kills, "rank": f.rank, "alive": f.alive,
			"shield": f.shield, "stamina": f.stamina, "winded": f.winded, "windup": f.windup_left if f.charge < 0.0 else maxf(f.windup_left, Rules.TICK),
			"recover": f.recover_left, "stagger": f.stagger_left, "roll_left": f.roll_left,
			"guard": f.guard, "guard_lock": f.guard_lock != 0, "stowed_cooldown": f.stowed_cooldown,
			"power": f.power, "glide": f.glide, "power_cd": f.power_cd, "sprint_left": f.sprint_left,
			"cast_left": f.cast_left, "channel": f.channel, "altar_near": sim.powers.altar_near(sim, f),
			"altars": sim.powers.rested_mask(sim.time),
			"hidden": sim.is_hidden(f), "crouched": f.crouched, "wanted": f.wanted,
			"wanted_left": clampf(f.wanted_until - sim.time, 0.0, Catalog.WANTED_SECONDS) if f.wanted else 0.0,
			"mount": f.mount.kind if f.mount != null else "",
			"mount_hp": f.mount.hp if f.mount != null else 0.0,
			"mount_near": horse.kind if horse != null else (ride_along.kind if ride_along != null else ""),
			"chest_near": sim.chests.prompt(sim, f),
			"trade": Trading.offer(sim, f), "crown": sim.crown.has(f.id),
			"souls": sim.revival.souls(sim, f), "church": sim.revival.state(sim, f),
			"ritual": sim.revival.left(f.id), "chill": maxf(f.chill_until - sim.time, 0.0)}
	if horse == null and ride_along != null:
		me["board"] = true # y monter en passager
	if f.aboard != null:
		me["aboard"] = f.aboard.kind
		me["aboard_id"] = f.aboard.id
		me["aboard_pos"] = f.pos
		me["aboard_heading"] = f.aboard.heading
	if f.mount != null and f.mount.breed > 0:
		me["mount_breed"] = f.mount.breed
	if f.tune >= 0:
		me["air"] = f.tune
		me["air_t"] = f.tune_since
	var seen := _spectate.watched(sim, f)
	var watch := {} if seen == null else {"id": seen.id, "pos": seen.pos, "hp": seen.hp,
			"weapon": seen.weapon(), "armor": seen.armor, "boots": seen.boots, "kills": seen.kills,
			"ally": Fighter.allied(f, seen)}
	# Une monture ne doit pas trahir un cavalier caché, ni le repère d'une couronne.
	var beasts := sim.population.infos(eye, Rules.SEE_CREATURES)
	if hide_unseen:
		beasts = beasts.filter(func(c: Dictionary) -> bool:
			return c.rider == 0 or _sees(f, sim.fighters[c.rider - 1]))
	var crowns := sim.crown.marks(sim, f.id, eye)
	if hide_unseen:
		for mark: Dictionary in crowns:
			if not _sees(f, sim.fighters[mark.id - 1]):
				mark.pos = (mark.pos as Vector3).snappedf(Crown.MARK_ROUND)
	return {"k": "snap", "watch": watch, "time": sim.time, "alive": sim.alive_count, "teams": sim.teams_alive(), "gates": sim.gate_time >= 0.0,
			"mist": sim.mist.duplicate(), "me": me, "fighters": others, "loot": loot,
			"chests": sim.chests.open_ids(eye, Rules.SEE_LOOT),
			"beach": sim.chests.beach_near(eye, Rules.SEE_LOOT),
			"creatures": beasts,
			"allies": _allies(f), "rituals": sim.revival.marks(sim, eye), "wear": sim.tracks.clock,
			"convoy": sim.population.convoy.mark(), "meteor": sim.meteor.mark(sim.time),
			"crowns": crowns, "pings": sim.pings.of_team(sim, f.team),
			"dragon": sim.dragon.mark(sim, eye)}


## Message d'un joueur : types et valeurs vérifiés, tout le reste est ignoré.
func receive(fighter_id: int, msg: Dictionary) -> void:
	if sim == null or fighter_id < 1 or fighter_id > sim.fighters.size():
		return
	var f := sim.fighters[fighter_id - 1]
	if not f.human:
		return
	var kind: Variant = msg.get("k")
	if typeof(kind) != TYPE_STRING:
		return
	if kind == "watch": # la seule demande permise à un mort (et à lui seul)
		if typeof(msg.get("v")) == TYPE_INT:
			_spectate.request(sim, f, msg.v)
		return
	if kind == "look": # une seule fois : on ne change pas de couleurs en plein combat
		declare_elo(fighter_id, msg.get("elo"))
		_receive_look(fighter_id, msg.get("v"))
		return
	if landing != null and landing.active(): # rien d'autre ne compte avant la partie
		if kind == "beach":
			landing.choose(fighter_id, msg.get("v"))
		elif kind == "kit":
			landing.equip(fighter_id, msg.get("v"))
		elif kind == "skip":
			landing.skip(fighter_id)
		return
	if not f.alive:
		return
	if kind == "ping":
		if typeof(msg.get("pos")) == TYPE_VECTOR3:
			sim.pings.place(sim, f, msg.pos)
		return
	if kind == "move":
		_receive_move(f, msg)
	elif kind == "act":
		var a: Variant = msg.get("a")
		var v: Variant = msg.get("v")
		var to: Variant = msg.get("to", 0) # marchand visé par un échange
		if typeof(a) != TYPE_STRING or typeof(v) != TYPE_INT or not a in ACTIONS:
			return
		if a == "pickup" and v >= 0:
			f.intent.pickup = v
		elif a == "slot" and (v == 0 or v == 1):
			f.intent.slot = v
		elif a == "heal" and v >= 0 and v <= Rules.CONSUMABLES.size(): # 0 : au mieux
			f.intent.heal = true
			f.intent.heal_item = "" if v == 0 else Rules.CONSUMABLES.keys()[v - 1]
		elif a == "drop" and v >= 0 and v < 2 + Rules.CONSUMABLES.size():
			f.intent.drop = v
		elif a == "roll":
			_receive_roll(f, msg.get("n"), v)
		elif a == "power" and v >= 0 and v < 360:
			f.intent.power = true
			f.intent.power_dir = Vector3.FORWARD.rotated(Vector3.UP, deg_to_rad(v))
		elif a == "trade" and v >= 0 and v < Trading.DEALS and typeof(to) == TYPE_INT:
			f.intent.trade = v
			f.intent.trade_with = to
		elif a == "mount":
			f.intent.mount = true
		elif a == "swap":
			# Depuis l'ensemble déjà demandé : un double clic revient au départ.
			f.intent.slot = 1 - (f.intent.slot if f.intent.slot >= 0 else f.active_slot)


## La cote qu'un joueur déclare : la force des bots suit la moyenne (game/rank.gd). Seulement
## avant la fin de la trêve ; les cerveaux déjà faits sont refaits.
func declare_elo(id: int, elo: Variant) -> void:
	if (typeof(elo) != TYPE_INT and typeof(elo) != TYPE_FLOAT) or is_nan(elo) or sim.time > sim.truce \
			or _elos.has(id): # une seule fois : les bots ne se refont pas à la demande
		return
	_elos[id] = clampi(int(elo), Rank.FLOOR, Rank.CEILING)
	var choice := MatchSettings.value(sim.data.settings, "bot_level")
	if choice < BotLevels.BY_ELO:
		return
	bots.elo_level = Rank.bot_level(_elos.values(), choice == BotLevels.RANKED)
	bots.brains.clear()
	if not fixed_damage:
		sim.bot_damage = float(BotLevels.profile(bots.elo_level).damage) / 100.0


func _receive_look(id: int, code: Variant) -> void:
	if _chosen.has(id) or typeof(code) != TYPE_STRING:
		return
	_chosen[id] = true
	looks[id] = Cosmetics.encode(Cosmetics.allowed(Cosmetics.decode(code)))
	_dress_teams()
	var changed := {id: looks[id]}
	if Rules.MODES[sim.mode].get("uniform", false):
		for mate in sim.members(sim.fighters[id - 1].team):
			changed[mate.id] = looks[mate.id]
	for other: int in _queues:
		_queues[other].append({"k": "looks", "all": changed})


func _receive_move(f: Fighter, msg: Dictionary) -> void:
	for key: String in ["dir", "aim", "pos"]:
		if typeof(msg.get(key)) != TYPE_VECTOR3 or not (msg[key] as Vector3).is_finite():
			return
	if typeof(msg.get("run")) != TYPE_BOOL or typeof(msg.get("attack")) != TYPE_BOOL \
			or typeof(msg.get("block", false)) != TYPE_BOOL \
			or typeof(msg.get("crouch", false)) != TYPE_BOOL:
		return
	var aim: Vector3 = msg.aim
	if aim.length_squared() < 0.0001 or aim.length_squared() > 4.0:
		return
	var dir: Vector3 = msg.dir
	f.intent.move_dir = Vector3(dir.x, 0.0, dir.z).limit_length(1.0)
	f.intent.run = msg.run
	f.intent.block = msg.get("block", false)
	f.intent.crouch = msg.get("crouch", false)
	f.intent.glide = typeof(msg.get("glide")) == TYPE_BOOL and msg.glide
	var previous_aim := f.intent.aim
	f.intent.aim = aim.normalized()
	_held[f.id] = msg.attack
	if msg.attack:
		_clicked[f.id] = true
	f.intent.attack = msg.attack or _clicked.has(f.id)
	f.intent.hold = msg.attack # la durée de la charge est mesurée ici, jamais reçue
	# Plusieurs positions entre deux tics (serveur ralenti) : jugées une à une, pour
	# suivre le chemin du joueur au lieu d'un trait droit à travers les murs.
	if not f.intent.has_claim:
		f.intent.trail.clear()
	elif f.intent.trail.size() < MatchSim.CLAIM_TRAIL:
		f.intent.trail.append([f.intent.claim, previous_aim])
	f.intent.has_claim = true
	f.intent.claim = msg.pos
	# Le saut voyage avec les positions (un compteur, répété) : envoyé à part, il arriverait
	# après elles quand la ligne perd un paquet, et le serveur les refuserait.
	var hops: Variant = msg.get("hop", 0)
	var way: Variant = msg.get("way", -1) # degrés, -1 : sur place
	if typeof(hops) == TYPE_INT and typeof(way) == TYPE_INT and hops > int(_hops.get(f.id, 0)):
		_hops[f.id] = hops
		f.intent.jump = true
		f.intent.jump_dir = Vector3.ZERO if way < 0 \
				else Vector3.FORWARD.rotated(Vector3.UP, deg_to_rad(way % 360))
	_receive_roll(f, msg.get("rolls", 0), msg.get("roll_way", 0))


## La roulade arrive seule et avec les positions : si son message se perd, le serveur ne refuse
## pas des positions plus rapides que la course. « number » grandit : elle ne compte qu'une fois.
func _receive_roll(f: Fighter, number: Variant, way: Variant) -> void:
	if typeof(number) != TYPE_INT or typeof(way) != TYPE_INT or way < 0 or way >= 360 \
			or number <= int(_rolls.get(f.id, 0)):
		return
	_rolls[f.id] = number
	f.intent.roll = true
	f.intent.roll_dir = Vector3.FORWARD.rotated(Vector3.UP, deg_to_rad(way))


func take_messages(fighter_id: int) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if _queues.has(fighter_id):
		out.assign(_queues[fighter_id])
		_queues[fighter_id].clear()
	return out
