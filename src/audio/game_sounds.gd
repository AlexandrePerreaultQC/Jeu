extends Node
## Les bruits de la partie, côté écoute seulement : les signaux du client et l'état de ce
## qu'il voit. Ce que le client ne voit pas reste muet, et un combattant accroupi ou
## immobile ne s'entend pas plus qu'il ne se montre. Sans client (promenade) : mes pas.

const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Catalog := preload("res://src/audio/sound_catalog.gd")
const PowerRules := preload("res://src/powers/power_rules.gd")
const SoundPlayer := preload("res://src/audio/sound_player.gd")
const Surface := preload("res://src/audio/surface.gd")
const Rules := preload("res://src/game/rules.gd")
const Creatures := preload("res://src/creatures/creature_catalog.gd")

const HEAR := 80.0        ## au-delà, on ne suit même pas la foulée
const FORGET := 1.0       ## secondes avant d'oublier un disparu
const JUST_SEEN := 0.5    ## un mort est retiré de la vue avant que l'annonce n'arrive
const BODY_REACH := 1.2   ## une flèche finie si près d'un corps l'a touché

var _client: MatchClient
var _player: Node3D
var _sounds: SoundPlayer
var _surface: Surface
var _clock := 0.0
var _seen := {}    ## numéro -> {pos, weapon, kind, seen, phase, draw, fast, cried, roll}
var _weapons := {} ## numéro -> arme de son dernier coup
var _arrows := {}  ## flèches en vol dont on a entendu partir la corde
var _predicted := 0.0 ## ma roulade, entendue sans attendre le serveur
var _heal := 0.0
var _confirm := false ## un coup au corps au loin, à confirmer à la prochaine image
var _air := 0.0 ## secondes passées en l'air (saut, chute)
var _beat := 0.0 ## attente avant le prochain battement de cœur
var _hum := 0.0  ## attente avant le prochain appel d'un autel
var _prayers := {} ## numéro -> {altar, since, notes} : prières entendues, et leurs notes déjà sonnées
var altars: Array[Dictionary] = [] ## autels de l'île (altar_plan.gd), posés par sound_system
var _hp := 0.0
var _interrupted := false
var _live := true   ## la partie avance : sinon plus un pas, plus une bête
var _later: Array[Dictionary] = [] ## attaques annoncées : {at, sound, id}
var _voice := 0.0   ## heure où le dragon aura fini de crier
var _said := ""     ## ce qu'il crie
var _time := -1.0   ## heure du dernier instantané
var _stale := 0.0   ## secondes sans instantané nouveau


