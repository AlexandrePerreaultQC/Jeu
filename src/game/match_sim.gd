extends RefCounted
## La partie, telle que le serveur la calcule. Aucun nœud, aucune horloge réelle.

const IslandData := preload("res://src/world/island_data.gd")
const Rules := preload("res://src/game/rules.gd")
const Powers := preload("res://src/powers/powers.gd")
const GlideRules := preload("res://src/powers/glide_rules.gd")
const PowerRules := preload("res://src/powers/power_rules.gd")
const Techniques := preload("res://src/game/techniques.gd")
const Wounds := preload("res://src/game/wounds.gd")
const Fighter := preload("res://src/game/fighter.gd")
const SimGround := preload("res://src/game/sim_ground.gd")
const CaveLoot := preload("res://src/game/cave_loot.gd")
const LootTable := preload("res://src/game/loot_table.gd")
const Weather := preload("res://src/world/weather.gd")
const Music := preload("res://src/game/music.gd")
const Riding := preload("res://src/game/riding.gd")
const Massif := preload("res://src/world/massif.gd")
const Trading := preload("res://src/game/trading.gd")
const Chests := preload("res://src/game/chests.gd")
const Population := preload("res://src/creatures/population.gd")
const Tracks := preload("res://src/game/tracks.gd")
const Crown := preload("res://src/game/crown.gd")
const Pings := preload("res://src/game/pings.gd")
const BossMoves := preload("res://src/creatures/boss_moves.gd")
const BossStrength := preload("res://src/creatures/boss_strength.gd")
const Stats := preload("res://src/game/stats.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const Revival := preload("res://src/game/revival.gd")
const ReviveRules := preload("res://src/game/revive_rules.gd")
const Departures := preload("res://src/game/departures.gd")
const LandingRules := preload("res://src/game/landing_rules.gd")
const DragonQuest := preload("res://src/game/dragon_quest.gd")
const Meteor := preload("res://src/game/meteor.gd")

const LOOT_HASH := 32.0
const BODY_LOW := 0.2        ## bas de l'axe du corps, pour les flèches (haut : Fighter.tall)
const CHEST := 1.0           ## hauteur de la ligne de vue en mêlée
const WIDEST := 2.0          ## plus grand rayon de corps (Fighter.girth) cherché autour d'un coup
const CLAIM_AIR := 2.0     ## hauteur qu'un saut peut gagner, avec de la marge
const CLAIM_SLACK := 1.15   ## tolérance sur la vitesse des humains
const CLAIM_MARGIN := 1.0
const CLAIM_BANK := 0.5      ## secondes d'avance au plus, pour les paquets groupés
const CLAIM_CHEST := 1.0     ## hauteur du trait qui ne doit traverser ni mur ni porte
const CLAIM_SLIDE := 1.0     ## descente par mètre au-delà de laquelle on glisse, on ne marche pas
## Dévaler une paroi (plus raide que CLAIM_SLIDE) : la chute devient de la distance au sol,
## gratuite jusqu'à la hauteur perdue, à ce débit (m/s) et avec cette réserve (m) au plus.
const CLAIM_SLIDE_SPEED := 14.0
const CLAIM_SLIDE_BANK := 7.0
const CLAIM_FALL := 1.0      ## au-delà, c'est une chute : le trait reste à la hauteur de départ
const CLAIM_STALL_MAX := 3.0 ## secondes de gel du serveur rendues aux joueurs, au plus
const CLAIM_STALL_TICKS := 20 ## tics pendant lesquels ce temps rendu reste utilisable
const CLAIM_TRAIL := 80      ## positions gardées entre deux tics
const CLAIM_TURN := 3.0       ## mètres pardonnés à une vraie volte-face pendant une rafale
const CLAIM_TURN_REGEN := 0.25 ## mètres de ce pardon rendus par seconde
const CLAIM_STANDING := 0.5  ## écart au sol en deçà duquel un humain est posé
const CLAIM_UNDER := 2.0     ## plus bas que cela sous le sol, il serait sous terre
const CLAIM_HOVER := 15.0    ## plus haut que cela au-dessus du sol, ce ne peut être qu'une chute (_fall_from)
const CLAIM_LATE := 0.8      ## secondes de retard admis, au plus, d'une position sur cette chute
const CLAIM_PERCH := 2.5     ## mètres de paroi où porte un grand saut, au plus, depuis le dernier point hors de la roche
const CLAIM_HUNG := 1.5      ## secondes de refus d'affilée, en l'air, avant de reposer un joueur (_unhang)
const CLAIM_STEP := 0.5      ## m entre deux points contrôlés le long d'un pas, contre la roche
const CLAIM_SLIP_RISE := 0.1 ## montée admise, au plus, pour qui la pente pousse dans le flanc d'un massif
const CLAIM_SLIP_SLOPE := 2.0 ## pente (montée par mètre) à partir de laquelle la paroi pousse un joueur
const SWIM_Y := -1.25        ## hauteur des pieds d'un humain à la nage
const WADE_LOOK := 1.5       ## alentours regardés pour l'eau d'un humain (m)
const PERCH_MARGIN := 2.5    ## un toit déborde d'autant de son bâtiment (m)
const AIR_HEIGHT := 1.5      ## au-dessus du sol : en l'air, pas de roulade
const HEAD_ON := 0.05        ## produit de deux directions au-delà duquel des bots se font face
const MATE_GAP := 1.6         ## écart entre coéquipiers au départ
const TIRED_EVERY := 0.5     ## secondes entre deux événements « tired »

var data: IslandData
var ground: SimGround
var weather := Weather.new()
var sky := {}                ## temps qu'il fait à ce tic (Weather.at)
var rng := RandomNumberGenerator.new()
## Numéro que les joueurs connaissent (météo, dialogues, tenues) ; match_seed hors réseau.
var public_seed := 0
var _match_seed := 0
var _secret := false ## match_seed est gardé chez l'hôte : voir seed_for
var _turn := {}     ## id -> pardon de volte-face restant (CLAIM_TURN)
var _slide := {}             ## id -> mètres de glissade encore offerts (CLAIM_SLIDE_BANK)
var _claimed := 0.0  ## distance acceptée d'un humain à ce tic
var _claimants := {} ## id -> true : sa position vient de lui, sa course se paie au mètre
var _ran_until := {} ## id -> tic jusqu'auquel ses positions viennent d'une course
var tick := 0
var time := 0.0
var gate_time := -1.0
var bot_damage := -1.0       ## dégâts des bots tirés de la cote ; -1 : ceux des réglages
var truce := Rules.TRUCE ## secondes sans dégâts entre combattants
var mist: Dictionary = {}
var seats := {} ## numéro -> true : places des joueurs ; vide : les « humans » premiers
var fighters: Array[Fighter] = []
var alive_count := 0
var _still: Array[Fighter] = []        ## vivants relevés par hold_still(), vide sinon
var _still_at := PackedVector2Array()  ## leurs places
var population := Population.new() ## animaux et habitants
var chests := Chests.new()
var tracks := Tracks.new()
var crown := Crown.new()
var pings := Pings.new() ## repères d'équipe
var revival := Revival.new()
var dragon := DragonQuest.new() ## le boss caché de la montagne
var _aloft := {}               ## id humain parti en vol -> {y, at, on} ; effacé quand il se repose. « on » : il descend bien
var meteor := Meteor.new() ## la météorite et son golem de magma
var loot: Dictionary = {}
var winner_id := 0
var winner_team := -1
var mode := Rules.DEFAULT_MODE ## clé de Rules.MODES
var team_size := 1
var events: Array[Dictionary] = []
var spectated := {} ## numéro -> true : suivis par un joueur mort (spectate.gd)
var refused: Array[int] = [] ## humains dont la position proposée a été refusée à ce tic
## Compteurs de la partie, pour les tests et le lot.
var counts := {"melee": 0, "guards": 0, "parries": 0, "breaks": 0, "rolls": 0, "swaps": 0, "jumps": 0}

var _next_loot := 1
var _next_arrow := 1
var _arrows: Array[Dictionary] = []
var _loot_cells := {}        ## Vector2i -> Array des numéros d'objets
var _budget := {}            ## id humain -> mètres qu'il peut encore parcourir
var _jump_credit := {} ## humain -> jusqu'à quand il peut sauter avec le souffle qu'il vient de dépenser (JUMP.late)
var _jumped := {}  ## humain -> a sauté et n'a pas retouché le sol connu
var _structures := PackedByteArray() ## cases couvertes par un bâtiment ou un décor (à la demande)
var _footing := {}           ## id humain -> hauteur du dernier appui
var _stood := {}             ## id humain -> où il s'est appuyé en dernier
var _fall := {}              ## id humain -> (hauteur, heure) de la dernière place d'où il ait pu tomber
var _perch := {}             ## id humain sur le flanc d'une paroi après un grand saut -> d'où il a sauté
var _hung := {}              ## id humain -> heure du premier refus, en l'air, depuis sa dernière position admise
var _grace := {}             ## id humain -> mètres rendus après un gel du serveur
var _grace_until := 0        ## dernier tic où ils servent
var _damage: Array[Dictionary] = []
var _hits: Array[Dictionary] = [] ## coups reçus ce tic, avant la garde
var _struck_at := {}         ## id -> instant du dernier coup donné
var _tired_at := {}          ## id -> instant du dernier « tired »
var _roll_wanted := {}       ## id -> direction de la roulade demandée
var powers := Powers.new()   ## autels de brume et pouvoirs (src/powers)


func setup(island: IslandData, match_seed: int, humans: int,
		match_mode := Rules.DEFAULT_MODE, public := 0) -> void:
	_match_seed = match_seed
	_secret = public != 0
	public_seed = public if _secret else match_seed
	_ran_until.clear()
	_claimants.clear()
	mode = match_mode if Rules.MODES.has(match_mode) else Rules.DEFAULT_MODE
	team_size = Rules.MODES[mode].team_size
	winner_team = -1
	data = island
	ground = SimGround.new()
	ground.setup(data)
	rng.seed = seed_for()
	weather.setup(data.seed_value, public_seed, data.settings)
	sky = weather.at(0.0)
	_struck_at.clear()
	tick = 0
	time = 0.0
	gate_time = -1.0
	mist = Rules.mist_at(0.0, -1.0, data.settings)
	truce = MatchSettings.value(data.settings, "truce")
	winner_id = 0
	spectated = {}
	events.clear()
	refused.clear()
	loot.clear()
	_loot_cells.clear()
	_arrows.clear()
	_budget.clear()
	_turn.clear()
	_footing.clear()
	_stood.clear()
	_fall.clear()
	_hung.clear()
	_perch.clear()
	_jumped.clear()
	_jump_credit.clear()
	_structures.clear()
	_grace.clear()
	_tired_at.clear()
	tracks.setup()
	crown.reset()
	pings.clear()
	revival.clear()
	_roll_wanted.clear()
	_hits.clear()
	for key: String in counts:
		counts[key] = 0
	_next_loot = 1
	_next_arrow = 1
	fighters.clear()
	# Les plages sont tirées au sort.
	var order := range(data.spawns.size())
	for k in range(order.size() - 1, 0, -1):
		var j := rng.randi_range(0, k)
		var swap: int = order[k]
		order[k] = order[j]
		order[j] = swap
	# Jamais moins que les humains présents, ni qu'une seconde équipe à affronter.
	var count := clampi(maxi(MatchSettings.value(data.settings, "players"), humans),
			2 * team_size, Rules.FIGHTERS)
	for n in count:
		var f := Fighter.new()
		f.id = n + 1
		f.human = n < humans if seats.is_empty() else seats.has(n + 1)
		f.team = Rules.team_of(f.id, team_size)
		# Une plage par équipe ; les coéquipiers y partent côte à côte.
		_put_ashore(f, data.spawns[order[f.team % order.size()]])
		fighters.append(f)
	alive_count = fighters.size()
	var reach := LootTable.fill(self)
	CaveLoot.fill(self, match_seed, reach)
	chests.setup(self)
	CaveLoot.hide_chests(self, reach)
	population.setup(self, match_seed, reach)
	dragon.setup(self)
	powers.setup(self)
	meteor.setup(self)
	_update_awake()


## Une plage par équipe ; les coéquipiers y partent côte à côte, face à l'intérieur.
func _put_ashore(f: Fighter, spawn: Vector3) -> void:
	var at := _beside(spawn, (f.id - 1) % team_size)
	f.pos = Vector3(at.x, ground.ground_y(at.x, at.z), at.z)
	f.heading = atan2(f.pos.x, f.pos.z)


## Débarquement après le choix des plages (landing.gd) : « places » : équipe -> indice du
## départ. Chaque équipe trouve à côté un coffre d'arme de base.
func land(places: Dictionary, kits := {}) -> void:
	for f in fighters:
		_put_ashore(f, data.spawns[places[f.team]])
		_footing.erase(f.id)
		_budget.erase(f.id)
	var chest_rng := RandomNumberGenerator.new()
	chest_rng.seed = seed_for("coffres-plage")
	for team: int in places:
		var spawn := data.spawns[places[team]]
		var item: Array = LandingRules.CHEST_ITEMS[chest_rng.randi_range(0,
				LandingRules.CHEST_ITEMS.size() - 1)]
		var humans := members(team).filter(func(f: Fighter) -> bool: return f.human)
		if humans.size() < members(team).size(): # les bots de l'équipe ont le leur
			chests.add_beach(self, spawn, [item])
		for f: Fighter in humans: # chacun le sien, à côté de lui
			chests.add_beach(self, f.pos,
					Departures.items(kits.get(f.id, Departures.DEFAULT), chest_rng), f.id)
	_update_awake()
	population.update_awake(self)


## Graine d'un des hasards de la partie. En réseau, elle vient du numéro secret par
## SHA-256, sur 64 bits (hash() n'en a que 32, qu'un invité pourrait tous essayer).
func seed_for(tag := "") -> int:
	if _secret:
		return ("%d/%d/%s" % [data.seed_value, _match_seed, tag]).sha256_buffer().decode_s64(0)
	return hash([data.seed_value, _match_seed] if tag == "" else [data.seed_value, _match_seed, tag])


## Point libre à côté d'un départ pour le k-ième coéquipier (0 : le départ lui-même).
func _beside(spawn: Vector3, k: int) -> Vector3:
	if k == 0:
		return spawn
	# Le long de la plage d'abord, puis en tournant.
	var side := Vector2(spawn.z, -spawn.x).normalized()
	for ring in range(k, k + 4):
		for turn: float in [0.0, PI, PI * 0.5, -PI * 0.5]:
			var p := Vector2(spawn.x, spawn.z) + side.rotated(turn) * MATE_GAP * ring
			if ground.is_free(p.x, p.y) and data.height_at(p.x, p.y) >= minf(spawn.y, 0.0) - 0.3:
				return Vector3(p.x, spawn.y, p.y)
	return spawn


## Les combattants d'une équipe, vivants ou non.
func members(team: int) -> Array[Fighter]:
	return fighters.slice(team * team_size, (team + 1) * team_size)


## Les numéros de l'équipe de ce combattant, le sien compris.
func team_ids(f: Fighter) -> Array:
	return members(f.team).map(func(m: Fighter) -> int: return m.id)


## Nombre d'équipes encore debout (en solo : les survivants).
func teams_alive() -> int:
	return alive_count - _extras(_standing({}))


## Équipe -> nombre de ses membres debout, sans compter ceux de « dying ».
func _standing(dying: Dictionary) -> Dictionary:
	var out := {}
	if team_size > 1:
		for f in fighters:
			if f.alive and not dying.has(f.id):
				out[f.team] = int(out.get(f.team, 0)) + 1
	return out


## Survivants au-delà du premier de chaque équipe.
static func _extras(standing: Dictionary) -> int:
	var total := 0
	for count: int in standing.values():
		total += count - 1
	return total


## Autour de qui le monde vit à chaque tic : les humains, et ceux que suit un humain mort.
func watched() -> Array[Fighter]:
	var teams := {}
	for f in fighters:
		if f.human:
			teams[f.team] = true
	var found: Array[Fighter] = []
	for f in fighters:
		if f.alive and (teams.has(f.team) or spectated.has(f.id)):
			found.append(f)
	return found


## Un combattant, un animal ou un habitant, par son numéro.
func being(id: int) -> Fighter:
	return population.find(id) if Population.is_creature(id) else fighters[id - 1]


## Ceux qu'un coup peut atteindre autour d'un point : les combattants vivants et, pour
## un combattant, toute créature. Une créature n'en touche pas d'autres.
func _targets(by: Fighter, pos: Vector3, radius: float) -> Array[Fighter]:
	if by.kind != "":
		var reached := fighters_near(pos, radius)
		if by.stats.temper == "guard": # les gardes s'en prennent aussi aux monstres
			for c in population.near(pos, radius):
				if c.stats.get("monster", false):
					reached.append(c)
		return reached
	# Un cavalier et sa monture ne font qu'une cible : Riding.part les départage.
	# Ni les alliés ni leur monture : coups et flèches les traversent.
	var found: Array[Fighter] = []
	for f in fighters_near(pos, radius):
		if f.mount == null and not Fighter.allied(by, f):
			found.append(f)
	for c in population.near(pos, radius):
		if c.rider != by.id and not (c.rider != 0 and Fighter.allied(by, fighters[c.rider - 1])):
			found.append(c)
	return found


func step_dt(f: Fighter) -> float:
	if not f.alive or winner_id != 0:
		return 0.0
	if f.awake or f.human or time < f.engaged_until:
		return Rules.TICK
	if (tick + 1 + f.id) % Rules.SLEEP_TICKS == 0:
		return Rules.TICK * Rules.SLEEP_TICKS
	return 0.0


func step() -> void:
	_still.clear()
	events.clear()
	refused.clear()
	if winner_id != 0:
		return
	var turns: Array[Fighter] = []
	var spans := PackedFloat32Array()
	var hp_before := {}
	for f in fighters:
		if not f.alive:
			continue
		hp_before[f.id] = f.hp
		var dt := step_dt(f)
		if dt > 0.0:
			turns.append(f)
			spans.append(dt)
	for c in population.list:
		# La plupart dorment : ils sont écartés ici, sans appel.
		if c.span_ticks != 1 and c.engaged_until <= time \
				and (c.span_ticks == 0 or (tick + 1 + c.id) % c.span_ticks != 0):
			continue
		var dt := population.step_dt(c, self)
		if dt > 0.0:
			turns.append(c)
			spans.append(dt)
	tick += 1
	time = tick * Rules.TICK
	mist = _mist_now()
	sky = _sky_now()
	_damage.clear()
	_hits.clear()
	for k in turns.size():
		_act(turns[k], spans[k])
	for k in turns.size():
		_move(turns[k], spans[k])
	_separate()
	_separate_creatures(turns)
	for f in turns:
		if f.mount != null:
			Riding.carry(self, f)
	for f in turns:
		if f.aboard != null: # après les conducteurs : la charrette est à sa place
			Riding.carry_passenger(self, f)
	tracks.step(self, turns)
	# D'abord les impacts des coups déjà lancés, puis les nouveaux départs : la
	# garde jugée à l'impact ne dépend pas de l'ordre des numéros.
	for k in turns.size():
		var f := turns[k]
		if f.swing != "":
			_step_charge(f, spans[k])
		if f.swing != "" and f.charge < 0.0 and f.windup_left < 0.001:
			_impact(f)
	for k in turns.size():
		var f := turns[k]
		Music.step(self, f)
		if f.draw < 0.0 and not f.intent.attack: # rien à lancer : le cas courant
			f.intent.lower = false
			continue
		if Rules.is_weaponless(f.weapon()):
			f.draw = -1.0
		elif f.draw >= 0.0:
			_hold_bow(f, spans[k])
		elif f.intent.attack and f.cooldown < 0.001 and not f.busy():
			f.channel = -1.0
			_start_attack(f)
		f.intent.lower = false
	for k in turns.size():
		_recover(turns[k], spans[k])
	dragon.step(self)
	BossMoves.step(self)
	dragon.hold(self)
	meteor.step(self)
	_move_arrows()
	powers.step(self, turns, spans)
	for k in turns.size():
		if turns[k].kind == "": # les bêtes et les habitants ne craignent pas la brume
			_mist_damage(turns[k], spans[k])
		Wounds.bleed(self, turns[k], spans[k])
	_resolve(hp_before)
	revival.step(self)
	population.judge()
	population.alarm.update(self)
	population.routine.update(self)
	population.convoy.update(self)
	_check_gates()
	_update_awake()
	population.update_awake(self)
	Stats.read(self)


# Points que l'entraînement (src/training) remplace : brume, ciel, portes, mort et fin.

func _mist_now() -> Dictionary:
	return Rules.mist_at(time, gate_time, data.settings)


func _sky_now() -> Dictionary:
	return weather.at(time)


func _check_gates() -> void:
	if winner_id == 0 and gate_time < 0.0 \
			and (alive_count <= Rules.gate_survivors(data.settings) or time >= Rules.gate_after(data.settings) - 0.001):
		gate_time = time
		ground.gates_open = true
		events.append({"t": "gates"})


## Vrai si ce combattant à bout de vie ne meurt pas.
func _spare(_f: Fighter) -> bool:
	return false


func _check_end() -> void:
	if teams_alive() <= 1:
		for f in fighters:
			if f.alive:
				winner_id = f.id
				winner_team = f.team
				for mate in members(f.team):
					mate.rank = 1
				events.append({"t": "over", "winner": f.id, "team": f.team})
				break


func _update_awake() -> void:
	var humans: Array[Vector3] = []
	var watched := watched()
	for f in watched:
		humans.append(f.pos)
	var radius := Rules.WAKE_RADIUS * Rules.WAKE_RADIUS
	for f in fighters:
		var awake := f.human or f in watched
		if not awake:
			for p in humans:
				if p.distance_squared_to(f.pos) < radius:
					awake = true
					break
		f.awake = awake


# --- Gestes -----------------------------------------------------------------

func _act(f: Fighter, dt: float) -> void:
	_count_down(f, dt)
	_breathe(f)
	var i := f.intent
	if i.mount:
		i.mount = false
		Riding.toggle(self, f)
	if f.seated():
		Riding.restrain(f)
	f.crouched = _crouches(f) # avant le ramassage : un témoin juge la posture
	_read_block(f, dt)
	# Une roulade ou une garde possible abandonne la charge ; refusée, elle la laisse.
	if f.charge >= 0.0 and (i.roll or i.block):
		if i.roll and f.stamina < Powers.roll_cost(f) - 0.001:
			_tired(f)
			i.roll = false
		if (i.roll and _has_footing(f)) or (i.block and _may_guard(f)):
			_cancel_charge(f, 0.0)
	# L'échange attend la fin du geste en cours.
	if i.slot >= 0:
		if i.slot > 1 or i.slot == f.active_slot:
			i.slot = -1
		elif not f.busy():
			_swap(f)
			i.slot = -1
	if i.jump:
		i.jump = false
		_start_jump(f)
	powers.act(self, f)
	if i.roll:
		i.roll = false
		f.channel = -1.0
		f.roll_wait = Rules.ROLL_BUFFER
		_roll_wanted[f.id] = i.roll_dir
	if f.roll_wait > 0.0 and not f.busy():
		_start_roll(f)
	if i.drop >= 0: # avant le ramassage : on libère une place, puis on prend
		if not f.busy():
			_discard(f, i.drop)
		i.drop = -1
	if i.trade >= 0:
		Trading.trade(self, f, i.trade, i.trade_with)
		i.trade = -1
	# La touche de ramassage ouvre d'abord le coffre à portée (voir Chests.first).
	if i.pickup == Rules.PICK_NEAREST and (revival.active.has(f.id) or revival.start(self, f)):
		i.pickup = -1
	if i.pickup == Rules.PICK_NEAREST and powers.start_channel(self, f):
		i.pickup = -1
	if i.pickup == Rules.PICK_NEAREST:
		var chest := chests.first(self, f)
		if not chest.is_empty():
			i.open = chest.id
			i.pickup = -1
	if i.open >= 0:
		chests.open(self, f, i.open)
		i.open = -1
	if i.pickup >= 0:
		take(f, i.pickup)
		i.pickup = -1
	_gather(f)
	if i.heal:
		var kind := i.heal_item if i.heal_item != "" \
				else Rules.best_supply(f.supplies, Rules.MAX_HP - f.hp)
		var why := _heal_refusal(f, kind)
		if why != "":
			events.append({"t": "heal_refused", "id": f.id, "why": why})
		else:
			f.heal_item = kind
			f.heal_left = Rules.CONSUMABLES[kind].seconds
			f.heal_drift = 0.0
			f.draw = -1.0
		i.heal = false
		i.heal_item = ""
	# Les bots ont leur propre erreur de visée : seuls les humains « visent ».
	f.aiming = f.human and i.block and Rules.can_aim(f.weapon()) \
			and f.stagger_left <= 0.0 and f.roll_left <= 0.0
	var able := Rules.can_guard(f.weapon(), f.shield)
	if i.block and able and f.stamina <= 0.0:
		f.guard_lock = 1
	elif f.guard_lock == 2 and i.block and f.stamina >= Rules.GUARD_REARM - 0.001:
		f.guard_lock = 0
	f.guard = i.block and able and f.guard_lock == 0 and f.stamina > 0.0 and not f.busy()
	if f.guard:
		f.heal_left = 0.0 # lever la garde annule le soin, sans consommer le bandage


## La garde peut se lever : arme ou bouclier, souffle, et pas bloquée par l'épuisement.
func _may_guard(f: Fighter) -> bool:
	return Rules.can_guard(f.weapon(), f.shield) and f.stamina > 0.0 and (f.guard_lock == 0
			or (f.guard_lock == 2 and f.stamina >= Rules.GUARD_REARM - 0.001))


## Ni en mer profonde ni en l'air : la roulade a un appui.
func _has_footing(f: Fighter) -> bool:
	return not _swims(f) and f.pos.y <= ground.ground_y(f.pos.x, f.pos.z, f.pos.y) + AIR_HEIGHT


## Pourquoi ce soin ne peut pas commencer ; "" s'il le peut (textes : hud.gd).
func _heal_refusal(f: Fighter, kind: String) -> String:
	if f.hp >= Rules.MAX_HP:
		return "full"
	if f.supplies.get(kind, 0) <= 0:
		return "empty"
	if f.heal_left > 0.0:
		return "healing"
	if f.swing != "" or f.stagger_left > 0.0 or f.roll_left > 0.0:
		return "busy"
	return ""


## Accroupi s'il le veut ; frapper, viser, garder, rouler, courir ou nager relèvent.
## En selle, on ne s'accroupit pas.
func _crouches(f: Fighter) -> bool:
	var i := f.intent
	if not i.crouch or f.tune >= 0 or i.attack or i.block or f.swing != "" or f.draw >= 0.0 \
			or f.roll_left > 0.0 or f.stagger_left > 0.0 or f.seated() \
			or (i.run and i.move_dir != Vector3.ZERO):
		return false
	return data.height_at(f.pos.x, f.pos.z) >= SWIM_Y or f.pos.y > SWIM_Y + 0.15


## Presque tous les comptes sont à zéro : ceux-là ne coûtent qu'une lecture.
func _count_down(f: Fighter, dt: float) -> void:
	if f.cooldown != 0.0:
		f.cooldown = _less(f.cooldown, dt)
	if f.stowed_cooldown != 0.0:
		f.stowed_cooldown = _less(f.stowed_cooldown, dt)
	if f.charge < 0.0 and f.windup_left != 0.0: # la charge suspend l'élan
		f.windup_left = _less(f.windup_left, dt)
	if f.recover_left != 0.0:
		f.recover_left = _less(f.recover_left, dt)
	if f.stagger_left != 0.0:
		f.stagger_left = _less(f.stagger_left, dt)
	if f.roll_left != 0.0:
		f.roll_left = _less(f.roll_left, dt)
	powers.count_down(f, dt)
	if f.leap_left != 0.0:
		f.leap_left = _less(f.leap_left, dt)
	if f.roll_wait != 0.0:
		f.roll_wait = _less(f.roll_wait, dt)
	if f.stamina_wait != 0.0:
		f.stamina_wait = _less(f.stamina_wait, dt)


## À bout de souffle (quelle qu'en soit la cause), on ne court plus avant RUN_REARM.
static func _breathe(f: Fighter) -> void:
	if f.stamina < 0.001:
		f.winded = true
	elif f.stamina >= Rules.RUN_REARM - 0.001:
		f.winded = false


## Minuterie diminuée de dt ; les restes d'arrondi valent zéro.
static func _less(left: float, dt: float) -> float:
	var out := left - dt
	return out if out > 0.001 else 0.0


## Appui et relâchement du bouton de garde, dont dépend la parade.
func _read_block(f: Fighter, dt: float) -> void:
	if not f.intent.block and f.guard_lock == 1:
		f.guard_lock = 2
	if f.intent.block:
		if f.block_age < 0.0:
			f.block_age = 0.0
			f.parry_ready = f.block_rest + dt >= Rules.PARRY_REST - 0.001
			if not Rules.can_aim(f.weapon()) \
					and (f.stamina <= 0.0 or (f.guard_lock != 0 and f.stamina < Rules.GUARD_REARM)):
				_tired(f)
		else:
			f.block_age += dt
	elif f.block_age >= 0.0:
		f.block_age = -1.0
		f.block_rest = 0.0
		f.parry_ready = false
	else:
		f.block_rest = minf(f.block_rest + dt, 10.0)


## Prend l'autre ensemble. Chacun garde son délai, sauf deux armes de tir.
func _swap(f: Fighter) -> void:
	f.active_slot = 1 - f.active_slot
	var left := f.cooldown
	f.cooldown = f.stowed_cooldown
	f.stowed_cooldown = left
	if _is_ranged(f.weapons[0]) and _is_ranged(f.weapons[1]):
		f.cooldown = maxf(f.cooldown, f.stowed_cooldown)
		f.stowed_cooldown = f.cooldown
	f.recover_left = Rules.SWAP_SECONDS
	f.guard = false
	f.draw = -1.0
	counts.swaps += 1


static func _is_ranged(key: String) -> bool:
	return key != "" and Rules.cause(key).speed > 0.0


## Ce que src/powers demande à la simulation.
func spend(f: Fighter, cost: float) -> bool:
	return _spend(f, cost)


func has_footing(f: Fighter) -> bool:
	return _has_footing(f)


func targets(by: Fighter, pos: Vector3, radius: float) -> Array[Fighter]:
	return _targets(by, pos, radius)


func hit(target: Fighter, by: int, damage: float, cause: String, from: Vector2,
		head := false, origin := Vector3.INF) -> void:
	_hit(target, by, damage, cause, from, head, origin)


## Paie un geste, ou le refuse faute d'endurance.
func _spend(f: Fighter, cost: float) -> bool:
	if f.stamina < cost - 0.001:
		_tired(f)
		return false
	f.stamina = maxf(f.stamina - cost, 0.0)
	f.stamina_wait = Rules.STAMINA_DELAY
	return true


func _tired(f: Fighter) -> void:
	if time - _tired_at.get(f.id, -1000.0) < TIRED_EVERY - 0.001:
		return
	_tired_at[f.id] = time
	events.append({"t": "tired", "id": f.id})


## Saut demandé. Un humain l'a déjà fait chez lui (sa position arrive peut-être déjà en
## l'air) ; un bot part d'ici, et le serveur le porte. Refusé en selle, à la nage, sans souffle.
func _start_jump(f: Fighter) -> void:
	# Un humain peut se poser tôt (sur un toit) et ressauter : seul un court délai lui est imposé.
	var again := Rules.jump_seconds() + float(Rules.JUMP.lag) - float(Rules.JUMP.again) \
			if f.human else float(Rules.JUMP.lag)
	if f.kind != "" or f.seated() or f.leap_left > again \
			or (_still_swims(f) if f.human else not _has_footing(f)):
		return
	# L'endurance que lit un humain retarde d'un aller-retour : une petite avance lui est faite
	# plutôt que de refuser un saut qu'il a déjà fait chez lui.
	var cost: float = Rules.JUMP.cost
	if f.human and (f.stamina >= cost - float(Rules.JUMP.slack) or time <= float(_jump_credit.get(f.id, -1.0))):
		cost = minf(cost, f.stamina)
		_jump_credit.erase(f.id) # rien de plus tant qu'il n'a pas repris ce souffle
	if not _spend(f, cost):
		return
	var wanted: Vector3 = f.intent.jump_dir
	f.leap_dir = Vector3(wanted.x, 0.0, wanted.z).normalized()
	# Les positions d'un humain arrivent avec du retard : son saut reste accordé un peu après.
	f.leap_left = Rules.jump_seconds() + (float(Rules.JUMP.lag) if f.human else 0.0)
	f.leap_base = f.pos.y
	f.crouched = false
	f.channel = -1.0
	counts.jumps += 1
	# La vue et le son du grand saut (poussière, queue de renard) se branchent là-dessus.
	events.append({"t": "power_use", "id": f.id, "power": "leap"})
	if f.human:
		# Sauter d'un toit : l'appui est là où l'on se tient. Jamais sur terrain nu, ni plus
		# d'un saut au-dessus de ce que le serveur connaît : des sauts enchaînés feraient voler.
		if _jumped.has(f.id) and _on_structure(f.pos):
			var top := maxf(ground.support_y(f.pos.x, f.pos.z, f.pos.y), SWIM_Y) + float(Rules.JUMP.height)
			_footing[f.id] = maxf(_footing.get(f.id, f.pos.y), minf(f.pos.y, top))
		_jumped[f.id] = true


## À la nage, même d'après les positions reçues avec ce saut ? Il est jugé avant elles : qui sort de l'eau et saute
## aussitôt a déjà pied. Ne comptent que les positions à sa portée : elles ne sont pas encore jugées.
func _still_swims(f: Fighter) -> bool:
	if not _swims(f):
		return false
	if not f.intent.has_claim:
		return true
	var reach: float = _budget.get(f.id, CLAIM_MARGIN) + (_grace.get(f.id, 0.0) if tick <= _grace_until else 0.0)
	var ashore := func(at: Vector3) -> bool:
		return Vector2(at.x - f.pos.x, at.z - f.pos.z).length() <= reach and data.height_at(at.x, at.z) >= SWIM_Y
	return not ashore.call(f.intent.claim) \
			and not f.intent.trail.any(func(past: Array) -> bool: return ashore.call(past[0]))


## Au-dessus d'un bâtiment ou d'un décor plein (débords compris) ?
func _on_structure(at: Vector3) -> bool:
	if _structures.is_empty():
		_structures.resize(IslandData.N * IslandData.N)
		for b: Dictionary in data.buildings:
			var reach: float = Vector2(b.size.x, b.size.z).length() * 0.5 + PERCH_MARGIN
			var centre := Vector2(b.pos.x, b.pos.z)
			var span := int(ceil(reach / IslandData.CELL))
			var middle := data.index_at(centre.x, centre.y)
			for dz in range(-span, span + 1):
				for dx in range(-span, span + 1):
					var i := clampi(middle + dz * IslandData.N + dx, 0, _structures.size() - 1)
					if data.cell_pos(i).distance_to(centre) <= reach:
						_structures[i] = 1
	return _structures[data.index_at(at.x, at.z)] == 1


## Roulade demandée et possible : refusée dans la mer profonde ou en l'air.
func _start_roll(f: Fighter) -> void:
	if not _has_footing(f):
		return
	f.roll_wait = 0.0
	if not _spend(f, Powers.roll_cost(f)):
		return
	var wanted: Vector3 = _roll_wanted.get(f.id, Vector3.ZERO)
	var dir := Vector3(wanted.x, 0.0, wanted.z)
	if dir.length_squared() < 0.0001:
		dir = Vector3(-f.intent.aim.x, 0.0, -f.intent.aim.z)
	if dir.length_squared() < 0.0001:
		dir = Vector3.BACK.rotated(Vector3.UP, f.heading)
	f.roll_dir = dir.normalized()
	f.dashing = f.power == "dash"
	f.roll_left = Powers.roll_seconds(f)
	f.crouched = false
	f.heal_left = 0.0
	f.draw = -1.0
	f.guard = false
	counts.rolls += 1
	var rolled := {"t": "roll", "id": f.id, "dir": f.roll_dir}
	if f.dashing:
		rolled["dash"] = true
		powers.counts.dash += 1
	events.append(rolled)


func _move(f: Fighter, dt: float) -> void:
	var i := f.intent
	var before := f.pos
	var fighter := f.kind == ""
	var sprint := i.run and not (fighter and f.winded and not Powers.sprinting(f)) and f.tune < 0 # on ne court pas en jouant
	var hp := f.hp if fighter else Rules.MAX_HP
	if f.aboard != null: # porté par la charrette : ni pas ni position annoncée
		f.running = false
		i.has_claim = false
		i.trail.clear()
		if i.aim.x != 0.0 or i.aim.z != 0.0:
			f.heading = atan2(-i.aim.x, -i.aim.z)
		return
	if f.human:
		_claimed = 0.0
		if f.stamina >= float(Rules.JUMP.cost):
			_jump_credit[f.id] = time + float(Rules.JUMP.late)
		_turn[f.id] = minf(_turn.get(f.id, CLAIM_TURN) + CLAIM_TURN_REGEN * dt, CLAIM_TURN)
		_slide[f.id] = minf(_slide.get(f.id, CLAIM_SLIDE_BANK) + CLAIM_SLIDE_SPEED * dt,
				CLAIM_SLIDE_BANK)
		if i.has_claim:
			i.has_claim = false
			_claimants[f.id] = true
			var kept := true
			for past: Array in i.trail:
				kept = kept and _apply_claim(f, past[0], past[1])
			i.trail.clear()
			if kept:
				_apply_claim(f, i.claim)
		# La course n'est permise que si le client la demande et a du souffle.
		var rate := Powers.roll_speed(f) if f.roll_left > 0.0 else Rules.move_speed(sprint,
				false, f.guard, false, false, f.aiming, f.draw >= 0.0, f.crouched, hp, f.boots)
		if f.roll_left <= 0.0:
			if sprint and f.sprint_grace > 0.0:
				rate *= float(PowerRules.POWERS.sprint.pace)
			if f.cast_left > PowerRules.LAG:
				rate = minf(rate, PowerRules.POWERS.fire.move)
		if f.mount != null: # le souffle et les blessures du cavalier ne freinent pas le cheval
			rate = Riding.stats(f.mount.kind).run
		elif f.charge >= float(Rules.CHARGE.lag) and f.roll_left <= 0.0:
			# Le client n'apprend sa charge qu'après un aller-retour : d'où le délai.
			rate = minf(rate, Rules.CHARGE.speed)
		if f.leap_left > 0.0 and f.roll_left <= 0.0: # l'élan du saut passe avant tout frein de geste
			rate = maxf(rate, Rules.JUMP.speed)
		_pay_run(f, sprint, hp, dt)
		if sprint:
			_ran_until[f.id] = tick + roundi(CLAIM_BANK / Rules.TICK)
		if time < f.chill_until and f.mount == null and f.roll_left <= 0.0: # la roulade garde son élan
			rate *= Rules.CHILL_PACE
		rate *= _claim_wade(f)
		if _flying(f):
			rate = maxf(rate, GlideRules.GLIDE.speed)
		rate = (rate + dragon.run_bonus(self, f)) * CLAIM_SLACK
		_budget[f.id] = minf(_budget.get(f.id, CLAIM_MARGIN) + rate * dt,
				CLAIM_MARGIN + rate * CLAIM_BANK)
	else:
		var dir := Vector3(i.move_dir.x, 0.0, i.move_dir.z).limit_length(1.0)
		var rolling := f.roll_left > 0.0
		if rolling:
			dir = f.roll_dir
		var leaping := f.leap_left > 0.0 and f.leap_dir != Vector3.ZERO # sans élan : sur place
		if leaping:
			dir = f.leap_dir
		if dir != Vector3.ZERO:
			var speed := Powers.roll_speed(f)
			if leaping:
				speed = Rules.JUMP.speed
			elif f.mount != null:
				speed = Riding.speed(Riding.stats(f.mount.kind), i.run, f.stagger_left > 0.0)
			elif not rolling:
				speed = Rules.move_speed(sprint, f.heal_left > 0.0, f.guard, f.swing != "",
						f.stagger_left > 0.0, false, f.draw >= 0.0, f.crouched, hp, f.boots) \
						* Rules.pace_factor(dir, i.aim) * f.pace
				speed *= Powers.run_pace(f) if sprint else 1.0
				if f.cast_left > 0.0:
					speed = minf(speed, PowerRules.POWERS.fire.move)
				if f.swing != "":
					speed *= float(f.tempo.get("move", 1.0))
				if f.charge >= 0.0:
					speed = minf(speed, Rules.CHARGE.speed)
				if time < f.chill_until:
					speed *= Rules.CHILL_PACE
			speed *= _wade(f)
			var step := dir * speed * (minf(dt, f.roll_left) if rolling else dt)
			if f.leap_left > 0.0: # jugé au sol : le saut ne franchit ni mur ni porte
				f.pos.y = f.leap_base
			# Un combattant déjà dans une case bloquée doit pouvoir en sortir (vérifié
			# seulement quand le pas est refusé : c'est rare).
			var to := f.pos + step
			if not ground.can_move(f.pos, to) and ground.is_free(f.pos.x, f.pos.z, f.pos.y):
				if rolling: # la roulade s'arrête à l'obstacle
					to = f.pos
				elif step.x != 0.0 and ground.can_move(f.pos, Vector3(to.x, 0.0, f.pos.z)):
					to = Vector3(to.x, f.pos.y, f.pos.z)
				elif step.z != 0.0 and ground.can_move(f.pos, Vector3(f.pos.x, 0.0, to.z)):
					to = Vector3(f.pos.x, f.pos.y, to.z)
				else:
					to = f.pos
			if to != f.pos:
				to = ground.around(f.pos, to, f.girth if f.kind != "" else 0.0,
						1.0 if f.id % 2 == 0 else -1.0)
			var limit := IslandData.HALF - 4.0
			to.x = clampf(to.x, -limit, limit)
			to.z = clampf(to.z, -limit, limit)
			to.y = ground.walk_y(f.pos, to)
			if not _barred(f, to):
				f.pos = to
		if f.leap_left > 0.0:
			if dir == Vector3.ZERO:
				f.pos.y = f.leap_base
			f.leap_base = f.pos.y
			var t := Rules.jump_seconds() - f.leap_left + dt
			f.pos.y += maxf(Rules.jump_up() * t - 0.5 * float(Rules.JUMP.gravity) * t * t, 0.0)
			if f.leap_left - dt < 0.001:
				f.pos.y = f.leap_base
		dragon.carry(self, f, before, dt)
	var moved := Vector2(f.pos.x - before.x, f.pos.z - before.z)
	f.speed = moved.length() / dt
	if fighter:
		Stats.add(f, "on_horse" if f.mount != null else "on_foot", moved.length())
	# Une course qui coûte : demandée, permise et réellement plus rapide que la marche.
	# La position d'un humain arrive par paquets : sa demande de marche suffit.
	f.running = fighter and sprint and f.mount == null and f.roll_left <= 0.0 \
			and (moved.length_squared() > 0.000001
					or (f.human and i.move_dir.length_squared() > 0.01)) \
			and _faster_than_walk(f) and not _swims(f)
	if f.heal_left > 0.0 and f.roll_left <= 0.0:
		f.heal_drift = maxf(f.heal_drift + moved.length()
				- Rules.walk_speed(f.boots) * Rules.HEAL_PACE * dt, 0.0)
		if f.heal_drift > Rules.HEAL_BREAK:
			interrupt(f)
	if moved.length_squared() > 0.0001:
		f.heading = atan2(-moved.x, -moved.y)
	# À reculons, on reste tourné vers ce qu'on regarde.
	var backing := f.roll_left <= 0.0 and moved.length_squared() > 0.0001 \
			and moved.dot(Vector2(i.aim.x, i.aim.z)) < -0.1 * moved.length()
	if (i.attack or f.guard or f.aiming or f.swing != "" or f.draw >= 0.0 or backing) \
			and (i.aim.x != 0.0 or i.aim.z != 0.0):
		f.heading = atan2(-i.aim.x, -i.aim.z)


## La course d'un humain se paie au mètre accepté, quelle que soit la direction qu'il
## déclare et même si ses positions arrivent groupées. « _ran_until » : couper la demande
## de course juste avant d'envoyer la position ne l'efface pas.
func _pay_run(f: Fighter, sprint: bool, hp: float, dt: float) -> void:
	if _claimed <= 0.001 or f.kind != "" or f.mount != null or f.roll_left > 0.0 or _flying(f) \
			or f.sprint_grace > 0.0 \
			or not (sprint or tick <= int(_ran_until.get(f.id, -1))) \
			or not _faster_than_walk(f) or _swims(f):
		return
	var speed := Rules.move_speed(true, f.heal_left > 0.0, f.guard, f.swing != "",
			f.stagger_left > 0.0, f.aiming, f.draw >= 0.0, f.crouched, hp, f.boots)
	f.stamina = maxf(f.stamina - Rules.RUN_DRAIN * minf(_claimed / speed, CLAIM_STALL_MAX + dt), 0.0)
	f.stamina_wait = Rules.STAMINA_DELAY
	_breathe(f)


## Aucun geste ne ramène la course au pas.
static func _faster_than_walk(f: Fighter) -> bool:
	return Rules.move_speed(true, f.heal_left > 0.0, f.guard, f.swing != "",
			f.stagger_left > 0.0, f.aiming, f.draw >= 0.0, f.crouched, Rules.MAX_HP,
			f.boots) > Rules.walk_speed(f.boots)


## Bêtes et cavaliers restent au sol (qui est déjà en haut peut en sortir).
func _barred(f: Fighter, to: Vector3) -> bool:
	return (not f.climbs or f.mount != null) and ground.decks.raised(to) \
			and not ground.decks.raised(f.pos)


func _swims(f: Fighter) -> bool:
	return data.height_at(f.pos.x, f.pos.z) < SWIM_Y and f.pos.y <= SWIM_Y + 0.15


## Facteur de vitesse de qui patauge (joueurs, bots, bêtes et montures).
func _wade(f: Fighter) -> float:
	return 1.0 if _swims(f) else Rules.wade_pace(data.water_depth(f.pos))


## Celui d'un humain, dont la position ici retarde : le moins profond des alentours, pour ne
## pas le refuser quand il sort de l'eau.
func _claim_wade(f: Fighter) -> float:
	var best := _wade(f)
	for off: Vector3 in [Vector3(WADE_LOOK, 0, 0), Vector3(-WADE_LOOK, 0, 0),
			Vector3(0, 0, WADE_LOOK), Vector3(0, 0, -WADE_LOOK)]:
		if best >= 1.0:
			break
		var p := f.pos + off
		p.y = maxf(f.pos.y, data.height_at(p.x, p.z))
		best = maxf(best, Rules.wade_pace(data.water_depth(p)))
	return best


## Écarte les vivants qui se chevauchent. Le serveur ne déplace jamais un humain
## (sa position serait ensuite refusée) : c'est le bot qui cède, et deux humains
## s'écartent chacun chez soi (player.gd).
func _separate() -> void:
	var living: Array[Fighter] = fighters.filter(func(f: Fighter) -> bool: return f.alive and f.aboard == null)
	# Presque toutes les paires sont loin : les places sont tenues à part, pour les écarter
	# sans relire les combattants.
	var at := PackedVector2Array()
	var widest := 0.0
	for f in living:
		at.append(Vector2(f.pos.x, f.pos.z))
		widest = maxf(widest, f.girth)
	var reach := Rules.MIN_SEPARATION + 2.0 * widest + 0.001
	var far := reach * reach
	for i in living.size():
		var a := living[i]
		for j in range(i + 1, living.size()):
			if at[i].distance_squared_to(at[j]) > far:
				continue
			var b := living[j]
			if a.human and b.human:
				continue
			# Deux coéquipiers bots qui marchent l'un vers l'autre (escalier, porte, coin de
			# maison) se repoussaient sans fin : ceux-là se croisent.
			if not a.human and not b.human and Fighter.allied(a, b) \
					and a.intent.move_dir.dot(b.intent.move_dir) < -HEAD_ON:
				continue
			var gap := Rules.MIN_SEPARATION + a.girth + b.girth
			var dx := b.pos.x - a.pos.x
			var dz := b.pos.z - a.pos.z
			if dx * dx + dz * dz >= gap * gap or absf(b.pos.y - a.pos.y) >= Rules.MELEE_HEIGHT:
				continue
			var dist := sqrt(dx * dx + dz * dz)
			# Exactement au même point : une direction tirée des numéros.
			var away := Vector2(dx, dz) / dist if dist > 0.001 \
					else Vector2.from_angle(a.id * 2.4 + b.id)
			var push := away * (gap - dist + 0.001)
			if a.human:
				_push(b, push)
			elif b.human:
				_push(a, -push)
			else:
				# Si l'un est contre un mur, l'autre fait tout le chemin.
				var moved_a := _push(a, -push * 0.5)
				var moved_b := _push(b, push * (0.5 if moved_a else 1.0))
				if moved_a and not moved_b:
					_push(a, -push * 0.5)
			at[i] = Vector2(a.pos.x, a.pos.z)
			at[j] = Vector2(b.pos.x, b.pos.z)


## Une créature cède la place aux combattants et à ses semblables.
func _separate_creatures(turns: Array[Fighter]) -> void:
	# Les combattants ne bougent plus : leurs places sont relevées une seule fois.
	var living: Array[Fighter] = []
	var spots := PackedVector2Array()
	for f in fighters:
		if f.alive and f.aboard == null: # un passager ne pousse pas sa propre charrette
			living.append(f)
			spots.append(Vector2(f.pos.x, f.pos.z))
	for c in turns:
		if c.kind == "" or c.unseen: # un absent ne cède la place à personne
			continue
		var at := Vector2(c.pos.x, c.pos.z)
		var near: Array[Fighter] = []
		for k in spots.size():
			if spots[k].distance_squared_to(at) <= 4.0:
				near.append(living[k])
		for other in population.near(c.pos, 2.0):
			if other.rider == 0: # sinon son cavalier compte déjà
				near.append(other)
		for other in near:
			var to := Vector2(c.pos.x - other.pos.x, c.pos.z - other.pos.z)
			var gap := Rules.MIN_SEPARATION + c.girth + other.girth
			if other == c or to.length() >= gap or absf(c.pos.y - other.pos.y) >= Rules.MELEE_HEIGHT:
				continue
			var away := to.normalized() if to.length() > 0.001 else Vector2.from_angle(c.id * 2.4)
			_push(c, away * (gap - to.length() + 0.001) * (1.0 if other.kind == "" else 0.5))
		population.moved(c)


## Pousse un bot sans l'enfoncer dans un obstacle : au besoin le long du mur.
func _push(f: Fighter, offset: Vector2) -> bool:
	var raised := ground.decks.raised(f.pos)
	var side := offset.orthogonal()
	for step: Vector2 in [offset, Vector2(offset.x, 0.0), Vector2(0.0, offset.y), side, -side]:
		if step.length_squared() < 0.0001:
			continue
		var x := f.pos.x + step.x
		var z := f.pos.z + step.y
		if not f.human: # poussé contre un tronc, on glisse autour
			var round_it := ground.around(f.pos, Vector3(x, f.pos.y, z), f.girth if f.kind != "" else 0.0)
			x = round_it.x
			z = round_it.z
		# Un combattant déjà pris dans un obstacle peut en sortir ; vérifié en dernier, c'est rare.
		if (not ground.is_free(x, z, f.pos.y) and ground.is_free(f.pos.x, f.pos.z, f.pos.y)) \
				or (raised and not ground.can_move(f.pos, Vector3(x, f.pos.y, z))) \
				or _barred(f, Vector3(x, ground.ground_y(x, z, f.pos.y), z)):
			continue
		f.pos = Vector3(x, ground.ground_y(x, z, f.pos.y), z)
		return true
	return false


## Le serveur a perdu ce temps (gel) : les joueurs, eux, ont continué d'avancer.
func excuse_stall(seconds: float) -> void:
	if tick == 0:
		return
	if tick > _grace_until:
		_grace.clear()
	_grace_until = tick + CLAIM_STALL_TICKS
	for f in fighters:
		if not f.human or not f.alive:
			continue
		var top: float = Riding.stats(f.mount.kind).run if f.mount != null \
				else Rules.move_speed(true, false, false, false, false, false, false, false,
				Rules.MAX_HP, f.boots)
		top *= CLAIM_SLACK
		_grace[f.id] = minf(_grace.get(f.id, 0.0) + top * seconds, top * CLAIM_STALL_MAX)


## « aim » : visée au moment de cette position (celle du dernier message sinon).
## Une position intermédiaire coûte selon la pire des deux visées, la sienne ou la
## dernière (celle qui sert au combat) : mentir entre deux tics ne fait pas reculer
## plus vite. Une vraie volte-face dans une rafale est couverte par CLAIM_TURN.
func _apply_claim(f: Fighter, claim: Vector3, aim := Vector3.ZERO) -> bool:
	var dist := Vector2(claim.x - f.pos.x, claim.z - f.pos.z).length()
	var budget: float = _budget.get(f.id, CLAIM_MARGIN)
	var forgiven := 0.0
	var carried := 0.0
	var drop := ground.ground_y(f.pos.x, f.pos.z, f.pos.y) \
			- ground.ground_y(claim.x, claim.z, f.pos.y)
	# À reculons ou de côté, chaque mètre coûte davantage (la roulade exceptée).
	# Ni à qui glisse le long d'une paroi : la pente l'emporte, pas ses jambes.
	# La pente est celle du sol, jamais la hauteur annoncée par le client.
	if drop > dist * CLAIM_SLIDE:
		carried = minf(minf(dist, drop), _slide.get(f.id, CLAIM_SLIDE_BANK))
		dist -= carried
	elif f.roll_left <= 0.0 and f.mount == null and f.leap_left <= 0.0 and not _flying(f) and dist > 0.02: # en saut, l'élan ne se ménage pas
		var last := Rules.pace_factor(claim - f.pos, f.intent.aim)
		var own := last if aim == Vector3.ZERO else Rules.pace_factor(claim - f.pos, aim)
		if tick <= _grace_until: # après un gel du serveur, la rafale couvre des secondes
			last = own
		var worst := minf(own, last)
		forgiven = minf(dist / worst - dist / own, _turn.get(f.id, CLAIM_TURN))
		dist = dist / worst - forgiven
	var limit := IslandData.HALF - 3.9
	var grace: float = _grace.get(f.id, 0.0) if tick <= _grace_until else 0.0
	var ok := claim.is_finite() and dist <= budget + grace + 0.001 \
			and absf(claim.x) <= limit and absf(claim.z) <= limit
	var low := false # près du sol, ou contre une paroi : une chute peut repartir d'ici
	if ok:
		if not _footing.has(f.id):
			_stand(f, f.pos)
		var floor_y := maxf(ground.ground_y(claim.x, claim.z, claim.y), SWIM_Y)
		low = claim.y <= floor_y + CLAIM_HOVER or ground.brushes(claim)
		# Sur une pente raide, le relief qu'on voit passe parfois bien plus bas que celui du serveur : qui s'y tient
		# n'est pas sous terre.
		var buried := claim.y < floor_y - CLAIM_UNDER \
				and claim.y < maxf(data.surface_at(claim.x, claim.z), SWIM_Y) - CLAIM_STANDING
		# En vol, la hauteur permise ne fait que baisser : qui ne descend pas perd les avantages du vol.
		var flight: Dictionary = _aloft.get(f.id, {})
		if f.glide and flight.is_empty() and f.intent.glide and _high(claim):
			flight = {"y": maxf(claim.y, f.pos.y), "at": time, "on": true}
			_aloft[f.id] = flight
		if not flight.is_empty():
			flight.on = flight.on and claim.y <= _glide_top(flight)
		ok = not buried and (low or claim.y <= _fall_from(f) or _flying(f))
		# Un grand saut accordé monte plus haut que la marge, jamais plus que sa hauteur.
		# Après un saut, on peut tenir et marcher sur un toit, un rocher ou des caisses que
		# seul le client connaît au détail : la même hauteur reste permise au-dessus d'eux.
		var lift: float = Rules.JUMP.height \
				if f.leap_left > 0.0 or (_jumped.has(f.id) and _on_structure(claim)) else 0.0
		# On ne s'élève pas dans les airs : on monte une pente ou un escalier en avançant.
		var under := maxf(ground.support_y(claim.x, claim.z, f.pos.y), SWIM_Y)
		# Loin au-dessus du sol : un saut depuis le dernier appui, ou une chute (on ne
		# remonte pas). Sans ce repère, de petits pas vers le haut répétés feraient voler.
		if claim.y > under + CLAIM_AIR + lift \
				and claim.y > maxf(_footing[f.id] + CLAIM_AIR + lift, f.pos.y):
			ok = false
	if ok and gate_time < 0.0:
		ok = _in_castle(claim) == _in_castle(f.pos)
	if ok:
		ok = not _through_wall(f.pos, claim) and not ground.decks.through_roof(f.pos, claim)
	# On n'entre pas dans la roche d'une montagne ; qui s'y trouve déjà peut bouger et sortir. Un grand saut porte un
	# peu sur son flanc : on y reste près d'où l'on a sauté, donc du même côté, jusqu'à en redescendre. De même pour qui
	# la pente raide d'un massif y pousse, sans monter.
	# Les ailes portent par-dessus la roche, jamais dans les abords du château.
	var over: bool = f.glide and claim.y > data.surface_at(claim.x, claim.z) + float(GlideRules.GLIDE.clear)
	if ok and _aloft.has(f.id):
		ok = not GlideRules.enters(f.pos, claim)
	var walled := ok and not over and Massif.is_wall(data, claim)
	var perch: Vector3 = f.pos
	if Massif.is_wall(data, f.pos):
		if _perch.has(f.id):
			perch = _perch[f.id]
			ok = ok and _near_perch(f, perch, claim)
	elif walled:
		var slips: bool = claim.y <= f.pos.y + CLAIM_SLIP_RISE and data.slope_at(claim.x, claim.z) >= CLAIM_SLIP_SLOPE \
				and Massif.is_thick(data, claim)
		ok = (f.leap_left > 0.0 or slips) and _near_perch(f, perch, claim)
	elif ok and not over:
		ok = not _through_rock(f, claim)
	ok = ok and dragon.claim_ok(self, f, claim)
	if ok:
		if claim.y - maxf(ground.support_y(claim.x, claim.z, claim.y), SWIM_Y) < CLAIM_STANDING \
				or ground.homes.on_solid(claim, CLAIM_STANDING):
			_stand(f, claim)
			_aloft.erase(f.id)
			if f.leap_left <= 0.0:
				_jumped.erase(f.id)
		elif low:
			_fall[f.id] = Vector2(claim.y, time)
		_hung.erase(f.id)
		if not walled:
			_perch.erase(f.id)
		elif not Massif.is_wall(data, f.pos):
			_perch[f.id] = perch
		f.pos = claim
		_turn[f.id] = _turn.get(f.id, CLAIM_TURN) - forgiven
		_slide[f.id] = _slide.get(f.id, CLAIM_SLIDE_BANK) - carried
		_claimed += dist
		_budget[f.id] = budget - dist
		if dist > budget and grace > 0.0:
			_budget[f.id] = 0.0
			_grace[f.id] = maxf(grace - (dist - budget), 0.0)
	else:
		_unhang(f)
		refused.append(f.id)
	return ok


## La roche est-elle en travers d'un pas qui part et arrive hors d'elle ? Seul un grand saut en frôle le flanc.
func _through_rock(f: Fighter, claim: Vector3) -> bool:
	var steps := ceili(Vector2(claim.x - f.pos.x, claim.z - f.pos.z).length() / CLAIM_STEP)
	for k in range(1, steps):
		var p := f.pos.lerp(claim, float(k) / steps)
		if Massif.is_wall(data, p) and not (f.leap_left > 0.0 and _near_perch(f, f.pos, p)):
			return true
	return false


## Ce point est-il à portée de « from », d'où ce joueur a sauté sur la paroi ? Qui en a été poussé plus loin peut toujours s'en
## rapprocher.
func _near_perch(f: Fighter, from: Vector3, claim: Vector3) -> bool:
	var far := Vector2(claim.x - from.x, claim.z - from.z).length()
	return claim.y <= maxf(from.y + float(Rules.JUMP.height) + CLAIM_AIR, f.pos.y) \
			and far <= maxf(CLAIM_PERCH, Vector2(f.pos.x - from.x, f.pos.z - from.z).length() - 0.01)


func _stand(f: Fighter, at: Vector3) -> void:
	_footing[f.id] = at.y
	_stood[f.id] = at
	_fall[f.id] = Vector2(at.y, time)


## Le plus haut où puisse être un joueur depuis la dernière place d'où il ait pu tomber : un grand saut, puis la
## chute. Au bord d'une falaise, le sol est d'un coup bien plus bas : sans ce repère, qui en saute y serait ramené
## sans fin.
func _fall_from(f: Fighter) -> float:
	var from: Vector2 = _fall.get(f.id, Vector2(f.pos.y, time))
	var t := maxf(time - from.y - CLAIM_LATE, Rules.jump_seconds() * 0.5)
	return from.x + CLAIM_AIR + Rules.jump_up() * t - 0.5 * float(Rules.JUMP.gravity) * t * t


## Assez haut au-dessus de tout appui pour que les ailes s'ouvrent ?
func _high(at: Vector3) -> bool:
	return at.y - maxf(ground.support_y(at.x, at.z, at.y), SWIM_Y) > float(GlideRules.GLIDE.min_height)


## Le plus haut où puisse être un vol parti ainsi : il descend toujours.
func _glide_top(flight: Dictionary) -> float:
	return float(flight.y) + 0.5 - float(GlideRules.GLIDE.sink) * float(GlideRules.GLIDE.ceiling) \
			* maxf(time - float(flight.at) - CLAIM_LATE, 0.0)


func _flying(f: Fighter) -> bool:
	return f.glide and _aloft.has(f.id) and bool(_aloft[f.id].on)


## Est-il en train de planer ? Lu par le serveur pour l'image des autres.
func gliding(f: Fighter) -> bool:
	return f.alive and f.intent.glide and _flying(f)


## Le dragon abattu laisse une paire d'ailes par membre d'équipe.
func drop_wings(at: Vector3) -> void:
	for k in team_size:
		_drop(at, "wings", "", 1)


## Un refus de plus. Sans fin et en l'air, un joueur honnête y resterait suspendu : il est reposé. Sur son dernier
## appui s'il l'aurait rejoint en courant pendant ce temps, sans remonter ; sinon au sol, sous lui : sa chute est finie.
## Jamais plus loin : un jeu trafiqué se ferait refuser exprès, pour fuir d'un coup.
## Pris sur la roche où un grand saut l'a porté, même posé : il est rendu à l'endroit d'où il a sauté. Et jamais reposé
## sur un appui pris dans la roche : il y marcherait ensuite librement.
func _unhang(f: Fighter) -> void:
	var under := maxf(ground.support_y(f.pos.x, f.pos.z, f.pos.y), SWIM_Y)
	var perched: bool = _perch.has(f.id) and Massif.is_wall(data, f.pos)
	if (not perched and f.pos.y - under < CLAIM_STANDING) or time - float(_hung.get_or_add(f.id, time)) < CLAIM_HUNG:
		return
	_hung.erase(f.id)
	var back: Vector3 = _stood.get(f.id, f.pos)
	if perched:
		var from: Vector3 = _perch[f.id]
		back = _on_relief(from, maxf(ground.ground_y(from.x, from.z, from.y), SWIM_Y))
	elif Vector2(back.x - f.pos.x, back.z - f.pos.z).length() > CLAIM_HUNG * Rules.RUN_SPEED or back.y > f.pos.y \
			or Massif.is_wall(data, back):
		back = _on_relief(f.pos, under)
	if not dragon.claim_ok(self, f, back): # la porte close ne se passe pas ainsi non plus
		return
	_perch.erase(f.id)
	f.pos = back
	_stand(f, back)


## Ce point, posé sur le relief qu'on y touche : celui du serveur (« low »), lissé, passe parfois bien dessous, et un joueur
## y serait pris dans la roche.
func _on_relief(at: Vector3, low: float) -> Vector3:
	return Vector3(at.x, maxf(low, minf(data.surface_at(at.x, at.z), at.y)), at.z)


## Dans l'enceinte ? Devant une porte, la limite passe par les battants, au fond de
## l'arche : on s'y avance des deux côtés.
func _in_castle(pos: Vector3) -> bool:
	var half := IslandData.CASTLE_HALF
	if minf(absf(pos.x), absf(pos.z)) <= SimGround.GATE_OPEN_X:
		half += (SimGround.GATE_DOOR.x + SimGround.GATE_DOOR.y) * 0.5
	return maxf(absf(pos.x), absf(pos.z)) < half


## Mur, porte close, meuble ou rempart entre les deux positions (à hauteur de poitrine) ?
## Qui est déjà pris dans un obstacle peut en sortir.
func _through_wall(from: Vector3, to: Vector3) -> bool:
	var a := from + Vector3.UP * CLAIM_CHEST
	var b := to + Vector3.UP * CLAIM_CHEST
	if from.y - to.y > CLAIM_FALL: # une chute : le bord quitté n'est pas un mur
		b.y = a.y
	return ground.wall_between(a, b) and not ground.wall_between(a, a + Vector3.UP * 0.01)


## Départ d'un coup : coût payé, puis élan.
func _start_attack(f: Fighter) -> void:
	var key := f.weapon()
	if Rules.WEAPONS[key].speed > 0.0 and f.arrows <= 0:
		key = "fists"
	var stats: Dictionary = Rules.WEAPONS[key]
	# Sans le souffle qu'il faut pour l'élan, le coup part quand même, sans élan.
	var rush: bool = Techniques.rushing(f) and stats.speed <= 0.0 and not Rules.is_weaponless(key) \
			and f.stamina >= Techniques.cost(stats.cost, true) - 0.001
	if not _spend(f, Techniques.cost(stats.cost, rush)):
		return
	f.heal_left = 0.0 # attaquer annule le soin sans consommer le bandage
	f.guard = false
	f.crouched = false
	f.cooldown = f.tempo.get("cooldown", stats.cooldown)
	if Rules.can_draw(key): # on bande ; le trait part au relâchement
		f.draw = 0.0
		f.engaged_until = time + Rules.ENGAGED_SECONDS
		return
	f.swing_from = f.pos
	f.swing = key
	f.swing_rush = rush
	f.held = f.intent.hold
	f.charge = -1.0
	f.swing_power = 0.0
	f.windup_left = f.tempo.get("windup", stats.windup)
	_struck_at[f.id] = time
	events.append({"t": "attack", "id": f.id, "weapon": key})
	if stats.speed > 0.0:
		f.engaged_until = time + Rules.ENGAGED_SECONDS
	else:
		for other in fighters_near(f.pos, Rules.ENGAGE_RADIUS):
			other.engaged_until = time + Rules.ENGAGED_SECONDS
	if f.windup_left <= 0.0:
		_impact(f)


## Attaque tenue : l'élan s'arrête arme levée, la puissance monte, le relâchement frappe.
## Le serveur mesure lui-même la tenue ; un appui bref ne change rien au coup.
func _step_charge(f: Fighter, dt: float) -> void:
	var key := f.swing
	# En selle, pas de charge : le clic tenu reste un coup ordinaire.
	f.held = f.held and f.intent.hold and f.mount == null
	if not Rules.can_charge(key):
		return
	var stats: Dictionary = Rules.WEAPONS[key]
	var windup: float = f.tempo.get("windup", stats.windup)
	var strike := windup * (1.0 - float(Rules.CHARGE.raise))
	if f.charge < 0.0:
		if f.held and not f.intent.block and f.windup_left <= strike + 0.001:
			f.charge = 0.0
			f.swing_rush = false # armer une charge arrête l'élan
			f.engaged_until = time + Rules.ENGAGED_SECONDS
		return
	if f.intent.lower: # un bot renonce
		_cancel_charge(f, Rules.RECOVERY)
		return
	f.engaged_until = time + Rules.ENGAGED_SECONDS
	if f.held and f.charge < float(Rules.CHARGE.hold) - 0.001 and f.stamina > 0.0:
		var ramp: float = Rules.CHARGE.full - Rules.CHARGE.grace
		var rate := 0.0
		if f.charge >= float(Rules.CHARGE.full):
			rate = Rules.CHARGE.upkeep
		elif f.charge >= float(Rules.CHARGE.grace):
			rate = float(stats.cost) * (float(Rules.CHARGE.cost) - 1.0) / ramp
		f.charge += dt
		f.stamina = maxf(f.stamina - rate * dt, 0.0)
		f.stamina_wait = Rules.STAMINA_DELAY
		return
	f.held = false # un coup lancé ne se recharge pas
	# Relâché : une charge trop courte reste un coup ordinaire, au même instant.
	if f.charge <= float(Rules.CHARGE.grace) + 0.001:
		f.windup_left = maxf(f.windup_left - f.charge, 0.0)
	else:
		f.swing_power = Rules.charge_power(f.charge)
		f.windup_left = maxf(f.windup_left, strike)
		f.cooldown = maxf(f.cooldown, float(f.tempo.get("cooldown", stats.cooldown)) - windup)
		_struck_at[f.id] = time
		events.append({"t": "release", "id": f.id, "weapon": key})
	f.charge = -1.0


func _cancel_charge(f: Fighter, recover: float) -> void:
	f.swing = ""
	f.charge = -1.0
	f.windup_left = 0.0
	f.recover_left = recover
	events.append({"t": "charge_cancel", "id": f.id})


## Arc bandé : la puissance monte tant que l'attaque est tenue, le relâchement tire.
## La tenir à pleine puissance use ; à bout d'endurance, l'arc retombe sans tirer.
func _hold_bow(f: Fighter, dt: float) -> void:
	if not Rules.can_draw(f.weapon()) or f.arrows <= 0 or f.intent.lower:
		f.draw = -1.0
		return
	if not f.intent.attack:
		# Un joueur a tenu jusqu'à maintenant, ce tic compris ; un bot a jugé sur « draw ».
		var power := Rules.draw_power(f.draw + (dt if f.human else 0.0))
		f.draw = -1.0
		f.recover_left = Rules.RECOVERY
		f.engaged_until = time + Rules.ENGAGED_SECONDS
		_struck_at[f.id] = time
		events.append({"t": "attack", "id": f.id, "weapon": f.weapon()})
		var aim := f.intent.aim.normalized() if f.intent.aim.length_squared() > 0.0001 \
				else Vector3.FORWARD.rotated(Vector3.UP, f.heading)
		_shoot(f, f.weapon(), Rules.shot(f.weapon(), power), aim)
		return
	f.draw += dt
	if f.draw > Rules.DRAW_FULL + 0.001:
		f.stamina = maxf(f.stamina - Rules.DRAW_UPKEEP * dt, 0.0)
		f.stamina_wait = Rules.STAMINA_DELAY
		if f.stamina <= 0.0:
			f.draw = -1.0


## Fin de l'élan : cible, portée, angle et murs sont jugés maintenant.
func _impact(f: Fighter) -> void:
	var key := f.swing
	var stats: Dictionary = Rules.WEAPONS[key]
	f.swing = ""
	f.windup_left = 0.0
	f.recover_left = Rules.RECOVERY
	var aim := f.intent.aim.normalized() if f.intent.aim.length_squared() > 0.0001 \
			else Vector3.FORWARD.rotated(Vector3.UP, f.heading)
	if stats.speed > 0.0:
		if f.arrows > 0:
			_shoot(f, key, stats, aim)
		return
	var flat := Vector2(aim.x, aim.z)
	if flat.length_squared() < 0.0001:
		flat = Vector2(0, -1).rotated(-f.heading)
	dragon.struck(self, f, flat, stats.range, stats.angle)
	var best: Fighter = null
	var best_dist: float = stats.range + 0.001
	for other in _targets(f, f.pos, best_dist + WIDEST):
		if other == f or other.rolling_safe():
			continue
		var to := Vector2(other.pos.x - f.pos.x, other.pos.z - f.pos.z)
		var dist := maxf(to.length() - other.girth, 0.0)
		if dist > best_dist or absf(other.pos.y - f.pos.y) >= Rules.MELEE_HEIGHT:
			continue
		if dist > 0.05 and absf(flat.angle_to(to)) > deg_to_rad(stats.angle) + 0.001:
			continue
		if not ground.line_clear(f.pos + Vector3.UP * CHEST, other.pos + Vector3.UP * CHEST):
			continue
		best = other
		best_dist = dist
	if best != null:
		# Hauteur du coup au droit de la cible, selon la visée verticale.
		var head := false
		var level := Vector2(aim.x, aim.z).length()
		var height := minf(Rules.SHOT_HEIGHT, f.tall) + f.lift - (best.pos.y - f.pos.y) \
				+ (aim.y / level * best_dist if level > 0.1 else 0.0)
		best = Riding.part(self, best, height)
		var technique := Techniques.judge(time, f, best, key)
		if level > 0.1 and best.upright:
			head = Rules.is_head(height - best.lift, best.tall - best.height())
		# Charge et technique ne se multiplient pas : la plus forte compte.
		var boost := maxf(lerpf(1.0, Rules.CHARGE.damage, f.swing_power),
				Techniques.factor(technique, key))
		_hit(best, f.id, float(stats.damage) * boost * Riding.charge(f), key,
				Vector2(f.pos.x - best.pos.x, f.pos.z - best.pos.z), head, f.swing_from, technique,
				Riding.unseats(best, height))


## Soin en cours, course et retour de l'endurance.
func _recover(f: Fighter, dt: float) -> void:
	if f.heal_left > 0.0:
		f.heal_left -= dt
		if f.heal_left < 0.001:
			f.heal_left = 0.0
			Wounds.close(f)
			var kind := f.heal_item if f.heal_item != "" else "bandage"
			f.hp = minf(f.hp + float(Rules.CONSUMABLES[kind].heal), Rules.MAX_HP)
			f.supplies[kind] = int(f.supplies.get(kind, 0)) - 1
	if f.guard: # tenir la garde use, et rien ne revient
		f.stamina = maxf(f.stamina - Rules.GUARD_UPKEEP * dt, 0.0)
		if f.stamina < 0.001:
			f.stamina = 0.0
			f.guard = false
			f.guard_lock = 1
		return
	if f.running:
		if f.sprint_left > 0.0:
			return
		if not _claimants.has(f.id): # qui envoie sa position paie au mètre (_pay_run)
			f.stamina = maxf(f.stamina - Rules.RUN_DRAIN * dt, 0.0)
		f.stamina_wait = Rules.STAMINA_DELAY
		_breathe(f)
		return
	if f.stamina_wait > 0.0 or f.draw >= 0.0 or f.swing != "" or f.roll_left > 0.0 or f.cast_left > 0.0 or f.stamina >= Rules.MAX_STAMINA:
		return
	f.stamina = minf(f.stamina + Rules.STAMINA_REGEN * dt, Rules.MAX_STAMINA)


func _shoot(f: Fighter, key: String, stats: Dictionary, aim: Vector3) -> void:
	f.arrows -= 1
	# En marchant sans viser, la flèche s'écarte ; au galop, davantage et même en visant.
	var spread := deg_to_rad(Riding.shot_spread(f))
	if f.human and not f.aiming and f.intent.move_dir.length_squared() > 0.01:
		spread += deg_to_rad(Rules.HIP_SPREAD)
	if spread > 0.0:
		var side := aim.cross(Vector3.UP)
		aim = aim.rotated(Vector3.UP, rng.randf_range(-spread, spread))
		if side.length_squared() > 0.0001:
			aim = aim.rotated(side.normalized(), rng.randf_range(-spread, spread)).normalized()
	var from := f.pos + Vector3.UP * (Rules.SHOT_HEIGHT + f.lift) # en selle, de plus haut
	var dir := Rules.zeroed(aim, stats.speed)
	_arrows.append({"id": _next_arrow, "by": f.id, "weapon": key, "from": from, "dir": dir,
			"speed": stats.speed, "damage": stats.damage, "range": stats.range, "t": 0.0,
			"done": 0.0})
	events.append({"t": "arrow", "arrow": _next_arrow, "by": f.id, "from": from, "dir": dir,
			"speed": stats.speed, "weapon": key})
	_next_arrow += 1


## La trajectoire est une parabole, suivie par petits segments d'un tic.
func _move_arrows() -> void:
	var kept: Array[Dictionary] = []
	for a in _arrows:
		var t: float = a.t + Rules.TICK
		var from := Rules.arrow_point(a.from, a.dir, a.speed, a.t)
		var to := Rules.arrow_point(a.from, a.dir, a.speed, t)
		var length := from.distance_to(to)
		# La portée se compte le long du vol.
		var share := minf((float(a.range) - float(a.done)) / maxf(length, 0.001), 1.0)
		var stop := share < 1.0
		to = from.lerp(to, share)
		var clear := ground.ray_hit(from, to)
		if clear < 1.0:
			to = from.lerp(to, clear)
			stop = true
		var hit: Fighter = null
		var hit_at := INF
		var hit_pos := to
		var middle := (from + to) * 0.5
		var near := from.distance_to(to) * 0.5 + 3.0
		for f in _targets(being(a.by), middle, near):
			if f.id == a.by or f.pos.distance_squared_to(middle) > near * near \
					or f.rolling_safe():
				continue
			var pair := Geometry3D.get_closest_points_between_segments(from, to,
					f.pos + Vector3.UP * BODY_LOW, f.pos + Vector3.UP * maxf(Riding.top(self, f), 0.3))
			if pair[0].distance_to(pair[1]) < Rules.ARROW_HIT_RADIUS + f.girth:
				var along := from.distance_to(pair[0])
				if along < hit_at:
					hit = f
					hit_at = along
					hit_pos = pair[0]
		if hit != null:
			hit.engaged_until = time + Rules.ENGAGED_SECONDS
			hit = Riding.part(self, hit, hit_pos.y - hit.pos.y)
			var flying: Vector3 = a.dir
			var head := _head_shot(a, hit)
			_hit(hit, a.by, a.damage, a.weapon, Vector2(-flying.x, -flying.z), head, a.from, "",
					Riding.unseats(hit, hit_pos.y - hit.pos.y))
			events.append({"t": "arrow_end", "arrow": a.id, "pos": hit_pos, "by": a.by,
					"hit": true, "head": head})
		elif stop:
			events.append({"t": "arrow_end", "arrow": a.id, "pos": to})
		else:
			a.t = t
			a.done += length
			kept.append(a)
	_arrows = kept


## La trajectoire passe-t-elle par la tête ? Jugé au plus près de l'axe du corps,
## sur toute la courbe de la flèche : le découpage en tics ne change rien.
func _head_shot(a: Dictionary, target: Fighter) -> bool:
	var flat := Vector2(a.dir.x, a.dir.z) * float(a.speed)
	if flat.length_squared() < 0.0001 or not target.upright:
		return false
	var to := Vector2(target.pos.x - a.from.x, target.pos.z - a.from.z)
	var t := maxf(to.dot(flat) / flat.length_squared(), 0.0)
	return (flat * t).distance_to(to) <= Rules.HEAD_RADIUS \
			and Rules.is_head(Rules.arrow_point(a.from, a.dir, a.speed, t).y - target.pos.y - target.lift,
					target.tall - target.height())


## Dégâts qui s'écoulent, sans coup (un saignement) : ni garde ni armure, et rien n'est
## interrompu. told : le montant annoncé à l'écran, 0 pour se taire à ce tic.
func drip(f: Fighter, by: int, amount: float, cause: String, told: float) -> void:
	_damage.append({"to": f, "by": by, "amount": amount, "cause": cause, "drip": true, "told": told,
			"silent": told <= 0.0})


## Tue sur le coup, garde et armure comprises (l'impact de la météorite).
func crush(f: Fighter, cause: String) -> void:
	_damage.append({"to": f, "by": 0, "amount": f.hp + Rules.MAX_HP, "cause": cause})


## Coup d'arme : la garde puis les dégâts sont appliqués à la fin du tic, tous
## ensemble. from : direction d'où vient le coup, vue de la cible.
func _hit(target: Fighter, by: int, damage: float, cause: String, from: Vector2,
		head := false, origin := Vector3.INF, technique := "", unseat := false) -> void:
	if time <= truce:
		return
	var from_who := being(by)
	damage *= from_who.strength * MatchSettings.factor(data.settings, "damage")
	if target.human and not from_who.human and from_who.kind == "":
		damage *= bot_damage if bot_damage >= 0.0 else MatchSettings.factor(data.settings, "bot_damage")
	if target.kind != "":
		population.struck(target, by)
		var ward := BossMoves.ward(target, from_who.pos, origin)
		if ward < 1.0:
			damage *= ward
			events.append({"t": "warded", "id": by, "target": target.id})
		if target.stats.get("boss", false): # en équipe, chaque coup compte moins
			damage *= BossStrength.toughness(target)
	_hits.append({"to": target, "by": by, "damage": damage, "cause": cause, "from": from,
			"head": head, "tech": technique, "unseat": unseat})


## La garde de la cible couvre-t-elle ce coup ?
func _guards(f: Fighter, hit: Dictionary) -> bool:
	if not f.guard or Rules.cause(hit.cause).get("unblockable", false):
		return false
	# L'arme seule n'arrête pas les flèches.
	if _is_ranged(hit.cause) and Rules.usable_shield(f.weapon(), f.shield) == 0:
		return false
	var aim := Vector2(f.intent.aim.x, f.intent.aim.z)
	if aim.length_squared() < 0.0001:
		aim = Vector2(0, -1).rotated(-f.heading)
	var from: Vector2 = hit.from
	return from.length_squared() < 0.0025 \
			or absf(aim.angle_to(from)) <= deg_to_rad(Rules.GUARD_ANGLE) + 0.001


## Parades, pertes de garde et dégâts qui passent. Les coups d'un même tic sur une
## même cible sont jugés ensemble : leur ordre ne change rien.
func _guard_hits(staggers: Dictionary, broken: Dictionary) -> void:
	var drains := {} ## id de la cible -> endurance demandée par ses coups gardés
	var passed: Array[Dictionary] = []
	for hit in _hits:
		var f: Fighter = hit.to
		var melee: bool = not _is_ranged(hit.cause)
		counts.melee += int(melee)
		hit.blocked = _guards(f, hit)
		hit.parry = false
		hit.drain = 0.0
		if not hit.blocked:
			continue
		var shield := Rules.usable_shield(f.weapon(), f.shield)
		hit.shield = shield
		hit.parry = f.parry_ready and f.block_age <= Rules.PARRY_WINDOW + 0.001
		if hit.parry and melee:
			Techniques.parried(time, f)
		if not hit.parry:
			hit.drain = Rules.ARROW_SHIELD_DRAIN if not melee else \
					hit.damage * float(Rules.cause(hit.cause).crush) * Rules.SHIELD_DRAIN[shield]
			drains[f.id] = drains.get(f.id, 0.0) + hit.drain
	for hit in _hits:
		var f: Fighter = hit.to
		if hit.parry:
			f.stamina = minf(f.stamina + Rules.PARRY_GAIN, Rules.MAX_STAMINA)
	for id: int in drains:
		var f := being(id)
		if drains[id] >= f.stamina - 0.001:
			broken[id] = true
			f.stamina = 0.0
			f.guard = false
			f.guard_lock = 1
			staggers[id] = maxf(staggers.get(id, 0.0), Rules.BREAK_STAGGER)
		else:
			f.stamina -= drains[id]
		f.stamina_wait = Rules.STAMINA_DELAY
	for hit in _hits:
		var f: Fighter = hit.to
		var passing: float = hit.damage
		if hit.blocked:
			var melee: bool = not _is_ranged(hit.cause)
			var broke: bool = not hit.parry and broken.has(f.id)
			if hit.parry:
				passing = 0.0
				counts.parries += int(melee)
				if melee:
					staggers[hit.by] = maxf(staggers.get(hit.by, 0.0), Rules.PARRY_STAGGER)
			elif broke:
				counts.breaks += int(melee)
			else:
				counts.guards += int(melee)
				if hit.shield > 0:
					passing *= Rules.SHIELD_LEAK[hit.shield] if melee else 0.0
				else:
					passing *= float(Rules.WEAPONS[f.weapon()].leak)
			events.append({"t": "blocked", "id": f.id, "by": hit.by, "amount": hit.drain,
					"parry": hit.parry, "broken": broke})
		if not _is_ranged(hit.cause):
			Techniques.landed(time, being(hit.by), f, hit.get("tech", ""), hit.blocked and not broken.has(f.id))
		if passing > 0.0:
			# La tête ne pèse pas sur la garde, seulement sur ce qui passe.
			if hit.head:
				passing *= Rules.HEAD_ARROW if _is_ranged(hit.cause) else Rules.HEAD_MELEE
			passed.append({"to": f, "by": hit.by, "cause": hit.cause, "head": hit.head, "unseat": hit.get("unseat", false),
					"tech": "" if hit.blocked and not broken.has(f.id) else hit.get("tech", ""),
					"amount": passing * Rules.through_armor(f.armor, hit.cause)})
	# Les coups d'armes avant la brume, pour l'attribution d'une mort.
	_damage = passed + _damage


## Soin annulé par un coup ou une course : l'objet reste dans le sac.
func interrupt(f: Fighter) -> void:
	if f.heal_left <= 0.0:
		return
	f.heal_left = 0.0
	events.append({"t": "interrupted", "id": f.id})


## Jette une arme (0, 1) ou un objet du sac (2 et plus, ordre de CONSUMABLES).
func _discard(f: Fighter, slot: int) -> void:
	if slot < 2:
		if f.weapons[slot] == "":
			return
		_drop(f.pos, "weapon", f.weapons[slot], 0)
		f.weapons[slot] = ""
		if slot == f.active_slot:
			f.draw = -1.0
		return
	if slot - 2 >= Rules.CONSUMABLES.size():
		return
	var kind: String = Rules.CONSUMABLES.keys()[slot - 2]
	if f.supplies.get(kind, 0) <= 0:
		return
	f.supplies[kind] -= 1
	if f.supplies[kind] <= 0 and f.heal_item == kind:
		f.heal_left = 0.0
	f.left_behind[_drop(f.pos, kind, "", 1)] = true


## Vacillement : le coup lancé, la garde et le soin sont perdus.
func _stagger(f: Fighter, seconds: float) -> void:
	f.stagger_left = maxf(f.stagger_left, seconds)
	f.cast_left = 0.0
	f.channel = -1.0
	f.swing = ""
	f.charge = -1.0
	f.draw = -1.0
	f.windup_left = 0.0
	f.recover_left = 0.0
	f.heal_left = 0.0
	f.guard = false
	f.crouched = false


func _mist_damage(f: Fighter, dt: float) -> void:
	var radius: float = mist.radius
	if radius > 0.0 and f.pos.x * f.pos.x + f.pos.z * f.pos.z <= radius * radius:
		return
	_damage.append({"to": f, "by": 0, "amount": mist.damage * dt, "told": mist.damage, "cause": "mist",
			# Un seul événement par seconde passée dans la brume.
			"silent": floori(time + 0.001) == floori(time - dt + 0.001)})


func _resolve(hp_before: Dictionary) -> void:
	var dead: Array[Fighter] = []
	var killer := {}
	var staggers := {} ## id -> durée du vacillement
	var broken := {} ## id -> garde brisée à ce tic
	_guard_hits(staggers, broken)
	for d in _damage:
		var f: Fighter = d.to
		if f.hp <= 0.0001:
			continue
		Stats.damage(self, f, d.by, minf(d.amount, f.hp))
		f.hp -= d.amount
		Wounds.dealt(self, f, d)
		if d.by != 0 and not d.get("drip", false): # un coup reçu interrompt le soin ; la brume non
			f.last_hurt_by = d.by
			f.last_hurt_time = time
			interrupt(f)
			f.channel = -1.0
			Music.stop(f) # la musique s'arrête net
			if f.kind == "":
				revival.stop(self, f, "hit")
			if Techniques.BREAKS_DRAW and f.draw >= 0.0 and f.kind == "" \
					and being(d.by).kind == "" and not _is_ranged(d.cause):
				f.draw = -1.0
				f.recover_left = Rules.RECOVERY
			if f.charge >= 0.0 and d.amount >= float(Rules.CHARGE.broken_by):
				_cancel_charge(f, Rules.RECOVERY)
		if not d.get("silent", false):
			# Un saignement s'annonce comme la brume, sans auteur : personne ne frappe à cet instant.
			var hurt := {"t": "hurt", "id": f.id, "by": 0 if d.get("drip", false) else d.by,
					"amount": d.get("told", d.amount)}
			if d.get("head", false):
				hurt["head"] = true
			if d.get("tech", "") != "":
				hurt["tech"] = d.tech
			events.append(hurt)
		if d.get("unseat", false) and f.mount != null and f.hp > 0.0001:
			Riding.dismount(self, f, true)
		if f.hp <= 0.0001 and f.kind != "":
			f.hp = 0.0
			population.kill(f, d.by)
		elif f.hp <= 0.0001 and not _spare(f):
			f.hp = 0.0
			dead.append(f)
			killer[f.id] = d
	for id: int in staggers:
		var f := being(id)
		if f.hp > 0.0 and time >= f.steady_until - 0.001:
			_stagger(f, staggers[id])
	for id: int in broken:
		being(id).steady_until = time + Rules.STAGGER_REST
	if not dead.is_empty():
		for f in dead:
			var by: int = killer[f.id].by
			if by != 0:
				being(by).kills += 1
		# Du mieux classé au moins bien classé.
		dead.sort_custom(func(a: Fighter, b: Fighter) -> bool:
			if not is_equal_approx(hp_before[a.id], hp_before[b.id]):
				return hp_before[a.id] > hp_before[b.id]
			if a.kills != b.kills:
				return a.kills > b.kills
			return a.id < b.id)
		# Le rang compte les équipes : il tombe quand la dernière de l'équipe tombe.
		var standing := _standing(killer)
		var after := alive_count - dead.size()
		if after - _extras(standing) <= 0:
			# Tous morts au même tic : le premier reste debout et son équipe gagne.
			var saved: Fighter = dead.pop_front()
			saved.hp = 1.0
			standing[saved.team] = int(standing.get(saved.team, 0)) + 1
			after += 1
		var left := after - _extras(standing)
		var out: Array[int] = [] # équipes éliminées à ce tic, la mieux classée d'abord
		for f in dead:
			if not standing.has(f.team) and not f.team in out:
				out.append(f.team)
		for k in out.size():
			for f in members(out[k]):
				f.rank = left + 1 + k
		for f in dead:
			_die(f, killer[f.id].by, killer[f.id].cause)
		for f in dead:
			crown.fallen(self, f, killer[f.id].by)
		alive_count = after
	_check_end()


func _die(f: Fighter, by: int, cause: String) -> void:
	if f.aboard != null:
		Riding.leave(self, f, false)
	if f.mount != null:
		Riding.dismount(self, f)
	f.alive = false
	f.killed_by = by
	f.tally["survived"] = time
	f.speed = 0.0
	f.heal_left = 0.0
	f.charge = -1.0
	f.swing = ""
	f.windup_left = 0.0
	f.recover_left = 0.0
	f.stagger_left = 0.0
	f.roll_left = 0.0
	f.roll_wait = 0.0
	Powers.clear(f)
	f.glide = false
	_aloft.erase(f.id)
	f.guard = false
	f.aiming = false
	f.crouched = false
	f.draw = -1.0
	Wounds.close(f)
	Music.stop(f)
	var died := {"t": "died", "id": f.id, "by": by, "cause": cause, "rank": f.rank}
	if by != 0 and being(by).kind != "":
		died["by_kind"] = being(by).kind
	events.append(died)
	for key in f.weapons:
		if key != "":
			_drop(f.pos, "weapon", key, 0)
	if f.armor > 0:
		_drop(f.pos, "armor", "", f.armor)
	if f.shield > 0:
		_drop(f.pos, "shield", "", f.shield)
	if f.boots > 0:
		_drop(f.pos, "boots", "", f.boots)
	for kind: String in Rules.CONSUMABLES:
		if f.supplies.get(kind, 0) > 0:
			_drop(f.pos, kind, "", f.supplies[kind])
	if f.arrows > 0:
		_drop(f.pos, "arrows", "", f.arrows)
	if team_size > 1: # son âme, et celles qu'il portait
		_drop(f.pos, "soul", "", 1 + f.souls)
	f.souls = 0
	f.weapons = ["", ""]
	f.armor = 0
	f.shield = 0
	f.boots = 0
	f.supplies = {}
	f.arrows = 0


## L'allié revient sur le parvis de l'église, à mi-vie et sans équipement (revival.gd).
func revive(f: Fighter, by: Fighter, church: int) -> void:
	var altar: Vector2 = data.churches[church].altar
	var spot := _beside(Vector3(altar.x, float(data.churches[church].y), altar.y), 1)
	f.pos = Vector3(spot.x, ground.ground_y(spot.x, spot.z), spot.z)
	f.alive = true
	f.hp = Rules.MAX_HP * ReviveRules.HP_SHARE
	f.rank = 0
	f.killed_by = 0
	f.last_hurt_by = 0
	f.stamina = 100.0
	f.winded = false
	f.cooldown = 0.0
	f.stowed_cooldown = 0.0
	f.intent = Fighter.Intent.new()
	f.awake = true
	_budget.erase(f.id)
	_footing.erase(f.id)
	_grace.erase(f.id)
	_turn.erase(f.id)
	alive_count += 1
	events.append({"t": "revived", "id": f.id, "by": by.id})


# --- Butin ------------------------------------------------------------------

## owner : village à qui l'objet appartient ; -1, à personne. Le prendre est un vol.
func add_loot(kind: String, item: String, amount: int, pos: Vector3, owner := -1) -> int:
	if owner < 0: # ce qui est à quelqu'un reste où il l'a posé
		pos = _clear_of_loot(pos)
	var id := _next_loot
	_next_loot += 1
	loot[id] = {"id": id, "kind": kind, "item": item, "amount": amount, "pos": pos, "owner": owner}
	var key := Vector2i(floori(pos.x / LOOT_HASH), floori(pos.z / LOOT_HASH))
	if not _loot_cells.has(key):
		_loot_cells[key] = []
	_loot_cells[key].append(id)
	return id


## Une place sans autre objet, au même niveau, en s'écartant en anneaux ; à défaut, la place voulue.
func _clear_of_loot(at: Vector3) -> Vector3:
	var gap: float = Rules.LOOT_SPREAD.gap
	if _no_loot(at, gap):
		return at
	for ring in range(1, int(Rules.LOOT_SPREAD.rings) + 1):
		for k in int(Rules.LOOT_SPREAD.around) * ring:
			var off := Vector2.from_angle(TAU * k / (int(Rules.LOOT_SPREAD.around) * ring)) * gap * ring
			var spot := at + Vector3(off.x, 0.0, off.y)
			if not _no_loot(spot, gap) or not ground.is_free(spot.x, spot.z, at.y) \
					or not ground.line_clear(at + Vector3.UP * float(Rules.LOOT_SPREAD.over),
					spot + Vector3.UP * float(Rules.LOOT_SPREAD.over)):
				continue
			var floor_y := ground.ground_y(spot.x, spot.z, at.y)
			if absf(floor_y - ground.ground_y(at.x, at.z, at.y)) < float(Rules.LOOT_SPREAD.step):
				return Vector3(spot.x, floor_y + at.y - ground.ground_y(at.x, at.z, at.y), spot.z)
	return at


func _no_loot(at: Vector3, gap: float) -> bool:
	return loot_near(at, gap * 0.99).all(func(l: Dictionary) -> bool:
			return absf(l.pos.y - at.y) > float(Rules.LOOT_SPREAD.level))


func remove_loot(id: int) -> void:
	if not loot.has(id):
		return
	var pos: Vector3 = loot[id].pos
	_loot_cells[Vector2i(floori(pos.x / LOOT_HASH), floori(pos.z / LOOT_HASH))].erase(id)
	loot.erase(id)


## Pose un objet à côté d'un point, sur une case libre.
func _drop(around: Vector3, kind: String, item: String, amount: int) -> int:
	var at := around
	for attempt in 6:
		var offset := Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.5, 1.2)
		var x := around.x + offset.x
		var z := around.z + offset.y
		# Au même niveau : ce qui tombe d'un mort sur un rempart y reste.
		if ground.is_free(x, z, around.y) and absf(ground.ground_y(x, z, around.y) - around.y) < 1.0:
			at = around + Vector3(offset.x, 0.0, offset.y)
			break
	at.y = ground.ground_y(at.x, at.z, around.y)
	return add_loot(kind, item, amount, at)


