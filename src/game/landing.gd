extends RefCounted
## La phase d'avant la partie, jugée par l'hôte seul : chacun choisit sa plage, puis la
## barque approche, puis la partie commence. La simulation n'avance pas pendant ce temps.

const MatchSim := preload("res://src/game/match_sim.gd")
const Fighter := preload("res://src/game/fighter.gd")
const Data := preload("res://src/game/landing_rules.gd")
const Beaches := preload("res://src/game/beaches.gd")
const Departures := preload("res://src/game/departures.gd")

enum Phase { CHOOSE, SAIL, DONE }
const PHASE_NAMES: Array[String] = ["choose", "sail", "done"]

var phase := Phase.CHOOSE
var left := Data.CHOICE_SECONDS
var choices := {}  ## numéro de combattant -> plage visée
var kits := {}     ## numéro d'un joueur -> départ choisi (departures.gd)
var changed := true ## à annoncer sans attendre
## Vrai sur le serveur de recherche : rien ne doit distinguer un bot d'un joueur. Chaque bot
## se décide à son moment, suit son joueur avec un délai et une seule fois, et la barque
## met toujours le même temps.
var masked := false

var _sim: MatchSim
var _rng := RandomNumberGenerator.new()
var _elapsed := 0.0
var _bot_at := {}   ## équipe -> instant où ses bots se décident, faute de joueur
var _skipped := {}  ## numéro -> true : ne veut pas voir la barque
var _due := {}      ## « masked » : numéro d'un bot -> instant où il choisit
var _led := {}      ## « masked » : équipe -> true : ses bots savent qu'un joueur a choisi


func start(sim: MatchSim) -> void:
	_sim = sim
	_rng.seed = sim.seed_for("plages")
	phase = Phase.CHOOSE
	left = Data.CHOICE_SECONDS
	_elapsed = 0.0
	choices.clear()
	kits.clear()
	_skipped.clear()
	_bot_at.clear()
	changed = true
	_due.clear()
	_led.clear()
	if masked:
		for f in sim.fighters:
			if not f.human:
				_due[f.id] = _rng.randf_range(Data.BOT_FIRST, Data.BOT_LAST)
		return
	for team in _teams():
		_bot_at[team] = _rng.randf_range(Data.BOT_FIRST, Data.BOT_LAST)


func active() -> bool:
	return phase != Phase.DONE


## Un joueur vise une plage ; il peut changer tant que le choix est ouvert.
func choose(id: int, beach: Variant) -> bool:
	if phase != Phase.CHOOSE or typeof(beach) != TYPE_INT \
			or beach < 0 or beach >= Data.BEACHES.size() \
			or id < 1 or id > _sim.fighters.size() or not _sim.fighters[id - 1].human:
		return false
	choices[id] = beach
	var team: int = _sim.fighters[id - 1].team
	if masked:
		_call_bots(team)
	else:
		_follow(team, beach)
	changed = true
	return true


## Un joueur dit avec quoi il veut commencer. Le déblocage est gardé chez lui : on ne
## vérifie ici que l'existence du départ.
func equip(id: int, kit: Variant) -> bool:
	if phase != Phase.CHOOSE or not Departures.valid(kit) \
			or id < 1 or id > _sim.fighters.size() or not _sim.fighters[id - 1].human:
		return false
	kits[id] = kit
	return true


## Passer la barque : elle s'arrête quand tous les joueurs l'ont passée.
func skip(id: int) -> bool:
	if masked or phase != Phase.SAIL or id < 1 or id > _sim.fighters.size():
		return false
	_skipped[id] = true
	return true


## Fait avancer la phase ; vrai au moment où les équipes viennent d'être posées à terre.
func step(dt: float) -> bool:
	if phase == Phase.DONE:
		return false
	_elapsed += dt
	left = maxf(left - dt, 0.0)
	if left < 0.001: # les restes de calcul ne font pas un tic de plus
		left = 0.0
	if phase == Phase.SAIL:
		if left <= 0.0 or (not masked and _sim.fighters.all(func(f: Fighter) -> bool:
				return not f.human or _skipped.has(f.id))):
			phase = Phase.DONE
			left = 0.0
			changed = true
		return false
	for id: int in _due.keys():
		if _elapsed >= _due[id]:
			_due.erase(id)
			var f := _sim.fighters[id - 1]
			var picked := _team_choice(f.team)
			choices[id] = picked if picked >= 0 else _bot_pick()
			changed = true
	for team: int in _bot_at.keys():
		if _elapsed >= _bot_at[team] and not _has_human(team):
			_bot_at.erase(team)
			_follow(team, _bot_pick())
			changed = true
	if left > Data.ALL_CHOSEN_SECONDS and choices.size() == _sim.fighters.size():
		left = Data.ALL_CHOSEN_SECONDS
		changed = true
	if left > 0.0:
		return false
	_land()
	phase = Phase.SAIL
	left = Data.SAIL_SECONDS
	changed = true
	return true