func setup(client: MatchClient, player: Node3D, sounds: SoundPlayer, surface: Surface) -> void:
	_client = client
	_player = player
	_sounds = sounds
	_surface = surface
	sounds.occluder = surface.walled
	if player.has_signal("action_requested"):
		player.connect("action_requested", _on_action)
	if client == null:
		return
	_heal = client.me.get("heal_left", 0.0)
	_hp = client.me.get("hp", 0.0)
	client.fighter_attacked.connect(_on_attacked)
	client.arrow_fired.connect(_on_arrow_fired)
	client.bow_loosed.connect(func(weapon: String, _power: float, _aim: Vector3) -> void:
		_shot(client.my_id, weapon))
	client.arrow_ended.connect(_on_arrow_ended)
	client.fighter_hurt.connect(_on_hurt)
	client.fighter_blocked.connect(_on_blocked)
	client.headshot.connect(_on_headshot)
	client.fighter_died.connect(_on_died)
	client.creature_slain.connect(_on_slain)
	client.fighter_rolled.connect(_on_rolled)
	client.too_tired.connect(_on_tired)
	client.fighter_dashed.connect(func(id: int, _dir: Vector3) -> void:
		if id != client.my_id:
			_emit(Catalog.EVENTS.dash, _source(id)))
	client.power_gained.connect(func(id: int, _key: String) -> void:
		_emit(Catalog.EVENTS.power_gain, _source(id)))
	client.power_used.connect(func(id: int, key: String) -> void:
		if key != "leap" or id != client.my_id: # le mien s'entend dès mon geste
			_emit(Catalog.EVENTS[key], _source(id)))
	client.altar_woken.connect(func(id: int, altar: int) -> void:
		if altar < altars.size():
			_prayers[id] = {"altar": altar, "since": 0.0, "notes": 0})
	client.fireball_fired.connect(func(_shot: int, from: Vector3, _dir: Vector3) -> void:
		_sounds.play(Catalog.EVENTS.throw, from))
	client.fireball_ended.connect(func(_shot: int, pos: Vector3) -> void:
		_sounds.play(Catalog.EVENTS.boom, pos))
	client.heal_interrupted.connect(_on_interrupted)
	client.item_picked.connect(_on_picked)
	client.chest_opened.connect(_on_chest)
	client.traded.connect(_on_traded)
	client.pinged.connect(func(_by: int, _pos: Vector3) -> void: _sounds.play_own(Catalog.EVENTS.ping))
	client.gates_opened.connect(_on_gates)
	client.crime_seen.connect(_on_crime)
	client.bell_rung.connect(func(pos: Vector3) -> void: _sounds.play(Catalog.EVENTS.bell, pos))
	client.boss_din.connect(func(_id: int, pos: Vector3, kind: String) -> void:
		_sounds.play(Catalog.BOSS_SOUNDS.get(kind, ""), pos))
	client.dragon_news.connect(_on_dragon_news)
	client.meteor_called.connect(func(pos: Vector3, _seconds: float, _hunter: int) -> void:
		_sounds.play("meteor_fall", pos))
	client.meteor_hit.connect(func(pos: Vector3) -> void:
		_sounds.play("meteor_impact", pos)
		_sounds.play("golem_roar", pos))
	client.boss_warned.connect(_on_warned)
	client.boss_rested.connect(_on_rested)


func _process(delta: float) -> void:
	# Différé : un coup à la tête, annoncé juste après la blessure, prend sa place.
	if _confirm:
		_confirm = false
		_sounds.play_own(Catalog.EVENTS.confirm)
	if not is_instance_valid(_player) or not _player.is_inside_tree():
		return
	_clock += delta
	_predicted = maxf(_predicted - delta, 0.0)
	if _client != null:
		_surface.ground.gates_open = _client.gates_open
	_watch_link(delta)
	_strikes()
	_me(delta)
	_call_altars(delta)
	_ring_stones(delta)
	if _client == null:
		return
	for id: int in _client.fighters:
		if id != _client.my_id:
			_follow(id, _client.fighters[id], "", delta)
	for id: int in _client.creatures:
		var info: Dictionary = _client.creatures[id]
		if info.get("rider", 0) == 0: # montée, on entend son cavalier
			_follow(id, info, info.kind, delta)
	for id: int in _seen.keys():
		if _clock - float(_seen[id].seen) > FORGET:
			_seen.erase(id)
			_weapons.erase(id)


## Les autels éveillés tout proches se font entendre.
func _call_altars(delta: float) -> void:
	_hum -= delta
	if _hum > 0.0 or _client == null or not _live:
		return
	_hum = Catalog.ALTAR.every
	var mask: int = _client.me.get("altars", 0)
	for k in altars.size():
		if mask & (1 << k) == 0: # trop loin, le lecteur le refuse
			_sounds.play(Catalog.EVENTS.altar, altars[k].pos)


## Pendant une prière, chaque pierre qui s'allume sonne à sa hauteur, du côté de l'autel.
## Interrompue, plus une note. L'annonce peut devancer de peu l'état du combattant.
func _ring_stones(delta: float) -> void:
	var notes: Array = Catalog.ALTAR.notes
	for id: int in _prayers.keys():
		var prayer: Dictionary = _prayers[id]
		var praying: bool = _live and (float(_client.me.get("channel", -1.0)) >= 0.0 if id == _client.my_id
				else _client.fighters.get(id, {}).get("channel", false))
		if prayer.notes >= notes.size() or (not praying and prayer.since > JUST_SEEN):
			_prayers.erase(id)
			continue
		if praying and prayer.since >= prayer.notes * float(PowerRules.ALTAR.channel) / notes.size():
			_sounds.play(Catalog.EVENTS.prayer, altars[prayer.altar].pos, 1.0, 1.0, notes[prayer.notes])
			prayer.notes += 1
		prayer.since += delta