## Ce qu'un combattant ramasse en passant, sans touche : les âmes (en équipe) et, à pied, les soins et les flèches. Jamais ce
## qui est à quelqu'un (ce serait un vol), ni ce qu'on a lâché soi-même, ni pendant un soin.
func _gather(f: Fighter) -> void:
	if Population.is_creature(f.id):
		return # seuls les combattants ramassent : ni les gardes, ni les habitants, ni les bêtes
	for item: Dictionary in loot_near(f.pos, Rules.PICKUP_RANGE):
		if item.kind == "soul":
			if team_size > 1 and Vector2(item.pos.x - f.pos.x, item.pos.z - f.pos.z).length() <= ReviveRules.SOUL_PULL:
				take(f, item.id)
		elif item.kind == "wings":
			if f.human and not f.glide and not f.seated():
				events.append({"t": "picked", "id": f.id, "loot": item.id})
				remove_loot(item.id)
				f.glide = true
		elif not f.seated() and (Rules.CONSUMABLES.has(item.kind) or (item.kind == "arrows" and f.arrows < Rules.MAX_ARROWS)) and int(item.owner) < 0 and f.heal_left <= 0.0 \
				and not f.left_behind.has(item.id) and not _left_to_mate(f, item.pos):
			take(f, item.id)


## Un bot laisse à son coéquipier humain les soins posés près de lui.
func _left_to_mate(f: Fighter, at: Vector3) -> bool:
	return team_size > 1 and not f.human and fighters.any(func(m: Fighter) -> bool:
		return m != f and m.human and m.alive and Fighter.allied(f, m) \
				and Vector2(at.x - m.pos.x, at.z - m.pos.z).length() < Rules.GATHER_LEAVE)


