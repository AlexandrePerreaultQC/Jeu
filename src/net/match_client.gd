extends RefCounted
## Ce que ce joueur sait de la partie, hors ligne comme en réseau.

const IslandPrint := preload("res://src/world/island_print.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Rules := preload("res://src/game/rules.gd")
const Techniques := preload("res://src/game/techniques.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Tracks := preload("res://src/game/tracks.gd")
const Language := preload("res://src/text/language.gd")
const Names := preload("res://src/net/names.gd")
const BowGuess := preload("res://src/net/bow_guess.gd")
const SnapshotPace := preload("res://src/net/snapshot_pace.gd")

const TRACKS_KEPT := 1500 ## au plus, les plus récentes

signal charge_cancelled(id: int) ## un coup chargé abandonné
signal fighter_attacked(id: int, weapon: String)
signal fighter_hurt(id: int, by: int, amount: float)
signal headshot(id: int, by: int) ## suit fighter_hurt quand le coup a touché la tête
signal technique(id: int, by: int, key: String) ## coup de technique (techniques.gd)
signal fighter_died(id: int, by: int, cause: String, rank: int)
signal arrow_fired(arrow: int, by: int, from: Vector3, dir: Vector3, speed: float, weapon: String)
## Ma flèche part, montrée avant la réponse du serveur ; son arrow_fired suivra, « foreseen ».
signal bow_loosed(weapon: String, power: float, aim: Vector3)
signal arrow_ended(arrow: int, pos: Vector3)
signal item_picked(id: int, loot_id: int)
signal chest_opened(id: int, chest: int)
signal gates_opened
signal match_over(winner_id: int)
signal position_fixed(pos: Vector3)
signal fighter_blocked(id: int, by: int, parry: bool, broken: bool)
signal fighter_rolled(id: int, dir: Vector3)
signal fighter_dashed(id: int, dir: Vector3)
signal power_gained(id: int, power: String)
signal power_used(id: int, power: String)
signal altar_woken(id: int, altar: int)
signal fireball_fired(shot: int, from: Vector3, dir: Vector3)
signal fireball_ended(shot: int, pos: Vector3)
signal too_tired
signal heal_interrupted
signal heal_refused(why: String) ## « full », « empty », « healing » ou « busy »
signal creature_slain(id: int, by: int, kind: String)
signal boss_beaten(kind: String) ## mon équipe a abattu ce boss (succès)
signal boss_warded ## mon coup, porté de hors du repaire, a à peine porté
signal boss_yielded ## la garnison quitte la salle du trône devant la brume
signal boss_warned(id: int, move: String, zones: Array, seconds: float) ## une attaque s'annonce
signal boss_rested(id: int, seconds: float, spent: bool) ## un boss reprend son souffle
signal boss_din(id: int, pos: Vector3, kind: String) ## fracas d'un combat, parfois lointain
signal bell_rung(pos: Vector3) ## la cloche d'un village sonne
signal traded ## un échange est conclu
signal crime_seen(crime: String) ## « theft » ou « assault » : on devient recherché
signal forgiven ## les gardes ont oublié
signal pinged(by: int, pos: Vector3) ## un repère vient d'être posé par mon équipe
signal crown_passed(id: int, from: int) ## « id » vaut 0 si la couronne disparaît
signal convoy_news(state: String) ## « start », « arrived », « lost » ou « looted »
signal convoy_attacked ## les gardes du convoi m'ont vu
signal meteor_called(pos: Vector3, seconds: float, hunter: int) ## la météorite apparaît dans le ciel
signal meteor_hit(pos: Vector3)
signal fighter_left(id: int, name: String) ## un joueur est parti, un bot le remplace
signal fighter_revived(id: int, by: int) ## revenu à l'église
signal ritual_started
## Le boss caché (game/dragon_quest.gd) : « echo » {k, ok, n}, « echo_wake », « dragon_gate »,
## « egg » {n}, « dragon_cry », « dragon_roar » ; toujours avec « pos ».
signal dragon_news(what: String, info: Dictionary)
signal ritual_broken(why: String) ## « hit », « moved » ou « closed »

var data: IslandData
var my_id := 0
var my_elo := 0              ## cote annoncée au serveur ; 0 : aucune
var my_look := "" ## mon apparence (Cosmetics.encode), annoncée à l'accueil
var looks := {}   ## id -> apparence de chaque combattant
var names := {}   ## id -> nom des joueurs humains (en réseau)
var time := 0.0
var alive := 50
var gates_open := false
var _island_print := PackedFloat64Array() ## l'île de l'hôte (island_print.gd)
var winner_id := 0
var winner_team := -1
var mode := Rules.DEFAULT_MODE ## clé de Rules.MODES, reçue à l'accueil
var teams := Rules.FIGHTERS    ## équipes encore debout
var mist := {"radius": 1000.0, "next_radius": 1000.0, "left": 180.0, "shrinking": false, "damage": 1.0}
## Moi : {hp, armor, weapons: Array, slot, arrows, bandages, supplies (sorte -> quantité),
## heal_left, heal_item, cooldown, kills, rank, alive,
## shield, stamina, winded, windup, recover, stagger, roll_left, guard, guard_lock, stowed_cooldown,
## draw (secondes d'arc bandé, -1 sinon), charge (secondes de charge, -1 sinon), hidden, crouched, wanted,
## wanted_left (secondes avant l'oubli),
## mount (sorte de sa monture, "" à pied), mount_hp,
## mount_near (sorte de celle qu'on peut monter, "" sinon),
## chest_near ({} sans coffre à portée, sinon {owned : l'ouvrir est un vol}),
## trade ({} loin d'un marchand, sinon {id, kind, deals}, voir trading.gd)}
var me := {"hp": 100.0, "armor": 0, "boots": 0, "weapons": ["", ""], "slot": 0, "arrows": 0, "bandages": 0,
		"supplies": {}, "heal_left": 0.0, "heal_item": "", "cooldown": 0.0, "draw": -1.0, "charge": -1.0, "kills": 0,
		"power": "", "glide": false, "power_cd": 0.0, "sprint_left": 0.0, "cast_left": 0.0, "channel": -1.0,
		"altar_near": -1, "altars": 0, "rank": 0, "alive": true,
		"shield": 0, "stamina": 100.0, "winded": false, "windup": 0.0, "recover": 0.0, "stagger": 0.0,
		"roll_left": 0.0, "guard": false, "guard_lock": false, "stowed_cooldown": 0.0,
		"hidden": false, "crouched": false, "wanted": false, "wanted_left": 0.0, "mount": "", "mount_hp": 0.0,
		"mount_near": "", "chest_near": {}, "trade": {},
		"souls": 0, "church": "", "ritual": -1.0}
## Vivants proches, sauf moi : id -> {id, pos, heading, speed, weapon, armor, human,
## shield, guard, stagger, draw, crouch, stowed (arme rangée, "" sinon), mount}
var fighters := {}
## Mort : le combattant que le serveur me fait regarder, {} sinon :
## {id, pos, hp, weapon, armor, kills, ally}
var watch := {}
## Mes statistiques (stats.gd), reçues à ma mort puis à la fin ; {} avant.
var stats := {}
var feats := {} ## mes compteurs pour les défis, reçus avec eux
## Coéquipiers, même lointains ou morts : id -> {id, pos, heading, alive, hp, armor,
## shield, weapons, slot}
var allies := {}
## Animaux et habitants proches : id -> {id, kind, pos, heading, speed, weapon, armor,
## shield, guard, stagger, rider (numéro du cavalier, 0 sinon)}, et au besoin sleep (couché)
## ou crouch (à l'abri)
var creatures := {}
var dragon := {}       ## DragonQuest.mark : {s (état), lit, egg, order (près de la stèle), c (le dragon)}
## Coffres ouverts proches : numéro -> true (chests.gd).
var open_chests := {}
## Coffres de plage proches : {id, pos, open}.
var beach_chests: Array = []
## Avant la partie (landing.gd) : {phase : « choose » ou « sail », left, mine (-1 : pas
## encore), counts, allies : id -> plage, spot, skipped,
## fixed : traversée qu'on ne passe pas} ; {} en partie.
var landing := {}
## Traces reçues et pas encore effacées : {kind, pos, way, born (usure)} (tracks.gd).
var tracks: Array[Dictionary] = []
var wear := 0.0 ## usure actuelle : l'âge d'une trace est wear - born
var convoy := {} ## le convoi en route : {pos, to}, {} sinon
var convoy_from := Vector3.INF ## là où on l'a d'abord su en route : son départ, pour qui était là ; INF avant
var meteor := {} ## la météorite (game/meteor.gd, mark) : {pos, left, fall, radius}, {} sinon
var crowns: Array = [] ## autres porteurs de couronne à portée de repère : {id, pos}
var pings: Array = []  ## repères de mon équipe : {by, pos, at}
var _pinged := {}      ## numéro -> instant du dernier repère annoncé
var rituals: Array = [] ## résurrections en cours assez proches : {pos, left}
## Objets proches : id -> {id, kind, item, amount, pos, owner (village volé, -1 sinon)}
var loot := {}

## Numéro de l'île et de la partie, reçus à l'accueil.
var island_seed := 0
var settings := MatchSettings.defaults() ## ceux de l'hôte : l'île en dépend
var fighter_count := Rules.FIGHTERS      ## combattants de la partie, bots compris
var match_seed := 0
## Dernière position imposée par le serveur (null tant qu'aucune n'est arrivée).
var fix_pos: Variant = null
## Retard d'affichage des autres combattants, en secondes (réduit hors ligne).
var view_delay := 0.15
## Règle view_delay sur la ligne et date les instantanés (« late » de chaque combattant ou
## créature) ; null hors ligne, où tout arrive à l'heure.
var pace := SnapshotPace.new(view_delay)

## Pendant fighter_attacked et arrow_fired : ce tir est déjà montré (bow_loosed).
var foreseen := false

const SEND_EVERY := 0.05

var _link: RefCounted
var _hops := 0 ## grands sauts faits
var _way := -1 ## direction du dernier (degrés, -1 : sur place)
var _rolls := 0 ## roulades faites
var _roll_way := 0 ## direction de la dernière (degrés)
var _move := {}
var _bow := BowGuess.new()
var _held := false     ## attaque tenue selon le dernier send_move
var _aim := Vector3.FORWARD
var _told := false     ## attaque selon le dernier envoi
var _again := false    ## clic ou relâchement tout juste envoyé : répété, au cas où il se perdrait
var _attacked := false ## un clic plus court qu'un envoi ne doit pas se perdre
var _since := SEND_EVERY
var _kinds := {}       ## numéro -> sorte des créatures déjà rencontrées
var _gone := {}        ## morts : un instantané en retard ne les ramène pas


func setup(link: RefCounted, island: IslandData) -> void:
	_link = link
	data = island


## À appeler à chaque image physique : envoie les intentions, lit les messages.
func update(delta: float) -> void:
	if _link == null:
		return
	if pace != null:
		pace.advance(delta)
		view_delay = pace.delay
	_since = minf(_since + delta, SEND_EVERY * 2.0)
	if not _move.is_empty():
		_send_move()
	for msg: Dictionary in _link.poll():
		_read(msg)
	var weapon: String = me.weapons[me.slot]
	var power := _bow.step(delta, me, _held, time)
	me["draw_seen"] = _bow.draw
	if power >= 0.0:
		bow_loosed.emit(weapon, power, _aim)


## À intervalles réguliers ; tout de suite quand l'attaque est pressée ou relâchée, pour que le
## serveur mesure la même durée que le joueur.
func _send_move() -> void:
	_move.attack = _move.attack or (_attacked and not _told)
	var turned: bool = _move.attack != _told
	if turned:
		_since = SEND_EVERY
	elif _since < SEND_EVERY - 0.001 and not _again:
		return
	_since = maxf(_since - SEND_EVERY, 0.0)
	_again = turned
	_told = _move.attack
	_attacked = false
	_link.send(_move)
	_move = {}


func send_move(dir: Vector3, run: bool, aim: Vector3, attack: bool, pos: Vector3,
		block := false, crouch := false, glide := false) -> void:
	_attacked = _attacked or attack
	_held = attack
	_aim = aim
	_move = {"k": "move", "dir": dir, "run": run, "aim": aim, "attack": attack, "pos": pos,
			"block": block, "crouch": crouch, "hop": _hops, "way": _way,
			"rolls": _rolls, "roll_way": _roll_way, "glide": glide}


## « jump » part avec les positions (match_server.gd) ; « roll » aussi, et seule comme les
## autres : la première arrivée compte. Autres actions : « pickup », « slot », « heal », « roll », « swap », « drop », « mount » ou « trade ».
func send_action(action: String, value: int) -> void:
	if action == "jump":
		_hops += 1
		_way = value
		return
	if action == "roll":
		_rolls += 1
		_roll_way = value
	if _link != null:
		var msg := {"k": "act", "a": action, "v": value}
		if action == "roll":
			msg["n"] = _rolls
		if action == "trade": # l'échange lu à l'écran, pas celui d'un autre marchand
			msg["to"] = me.trade.get("id", 0)
		_link.send(msg)


## Pose un repère pour l'équipe ; l'hôte le valide.
func send_ping(pos: Vector3) -> void:
	if _link != null:
		_link.send({"k": "ping", "pos": pos})


## Avant la partie : viser cette plage, puis passer la barque ; l'hôte valide.
func send_beach(beach: int) -> void:
	if _link != null:
		_link.send({"k": "beach", "v": beach})


## Le départ que je veux dans mon coffre (departures.gd), pendant le choix de la plage.
func send_kit(kit: String) -> void:
	if _link != null:
		_link.send({"k": "kit", "v": kit})


func send_skip() -> void:
	if _link != null:
		_link.send({"k": "skip"})


## Mort : 0 regarder la partie, 1 combattant suivant, -1 précédent (spectate.gd).
func request_watch(step: int) -> void:
	if _link != null:
		_link.send({"k": "watch", "v": step})


## Mon île (data) est-elle celle de l'hôte ? Vrai aussi sans île ou sans empreinte reçue.
func island_matches() -> bool:
	return data == null or _island_print.is_empty() \
			or IslandPrint.same(_island_print, IslandPrint.of(data))


func _read(msg: Dictionary) -> void:
	match msg.get("k"):
		"welcome":
			my_id = msg.id
			island_seed = msg.seed
			# Données de l'hôte : types et bornes revérifiés ici.
			settings = MatchSettings.clean(msg.get("rules"))
			var count: Variant = msg.get("fighters")
			fighter_count = clampi(count, 2, Rules.FIGHTERS) if typeof(count) == TYPE_INT \
					else Rules.FIGHTERS
			teams = fighter_count
			match_seed = msg.match_seed
			var island: Variant = msg.get("island")
			_island_print = island if island is PackedFloat64Array else PackedFloat64Array()
			var wanted: Variant = msg.get("mode")
			mode = wanted if typeof(wanted) == TYPE_STRING and Rules.MODES.has(wanted) \
					else Rules.DEFAULT_MODE
			if my_look != "" and _link != null:
				var hello := {"k": "look", "v": my_look}
				if my_elo > 0:
					hello["elo"] = my_elo
				_link.send(hello)
		"looks":
			looks.merge(msg.all, true)
		"names":
			for id: Variant in msg.all:
				names[id] = Names.shown(msg.all[id])
		"left":
			names.erase(msg.id)
			fighter_left.emit(msg.id, Names.shown(msg.name))
		"fix":
			fix_pos = msg.pos
			_move = {} # la position en attente est périmée
			position_fixed.emit(msg.pos)
		"snap":
			_read_snapshot(msg)
		"landing":
			landing = {} if msg.phase == "done" else msg
		"tracks":
			_read_tracks(msg)
		"event":
			_read_event(msg.e)


func _read_snapshot(msg: Dictionary) -> void:
	if msg.time < time:
		return # arrivé dans le désordre
	time = msg.time
	var late := 0.0
	if pace != null and time > 0.0:
		pace.arrived(time)
		late = pace.late
	alive = msg.alive
	teams = msg.get("teams", msg.alive)
	mist = msg.mist
	me = msg.me
	watch = msg.get("watch", {})
	fighters.clear()
	for info: Dictionary in msg.fighters:
		if not _gone.has(info.id):
			if late > 0.0:
				info["late"] = late
			fighters[info.id] = info
	allies.clear()
	for info: Dictionary in msg.get("allies", []):
		allies[info.id] = info
	creatures.clear()
	for info: Dictionary in msg.get("creatures", []):
		_kinds[info.id] = info.kind
		if not _gone.has(info.id):
			if late > 0.0:
				info["late"] = late
			creatures[info.id] = info
	# Le dragon se voit de toute l'île : il s'ajoute aux créatures proches.
	dragon = msg.get("dragon", {})
	var beast: Dictionary = dragon.get("c", {})
	if not beast.is_empty() and not _gone.has(beast.id):
		_kinds[beast.id] = beast.kind
		creatures[beast.id] = beast
	open_chests.clear()
	for id: int in msg.get("chests", PackedInt32Array()):
		open_chests[id] = true
	beach_chests = msg.get("beach", [])
	loot.clear()
	for item: Dictionary in msg.loot:
		loot[item.id] = item
	crowns = msg.get("crowns", [])
	rituals = msg.get("rituals", [])
	pings = msg.get("pings", [])
	for mark: Dictionary in pings:
		if _pinged.get(mark.by, -1.0) != mark.at:
			_pinged[mark.by] = mark.at
			pinged.emit(mark.by, mark.pos)
	var under_way: Dictionary = msg.get("convoy", {})
	if convoy.is_empty() and not under_way.is_empty():
		convoy_from = under_way.pos
	convoy = under_way
	meteor = msg.get("meteor", {})
	wear = msg.get("wear", wear)
	tracks = tracks.filter(func(t: Dictionary) -> bool: return wear - t.born < Tracks.KINDS[t.kind].life)
	if msg.gates:
		_open_gates()


func _read_tracks(msg: Dictionary) -> void:
	var names: Array = Tracks.KINDS.keys()
	for k: int in msg.at.size():
		tracks.append({"kind": names[msg.kind[k]], "pos": msg.at[k], "way": msg.way[k],
				"born": msg.born[k]})
	if tracks.size() > TRACKS_KEPT:
		tracks = tracks.slice(tracks.size() - TRACKS_KEPT)


## Pieds de tous les corps visibles, sauf moi, ma monture et mes alliés (on les traverse,
## coups et flèches compris) : combattants, animaux et habitants.
func bodies() -> PackedVector3Array:
	var found := PackedVector3Array()
	for group: Dictionary in [fighters, creatures]:
		for info: Dictionary in group.values():
			var owner: int = info.get("rider", 0)
			if (owner != my_id or my_id == 0) and not is_ally(owner) and not is_ally(info.id):
				found.append(info.pos)
	return found


## Ce numéro est-il celui d'un coéquipier ?
func is_ally(id: int) -> bool:
	var size: int = Rules.MODES[mode].team_size
	return my_id > 0 and id > 0 and id != my_id and id <= fighter_count \
			and Rules.team_of(id, size) == Rules.team_of(my_id, size)


## Mon équipe a-t-elle gagné ?
func won() -> bool:
	return winner_id != 0 and (winner_id == my_id or is_ally(winner_id))


## « Alix » pour un joueur, sinon « combattant 7 ».
func title(id: int) -> String:
	return names[id] if names.has(id) else Language.t("combattant %d") % id


## « Un loup », ou "" si ce numéro est celui d'un combattant.
func creature_title(id: int) -> String:
	return Catalog.title(_kinds[id]) if _kinds.has(id) else ""


func _open_gates() -> void:
	if not gates_open:
		gates_open = true
		gates_opened.emit()


func _read_event(e: Dictionary) -> void:
	stats = e.get("stats", stats)
	feats = e.get("feats", feats)
	match e.t:
		"attack":
			foreseen = e.id == my_id and Rules.can_draw(e.weapon) and _bow.answered(false)
			fighter_attacked.emit(e.id, e.weapon)
			foreseen = false
		"charge_cancel":
			charge_cancelled.emit(e.id)
		"blocked":
			fighter_blocked.emit(e.id, e.by, e.parry, e.broken)
		"roll":
			if e.get("dash", false):
				fighter_dashed.emit(e.id, e.dir)
			else:
				fighter_rolled.emit(e.id, e.dir)
		"power_gain":
			power_gained.emit(e.id, e.power)
		"power_use":
			power_used.emit(e.id, e.power)
		"channel":
			altar_woken.emit(e.id, e.altar)
		"fireball":
			fireball_fired.emit(e.shot, e.pos, e.dir)
		"fireball_end":
			fireball_ended.emit(e.shot, e.pos)
		"tired":
			too_tired.emit()
		"interrupted":
			heal_interrupted.emit()
		"heal_refused":
			heal_refused.emit(e.why)
		"hurt":
			fighter_hurt.emit(e.id, e.by, e.amount)
			if e.get("head", false):
				headshot.emit(e.id, e.by)
			var tech := str(e.get("tech", ""))
			if Techniques.TECHNIQUES.has(tech):
				technique.emit(e.id, e.by, tech)
		"slain":
			_gone[e.id] = true
			_kinds[e.id] = e.kind
			creatures.erase(e.id)
			creature_slain.emit(e.id, e.by, e.kind)
		"boss_beaten":
			boss_beaten.emit(e.kind)
		"warded":
			boss_warded.emit()
		"yield":
			boss_yielded.emit()
		"warn":
			boss_warned.emit(e.id, e.move, e.zones, e.seconds)
		"rest":
			boss_rested.emit(e.id, e.seconds, e.spent)
		"din":
			_kinds[e.id] = e.kind
			boss_din.emit(e.id, e.pos, e.kind)
		"bell":
			bell_rung.emit(e.pos)
		"traded":
			traded.emit()
		"forgiven":
			forgiven.emit()
		"convoy":
			convoy_news.emit(e.state)
		"meteor":
			meteor_called.emit(e.pos, e.seconds, e.hunter)
		"meteor_impact":
			meteor_hit.emit(e.pos)
		"convoy_crime":
			convoy_attacked.emit()
		"crown":
			crown_passed.emit(e.id, e.from)
		"crime":
			crime_seen.emit(e.crime)
		"died":
			if e.has("by_kind"):
				_kinds[e.by] = e.by_kind
			_gone[e.id] = true
			fighters.erase(e.id)
			if e.id == my_id:
				me.alive = false
				me.hp = 0.0
				me.rank = e.rank
			fighter_died.emit(e.id, e.by, e.cause, e.rank)
		"arrow":
			foreseen = e.by == my_id and Rules.can_draw(e.weapon) and _bow.answered(true, e.get("at", 0.0))
			arrow_fired.emit(e.arrow, e.by, e.from, e.dir, e.speed, e.weapon)
			foreseen = false
		"arrow_end":
			arrow_ended.emit(e.arrow, e.pos)
		"picked":
			item_picked.emit(e.id, e.loot)
		"opened":
			chest_opened.emit(e.id, e.chest)
		"gates":
			_open_gates()
		"echo", "echo_wake", "dragon_gate", "egg", "dragon_cry", "dragon_roar":
			dragon_news.emit(e.t, e)
		"revived":
			_gone.erase(e.id)
			if e.id == my_id:
				me.alive = true
				me.rank = 0
			fighter_revived.emit(e.id, e.by)
		"ritual_begin":
			ritual_started.emit()
		"ritual_broken":
			ritual_broken.emit(e.why)
		"over":
			winner_id = e.winner
			winner_team = e.get("team", -1)
			if won():
				me.rank = 1
			match_over.emit(winner_id)