# --- Ce qu'on voit bouger ------------------------------------------------------

## La partie finie, ou le serveur muet : le dernier instantané reste à l'écran, avec des
## vitesses figées qu'il ne faut plus entendre.
func _watch_link(delta: float) -> void:
	if _client == null:
		return
	if _client.time != _time:
		_time = _client.time
		_stale = 0.0
	else:
		_stale += delta
	_live = _client.winner_id == 0 and _stale < Catalog.STALE_SECONDS

func _state(id: int) -> Dictionary:
	if not _seen.has(id):
		_seen[id] = {"pos": Vector3.ZERO, "weapon": "fists", "kind": "", "seen": _clock,
				"phase": 0.5, "draw": false, "fast": true, "cried": -1000.0, "roll": 0.0,
				"crouch": false}
	return _seen[id]


## Un combattant (kind "") ou une bête ou un habitant visibles : pas, sabots, arc, fuite.
func _follow(id: int, info: Dictionary, kind: String, delta: float) -> void:
	var state := _state(id)
	var pos: Vector3 = info.pos
	var speed: float = info.get("speed", 0.0)
	state.pos = pos
	state.seen = _clock
	state.kind = kind
	state.weapon = info.get("weapon", state.weapon)
	state.crouch = info.get("crouch", false)
	state.roll = maxf(float(state.roll) - delta, 0.0)
	var draws: bool = info.get("draw", -1.0) >= 0.0
	if draws and not state.draw:
		_at(Catalog.EVENTS.draw, pos, state.crouch)
	state.draw = draws
	var animal := kind != "" and not Creatures.is_resident(kind)
	if not _live:
		state.phase = 0.5
		return
	if animal and not Creatures.KINDS[kind].get("boss", false):
		_watch_run(state, kind, pos, speed)
	if Catalog.WINGBEATS.has(kind):
		var aloft: bool = info.get("aloft", false)
		if aloft and not state.get("aloft", true):
			_shout(kind, "roar", pos)
		state.aloft = aloft
		if aloft:
			_flap(state, Catalog.WINGBEATS[kind], pos, delta)
	if pos.distance_squared_to(_sounds.listener) > HEAR * HEAR:
		return
	var mount: String = info.get("mount", "")
	if mount != "" or (animal and Creatures.KINDS[kind].has("ride")):
		_hooves(state, pos, speed, delta, false)
	elif not animal and state.roll <= 0.0:
		_steps(state, pos, speed, state.crouch, delta, false)


## Les grandes ailes : elles portent bien au-delà des pas.
func _flap(state: Dictionary, beat: Dictionary, pos: Vector3, delta: float) -> void:
	state.beat = float(state.get("beat", 0.0)) - delta
	if state.beat <= 0.0:
		state.beat = float(beat.every)
		_sounds.play(beat.sound, pos)


func _on_warned(id: int, move: String, _zones: Array, seconds: float) -> void:
	var found: Dictionary = Catalog.MOVE_SOUNDS.get(move, {})
	if not found.is_empty():
		_later.append({"at": _clock + maxf(seconds - float(found.lead), 0.0), "sound": found.sound, "id": id})
	var info: Dictionary = _client.creatures.get(id, {})
	if found.has("shout") and not info.is_empty():
		_shout(info.kind, found.shout, info.pos)