## Combien de combattants visent chaque plage.
func counts() -> PackedInt32Array:
	var out := PackedInt32Array()
	out.resize(Data.BEACHES.size())
	for beach: int in choices.values():
		out[beach] += 1
	return out


## Ce que ce joueur a le droit d'en savoir : les totaux, et les choix de son équipe.
func message(id: int) -> Dictionary:
	var f := _sim.fighters[id - 1]
	var allies := {}
	for mate in _sim.members(f.team):
		if mate != f and choices.has(mate.id):
			allies[mate.id] = choices[mate.id]
	return {"k": "landing", "phase": PHASE_NAMES[phase], "left": left,
			"mine": choices.get(id, -1), "counts": counts(), "allies": allies,
			"spot": f.pos if phase != Phase.CHOOSE else Vector3.ZERO,
			"skipped": _skipped.has(id), "fixed": masked}


func _teams() -> Array:
	return range((_sim.fighters.size() - 1) / _sim.team_size + 1)


func _has_human(team: int) -> bool:
	return _sim.members(team).any(func(f: Fighter) -> bool: return f.human)


## Le premier choix d'un joueur de l'équipe : chaque allié bot le rejoindra plus tard.
func _call_bots(team: int) -> void:
	if _led.has(team):
		return
	_led[team] = true
	for f in _sim.members(team):
		if not f.human:
			_due[f.id] = _elapsed + _rng.randf_range(Data.FOLLOW_DELAY.x, Data.FOLLOW_DELAY.y)


## La plage du premier joueur de l'équipe qui a choisi, sinon d'un coéquipier ; -1 : aucune.
func _team_choice(team: int) -> int:
	var out := -1
	for f in _sim.members(team):
		if choices.has(f.id):
			if f.human:
				return choices[f.id]
			if out < 0:
				out = choices[f.id]
	return out


## Les alliés bots suivent : le choix du premier joueur qui en a fait un, sinon « beach ».
func _follow(team: int, beach: int) -> void:
	var picked := beach
	for f in _sim.members(team):
		if f.human and choices.has(f.id):
			picked = choices[f.id]
			break
	for f in _sim.members(team):
		if not f.human:
			choices[f.id] = picked


func _bot_pick() -> int:
	var roll := _rng.randf()
	var crowd: float = Data.TEMPERS[-1].crowd
	for temper in Data.TEMPERS:
		roll -= temper.weight
		if roll < 0.0:
			crowd = temper.crowd
			break
	var weights := PackedFloat32Array()
	for count in counts():
		weights.append(pow(1.0 + count, crowd))
	return _rng.rand_weighted(weights)


## Sans choix : au hasard. L'équipe suit la majorité de ses joueurs (égalité : au sort),
## ou le choix de ses bots si elle n'a pas de joueur.
func _land() -> void:
	for f in _sim.fighters:
		if f.human and not choices.has(f.id):
			choices[f.id] = _rng.randi_range(0, Data.BEACHES.size() - 1)
	var wanted := {}
	for team: int in _teams():
		if not _has_human(team) and not _sim.members(team).any(
				func(f: Fighter) -> bool: return choices.has(f.id)):
			_follow(team, _bot_pick())
		var votes := {}
		var humans := _has_human(team)
		for f in _sim.members(team):
			if f.human == humans and choices.has(f.id):
				votes[choices[f.id]] = int(votes.get(choices[f.id], 0)) + 1
		var top: int = votes.values().max()
		var tied := votes.keys().filter(func(b: int) -> bool: return votes[b] == top)
		wanted[team] = tied[_rng.randi_range(0, tied.size() - 1)]
		for f in _sim.members(team):
			# « masked » : un choix déjà affiché ne saute pas au débarquement.
			if not f.human and not (masked and choices.has(f.id)):
				choices[f.id] = wanted[team]
	_sim.land(Beaches.assign(_sim.data, wanted, _rng, _teams().filter(_has_human)), kits)