func take(f: Fighter, id: int) -> void:
	var item: Dictionary
	if id == Rules.PICK_NEAREST:
		item = Rules.nearest_pickup(f.pos, loot_near(f.pos, Rules.PICKUP_RANGE),
				f.armor, f.supplies, f.arrows, f.shield, f.boots)
	elif loot.has(id) and Rules.in_reach(f.pos, loot[id].pos):
		item = loot[id]
	if item.is_empty() or not Rules.wants(item, f.armor, f.supplies, f.arrows, f.shield, f.boots):
		return
	events.append({"t": "picked", "id": f.id, "loot": item.id})
	if item.owner >= 0:
		population.theft(f)
	match item.kind:
		"weapon":
			remove_loot(item.id)
			f.arrows = mini(f.arrows + item.amount, Rules.MAX_ARROWS)
			var slot := f.active_slot
			if f.weapons[slot] != "":
				if f.weapons[1 - slot] == "":
					slot = 1 - slot
				else:
					_drop(f.pos, "weapon", f.weapons[slot], 0)
			f.weapons[slot] = item.item
		"armor":
			remove_loot(item.id)
			if f.armor > 0:
				_drop(f.pos, "armor", "", f.armor)
			f.armor = item.amount
		"shield":
			remove_loot(item.id)
			if f.shield > 0:
				_drop(f.pos, "shield", "", f.shield)
			f.shield = item.amount
		"boots":
			remove_loot(item.id)
			if f.boots > 0:
				_drop(f.pos, "boots", "", f.boots)
			f.boots = item.amount
		"soul":
			f.souls += item.amount
			remove_loot(item.id)
		"arrows":
			var taken := mini(item.amount, Rules.MAX_ARROWS - f.arrows)
			f.arrows += taken
			_take(item, taken)
		_: # objet du sac
			# Sac plein : un soin moins bon est lâché pour chaque meilleur pris.
			var taken := 0
			var swapped := {}
			while taken < int(item.amount):
				var more := mini(int(item.amount) - taken, Rules.bag_room(f.supplies, item.kind))
				if more > 0:
					f.supplies[item.kind] = int(f.supplies.get(item.kind, 0)) + more
					taken += more
					continue
				var out := Rules.swap_out(f.supplies, item.kind)
				if out == "":
					break
				f.supplies[out] -= 1
				swapped[out] = int(swapped.get(out, 0)) + 1
				if f.supplies[out] <= 0 and f.heal_item == out:
					f.heal_left = 0.0
			_take(item, taken)
			for kind: String in swapped:
				f.left_behind[_drop(f.pos, kind, "", swapped[kind])] = true