## Un dragon crie (DRAGON_VOICES), une chose à la fois : il ne rugit pas par-dessus ce qu'il est en train de dire, et un
## mot coupe son rugissement.
func _shout(kind: String, what: String, pos: Vector3) -> void:
	var sound: String = Catalog.DRAGON_VOICES.get(kind, {}).get(what, [""])[0]
	if sound == "" or (what == "roar" and _clock < _voice):
		return
	if _clock < _voice and _said != sound:
		_sounds.hush(_said)
	_said = sound
	_voice = _clock + float(Catalog.SOUNDS[sound].len)
	if float(Catalog.SOUNDS[sound].range) <= 0.0:
		_sounds.play_own(sound)
	else:
		_sounds.play(sound, pos)


## Un boss reprend son souffle : on l'entend haleter jusqu'au bout.
func _on_rested(id: int, seconds: float, _spent: bool) -> void:
	var at := 0.2
	while at < seconds:
		_later.append({"at": _clock + at, "sound": Catalog.PANT.sound, "id": id})
		at += float(Catalog.PANT.every)


## Le bruit d'une attaque part au moment où elle porte, si son auteur est toujours là.
func _strikes() -> void:
	for k in range(_later.size() - 1, -1, -1):
		var due := _later[k]
		if _clock < float(due.at):
			continue
		_later.remove_at(k)
		var info: Dictionary = _client.creatures.get(due.id, {}) if _client != null else {}
		if not info.is_empty():
			_sounds.play(due.sound, info.pos)


## Une bête qui se met à courir : elle charge ou elle détale.
func _watch_run(state: Dictionary, kind: String, pos: Vector3, speed: float) -> void:
	var fast := speed > Catalog.FLEE_SPEED
	if fast and not state.fast and _clock - float(state.cried) > Catalog.CRY_REST:
		var voices: Dictionary = Catalog.ANIMAL_SOUNDS.get(kind, {})
		var cry: String = voices.get("charge", voices.get("flee", ""))
		if cry != "" and _sounds.play(cry, pos):
			state.cried = _clock
	state.fast = fast


func _me(delta: float) -> void:
	var alive: bool = _client == null or _client.me.alive
	var state := _state(0 if _client == null else _client.my_id)
	var pos := _player.global_position
	state.pos = pos
	state.seen = _clock
	state.roll = maxf(float(state.roll) - delta, 0.0)
	if not alive:
		_heal = 0.0
		_air = 0.0
		return
	var crouch: bool = _player.get("crouching") == true
	state.crouch = crouch
	var velocity: Variant = _player.get("velocity")
	var speed := 0.0 if velocity == null else Vector2(velocity.x, velocity.z).length()
	var mount := "" if _client == null else str(_client.me.get("mount", ""))
	var grounded := true
	if _player.has_method("is_on_floor"):
		grounded = _player.call("is_on_floor") or _player.get("swimming") == true
	var walking: bool = _live and mount == "" and _player.get("flying") != true
	if walking and grounded and _air >= Catalog.LANDING.air and _player.get("swimming") != true:
		_mine(Catalog.EVENTS.land, crouch)
	_air = _air + delta if walking and not grounded else 0.0
	_beat = maxf(_beat - delta, 0.0)
	if _live and _client != null and _beat <= 0.0 and float(_client.me.get("hp", 0.0)) > 0.0 \
			and float(_client.me.get("hp", 0.0)) < Catalog.LOW_HEALTH.hp:
		_beat = Catalog.LOW_HEALTH.every
		_mine(Catalog.EVENTS.low_health, false)
	if _live and grounded and _player.get("flying") != true:
		if mount != "":
			_hooves(state, pos, speed, delta, true)
		elif state.roll <= 0.0:
			_steps(state, pos, speed, crouch, delta, true)
	if _client != null:
		_my_gestures(state, crouch)


## Arc que je bande et soin que je prends.
func _my_gestures(state: Dictionary, crouch: bool) -> void:
	var me: Dictionary = _client.me
	var draws: bool = me.get("draw_seen", me.get("draw", -1.0)) >= 0.0
	if draws and not state.draw:
		_mine(Catalog.EVENTS.draw, crouch)
	state.draw = draws
	var heal: float = me.get("heal_left", 0.0)
	var hp: float = me.get("hp", 0.0)
	if heal > 0.0 and _heal <= 0.0:
		_interrupted = false
		_mine(Catalog.EVENTS.heal, crouch)
	elif heal <= 0.0 and _heal > 0.0 and not _interrupted and hp > _hp:
		_mine(Catalog.EVENTS.heal_done, crouch)
	_heal = heal
	_hp = hp


func _steps(state: Dictionary, pos: Vector3, speed: float, crouch: bool, delta: float, mine: bool) -> void:
	var steps := Catalog.STEPS
	if speed < steps.min_speed:
		state.phase = 0.5
		return
	state.phase += delta * (float(steps.base) + float(steps.per_speed) * speed) / PI
	if state.phase < 1.0:
		return
	state.phase = fposmod(state.phase, 1.0)
	var pace: Dictionary = steps.crouch if crouch else steps.run if speed >= steps.run_speed else steps.walk
	var name: String = Catalog.STEP_SURFACES[_surface.at(pos)]
	if mine:
		_sounds.play_own(name, pace.gain)
	else:
		_sounds.play(name, pos, pace.gain, pace.reach)


func _hooves(state: Dictionary, pos: Vector3, speed: float, delta: float, mine: bool) -> void:
	if speed < Catalog.HOOF_MIN_SPEED:
		state.phase = 0.5
		return
	var gait: Dictionary = Catalog.GAITS[-1]
	for candidate in Catalog.GAITS:
		if speed <= candidate.up_to:
			gait = candidate
			break
	state.phase += delta * speed / float(gait.every)
	if state.phase < 1.0:
		return
	state.phase = fposmod(state.phase, 1.0)
	if mine:
		_sounds.play_own(gait.sound)
	else:
		_sounds.play(gait.sound, pos)


# --- Événements ----------------------------------------------------------------

## Où est ce numéro, pour moi ? {} si je ne le vois pas. « recent » admet un disparu de
## l'instant (un mort quitte la vue avant qu'on apprenne sa mort).
func _source(id: int, recent := false) -> Dictionary:
	if id <= 0 or _client == null or not is_instance_valid(_player):
		return {}
	var state: Dictionary = _seen.get(id, {})
	if id == _client.my_id:
		return {"mine": true, "pos": _player.global_position, "kind": "",
				"weapon": _client.me.weapons[_client.me.slot], "crouch": _player.get("crouching") == true}
	var info: Dictionary = _client.fighters.get(id, _client.creatures.get(id, {}))
	if not info.is_empty():
		return {"mine": false, "pos": info.pos, "kind": info.get("kind", ""),
				"weapon": info.get("weapon", ""), "crouch": info.get("crouch", false)}
	if recent and not state.is_empty() and _clock - float(state.seen) <= JUST_SEEN:
		return {"mine": false, "pos": state.pos, "kind": state.kind, "weapon": state.weapon,
				"crouch": state.crouch}
	return {}


## Un son à la place de « source » : sans position si c'est moi.
func _emit(name: String, source: Dictionary, gain := 1.0) -> void:
	if name == "" or source.is_empty():
		return
	var quiet: bool = source.crouch and _discreet(name)
	if source.mine:
		_mine(name, quiet, gain)
	else:
		_at(name, source.pos, quiet, gain)


## Un geste qu'on fait sans bruit quand on est accroupi (Catalog.DISCREET) ?
func _discreet(name: String) -> bool:
	return Catalog.DISCREET.any(func(event: String) -> bool: return Catalog.EVENTS[event] == name)


## Un bruit discret, étouffé encore quand son auteur est accroupi.
func _at(name: String, pos: Vector3, crouch: bool, gain := 1.0) -> void:
	var quiet := Catalog.CROUCH_QUIET
	_sounds.play(name, pos, gain * (quiet.gain if crouch else 1.0), quiet.reach if crouch else 1.0)


func _mine(name: String, crouch: bool, gain := 1.0) -> void:
	_sounds.play_own(name, gain * (Catalog.CROUCH_QUIET.gain if crouch else 1.0))