## Retire d'un tas ce qui a été pris.
func _take(item: Dictionary, taken: int) -> void:
	item.amount -= taken
	if item.amount <= 0:
		remove_loot(item.id)


# --- Recherche --------------------------------------------------------------

## Caché : dans un buisson (ou, accroupi, dans les hautes herbes), presque immobile,
## sans coup récent donné ni reçu. Accroupi, la marche est déjà bornée par le serveur :
## sa vitesse mesurée, hachée par le réseau, n'est pas rejugée.
func is_hidden(f: Fighter) -> bool:
	if f.tune >= 0: # on ne se cache pas en faisant de la musique
		return false
	return (f.crouched or f.speed <= Rules.HIDE_SPEED) and f.roll_left <= 0.0 and not f.seated() \
			and time - f.last_hurt_time >= Rules.HIDE_AGAIN \
			and time - _struck_at.get(f.id, -1000.0) >= Rules.HIDE_AGAIN \
			and ground.in_cover(f.pos, f.crouched)


## Passe-t-il inaperçu depuis ces yeux ? Caché, ou derrière des cultures.
func unseen_from(eye: Vector3, f: Fighter) -> bool:
	return is_hidden(f) or ground.crops_between(eye,
			f.pos + Vector3.UP * (Rules.SHOT_HEIGHT + f.lift))