func _animal(source: Dictionary) -> bool:
	return source.kind != "" and not Creatures.is_resident(source.kind)


func _cry(source: Dictionary) -> void:
	_emit(Catalog.ANIMAL_SOUNDS.get(source.kind, {}).get("cry", ""), source)


func _on_attacked(id: int, weapon: String) -> void:
	_weapons[id] = weapon
	var source := _source(id)
	if source.is_empty():
		return
	if _animal(source):
		_cry(source)
	else: # les armes de tir n'ont pas d'élan : on les entend à la flèche
		_emit(Catalog.weapon_sound(weapon, "swing"), source)


func _on_arrow_fired(arrow: int, by: int, from: Vector3, _dir: Vector3, _speed: float, weapon: String) -> void:
	if not _source(by).is_empty():
		_arrows[arrow] = by
	if not _client.foreseen: # le mien s'est entendu au relâchement
		_shot(by, weapon, from)


func _shot(by: int, weapon: String, from := Vector3.INF) -> void:
	_weapons[by] = weapon
	var source := _source(by)
	if source.is_empty():
		return
	if from.is_finite():
		source.pos = from
	_emit(Catalog.weapon_sound(weapon, "shot"), source)


## Plantée dans le décor ; dans un corps, c'est le coup reçu qu'on entend.
func _on_arrow_ended(arrow: int, pos: Vector3) -> void:
	_arrows.erase(arrow)
	if _bodies_near(pos):
		return
	_sounds.play(Catalog.EVENTS.stuck, pos)


func _bodies_near(pos: Vector3) -> bool:
	for state: Dictionary in _seen.values():
		var feet: Vector3 = state.pos
		if _clock - float(state.seen) <= JUST_SEEN and absf(pos.y - feet.y - 1.1) < 1.4 \
				and Vector2(pos.x - feet.x, pos.z - feet.z).length() < BODY_REACH:
			return true
	return false


func _on_hurt(id: int, by: int, _amount: float) -> void:
	if by == _client.my_id and id != by and _far(id):
		_confirm = true
	var source := _source(id, true)
	if source.is_empty():
		return
	if by > 0:
		var weapon: String = _weapons.get(by, _source(by, true).get("weapon", ""))
		_emit(Catalog.weapon_sound(weapon if weapon != "" else "fists", "hit"), source)
	if _animal(source):
		_cry(source)
	else:
		_emit(Catalog.EVENTS.hurt, source, 1.0 if by > 0 else Catalog.MIST_HURT_GAIN)


## Ma cible est-elle au loin (ou déjà hors de vue) ?
func _far(id: int) -> bool:
	var source := _source(id, true)
	return source.is_empty() or not is_instance_valid(_player) \
			or _player.global_position.distance_to(source.pos) > Catalog.CONFIRM.from


func _on_blocked(id: int, _by: int, parry: bool, broken: bool) -> void:
	var what: String = "parry" if parry else "guard_break" if broken else "block"
	_emit(Catalog.EVENTS[what], _source(id))


## Un seul tintement : le mien (donné ou reçu, même de très loin), sinon placé sur la cible.
func _on_headshot(id: int, by: int) -> void:
	if by == _client.my_id:
		_confirm = false
	if id == _client.my_id or by == _client.my_id:
		_sounds.play_own(Catalog.EVENTS.headshot)
	else:
		_emit(Catalog.EVENTS.headshot, _source(id, true))


func _on_died(id: int, _by: int, _cause: String, _rank: int) -> void:
	_emit(Catalog.EVENTS.death, _source(id, true))


func _on_slain(id: int, _by: int, kind: String) -> void:
	var source := _source(id, true)
	if source.is_empty():
		return
	source.kind = kind
	if _animal(source):
		var voices: Dictionary = Catalog.ANIMAL_SOUNDS.get(kind, {})
		_emit(voices.get("death", voices.get("cry", "")), source)
	else:
		_emit(Catalog.EVENTS.death, source)


func _on_rolled(id: int, _dir: Vector3) -> void:
	if id == _client.my_id and _predicted > 0.0:
		return
	var source := _source(id)
	if source.is_empty():
		return
	_state(id).roll = Rules.ROLL_SECONDS
	_emit(Catalog.EVENTS.roll, source)


## Ma roulade et mon saut partent sans attendre le serveur : leur bruit aussi (comme match_view).
func _on_action(action: String, _value: int) -> void:
	if action == "jump":
		_sounds.play_own(Catalog.EVENTS.leap) # sauter relève : jamais étouffé
	elif action == "roll" and _client != null and _client.me.get("power", "") == "dash":
		if _client.me.get("stamina", 0.0) >= PowerRules.POWERS.dash.cost:
			_sounds.play_own(Catalog.EVENTS.dash)
	elif action == "roll" and _client != null and _client.me.get("stamina", 0.0) >= Rules.ROLL_COST:
		_state(_client.my_id).roll = Rules.ROLL_SECONDS
		_predicted = Rules.ROLL_SECONDS + 0.3
		_sounds.play_own(Catalog.EVENTS.roll)


func _on_tired() -> void:
	_sounds.play_own(Catalog.EVENTS.tired)


func _on_interrupted() -> void:
	_interrupted = true


func _on_picked(id: int, _loot_id: int) -> void:
	_emit(Catalog.EVENTS.pickup, _source(id))


func _on_chest(id: int, _chest: int) -> void:
	_emit(Catalog.EVENTS.chest, _source(id))


func _on_traded() -> void:
	_sounds.play_own(Catalog.EVENTS.trade)


## L'énigme, la porte, l'œuf et les cris du Dragon de brume. Un écho faux ne chante pas.
func _on_dragon_news(what: String, info: Dictionary) -> void:
	if Catalog.VOICE_NEWS.has(what):
		_shout(_client.data.dragon.get("kind", ""), Catalog.VOICE_NEWS[what], info.pos)
		return
	var sound: String = Catalog.DRAGON_SOUNDS.get(what, "")
	if what == "echo" and not info.ok:
		return
	if float(Catalog.SOUNDS[sound].range) <= 0.0:
		_sounds.play_own(sound)
	else:
		# Chaque statue a sa note : la mélodie des trois échos se retient.
		_sounds.play(sound, info.pos, 1.0, 1.0, pow(Catalog.ECHO_STEP, float(info.k)) if what == "echo" else 1.0)


## La grosse cloche sonne au donjon : on l'entend de toute l'île, de plus en plus faiblement.
func _on_gates() -> void:
	var data := _client.data
	var ground := data.height_at(0.0, 0.0) if data != null else 0.0
	_sounds.play(Catalog.EVENTS.gates, Vector3(0.0, ground + Catalog.KEEP_BELL, 0.0))
	# De près, on entend aussi les vantaux : ceux de la porte la plus proche.
	var door := Vector3.INF
	for b in data.buildings if data != null else []:
		if b.kind == "castle_gate" and _sounds.listener.distance_squared_to(b.pos) < _sounds.listener.distance_squared_to(door):
			door = b.pos
	if door != Vector3.INF:
		_sounds.play(Catalog.EVENTS.gate_doors, door + Vector3.UP * 2.0)


## L'alarme sort de la bouche du garde visible le plus proche, sinon d'un témoin ; jamais
## d'un hors-la-loi.
func _on_crime(_crime: String) -> void:
	var best := {}
	var best_score := INF
	for info: Dictionary in _client.creatures.values():
		if not Creatures.is_resident(info.kind) or Creatures.KINDS[info.kind].get("outlaw", false):
			continue
		var score := _sounds.listener.distance_to(info.pos)
		if Creatures.KINDS[info.kind].temper != "guard":
			score += 1000.0
		if score < best_score:
			best = info
			best_score = score
	if not best.is_empty():
		_sounds.play(Catalog.EVENTS.alarm, best.pos)