## Part de la portée de vue qui vaut contre lui : accroupi, on se remarque moins.
func sight_factor(f: Fighter) -> float:
	return Rules.CROUCH_SIGHT if f.crouched else 1.0


## Vivants à moins de radius (distance horizontale). Cinquante combattants :
## les parcourir tous coûte moins qu'entretenir une grille.
func fighters_near(pos: Vector3, radius: float) -> Array[Fighter]:
	var found: Array[Fighter] = []
	var most := radius * radius
	if not _still.is_empty():
		# Personne ne bouge : les places relevées écartent d'abord les plus loin.
		var here := Vector2(pos.x, pos.z)
		var loose := most * 1.001 + 0.01
		for k in _still_at.size():
			if _still_at[k].distance_squared_to(here) > loose:
				continue
			var f := _still[k]
			var dx := f.pos.x - pos.x
			var dz := f.pos.z - pos.z
			if dx * dx + dz * dz <= most:
				found.append(f)
		return found
	for f in fighters:
		if not f.alive:
			continue
		var at := f.pos
		var dx := at.x - pos.x
		var dz := at.z - pos.z
		if dx * dx + dz * dz <= most:
			found.append(f)
	return found


## Pendant que les bots et les bêtes réfléchissent, personne ne bouge ni ne meurt : les
## places sont relevées une fois pour toutes leurs recherches. step() les oublie.
func hold_still() -> void:
	_still.clear()
	_still_at.clear()
	for f in fighters:
		if f.alive:
			_still.append(f)
			_still_at.append(Vector2(f.pos.x, f.pos.z))


func loot_near(pos: Vector3, radius: float) -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	for cx in range(floori((pos.x - radius) / LOOT_HASH), floori((pos.x + radius) / LOOT_HASH) + 1):
		for cz in range(floori((pos.z - radius) / LOOT_HASH), floori((pos.z + radius) / LOOT_HASH) + 1):
			var list: Variant = _loot_cells.get(Vector2i(cx, cz))
			if list == null:
				continue
			for id: int in list:
				var item: Dictionary = loot[id]
				var p: Vector3 = item.pos
				if (p.x - pos.x) * (p.x - pos.x) + (p.z - pos.z) * (p.z - pos.z) <= radius * radius:
					found.append(item)
	return found


func drop_human(id: int) -> void:
	if id < 1 or id > fighters.size() or not fighters[id - 1].human:
		return
	var f := fighters[id - 1]
	f.human = false
	f.intent = Fighter.Intent.new()
	_budget.erase(id)
	_turn.erase(id)
	_footing.erase(id)
	_grace.erase(id)
