extends RefCounted
## Ce que décide un joueur automatique pendant une partie : seulement à partir de ce que le
## serveur lui montre, et par les mêmes intentions qu'un clavier (match_client.gd).

const AutoRules := preload("res://src/autoplay/auto_rules.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const IslandData := preload("res://src/world/island_data.gd")
const SimGround := preload("res://src/game/sim_ground.gd")

var period := AutoRules.SEND_S
var island: IslandData ## pour l'eau : on y patauge, comme un joueur
var pos := Vector3.ZERO
var moved := false ## une position a été envoyée : un « fix » est alors un refus
var _rng := RandomNumberGenerator.new()
var _since := 0.0
var _turn := 0.0
var _wander := 0.0
var _run := false
var _detour := 0.0
var _pick := 0.0
var _clock := 0.0
var _watch := 0.0
var _mark := Vector3.ZERO
var _mark_at := 0.0
var _skipped := false
var _think := 0.0
var _foe_id := 0
var _foe_is_beast := false
var _item_id := -1


func _init() -> void:
	_rng.randomize()


func fixed(at: Vector3) -> void:
	pos = at
	_mark = at


func act(client: MatchClient, ground: SimGround, delta: float) -> void:
	_since += delta
	_clock += delta
	_watch -= delta
	_pick -= delta
	if not client.landing.is_empty():
		if not _skipped:
			_skipped = true
			client.send_skip()
		return
	if client.time <= 0.0 or client.winner_id != 0:
		return
	if not client.me.alive:
		if _watch <= 0.0:
			_watch = 5.0
			client.request_watch(0)
		return
	if _since < period - 0.001:
		return
	var step := minf(_since, 0.25)
	_since = 0.0
	_think -= step
	if _think <= 0.0: # les listes entières ne sont parcourues qu'ici
		_think = AutoRules.THINK_S * _rng.randf_range(0.8, 1.2)
		_choose(client)
	var foe: Dictionary = (client.creatures if _foe_is_beast else client.fighters).get(_foe_id, {})
	var item: Dictionary = client.loot.get(_item_id, {})
	var weapon := _weapon(client)
	var aim := Vector3(sin(_turn), 0.0, cos(_turn))
	var goal := Vector3.INF
	var attack := false
	_wander -= step
	if _wander <= 0.0:
		_wander = _rng.randf_range(1.5, 5.0)
		_turn = atan2(-pos.x, -pos.z) + _rng.randf_range(-1.6, 1.6)
		_run = _rng.randf() < AutoRules.RUN_SHARE
	var outside: bool = Vector2(pos.x, pos.z).length() \
			> float(client.mist.next_radius) * AutoRules.MIST_MARGIN
	if outside:
		goal = Vector3.ZERO
	elif not item.is_empty() and (foe.is_empty() or weapon == "fists"):
		goal = item.pos
		if Rules.in_reach(pos, item.pos) and _pick <= 0.0:
			_pick = AutoRules.PICK_EVERY_S
			client.send_action("pickup", Rules.PICK_NEAREST)
	elif not foe.is_empty():
		goal = foe.pos
	if not foe.is_empty():
		var to_foe: Vector3 = foe.pos - pos
		var reach: float = Rules.WEAPONS[weapon].range
		var ranged: bool = Rules.WEAPONS[weapon].speed > 0.0
		if to_foe.length() > 0.1:
			aim = to_foe.normalized()
		if to_foe.length() <= reach * (0.7 if ranged else 0.95):
			var hold := AutoRules.HOLD_S.y if ranged else AutoRules.HOLD_S.x
			attack = fmod(_clock, hold + AutoRules.PAUSE_S) < hold
			if not outside:
				goal = Vector3.INF # à portée : on frappe sur place
	elif client.me.hp < AutoRules.HEAL_BELOW and client.me.heal_left <= 0.0 \
			and (client.me.bandages > 0 or not client.me.supplies.is_empty()) and _pick <= 0.0:
		_pick = AutoRules.PICK_EVERY_S
		client.send_action("heal", 0)
	var dir := Vector3.ZERO
	var run: bool = (_run or outside) and not client.me.winded
	if client.me.stagger <= 0.0 and (goal != Vector3.INF or foe.is_empty()):
		var heading := _turn
		if goal != Vector3.INF and _detour <= 0.0 \
				and Vector2(goal.x - pos.x, goal.z - pos.z).length() > 0.8:
			heading = atan2(goal.x - pos.x, goal.z - pos.z)
		_detour -= step
		dir = Vector3(sin(heading), 0.0, cos(heading))
		if foe.is_empty():
			aim = dir
		var to := pos + dir * _speed(client, dir, aim, run, attack) * step
		# La grille, puis le trait à hauteur de poitrine : ce qu'un joueur heurterait.
		var chest := Vector3.UP * MatchSim.CLAIM_CHEST
		if ground.can_move(pos, to) and not ground.wall_between(pos + chest, to + chest) \
				and not ground.decks.through_roof(pos, to):
			to.y = ground.walk_y(pos, to)
			pos = to
		else:
			_turn = heading + _rng.randf_range(1.2, 2.6) * (1.0 if _rng.randf() < 0.5 else -1.0)
			_detour = _rng.randf_range(0.6, 2.0)
	# Coincé (cul-de-sac) : repartir ailleurs un moment.
	if _clock - _mark_at > AutoRules.STUCK_S:
		if pos.distance_to(_mark) < 2.0:
			_turn = _rng.randf() * TAU
			_detour = _rng.randf_range(2.0, 4.0)
		_mark = pos
		_mark_at = _clock
	moved = true
	client.send_move(dir, run, aim, attack, pos)


## La vitesse d'un vrai joueur, avec les mêmes ralentis (player.gd), moins une marge.
func _speed(client: MatchClient, dir: Vector3, aim: Vector3, run: bool, attack: bool) -> float:
	var me := client.me
	var speed := Rules.move_speed(run, me.heal_left > 0.0, false, attack or me.windup > 0.0,
			me.stagger > 0.0, false, me.draw >= 0.0, false, me.hp, me.boots)
	if me.charge >= 0.0 or attack:
		speed = minf(speed, Rules.CHARGE.speed)
	if me.get("chill", 0.0) > 0.0:
		speed *= Rules.CHILL_PACE
	if island != null and island.height_at(pos.x, pos.z) >= MatchSim.SWIM_Y:
		speed *= Rules.wade_pace(island.water_depth(pos))
	return speed * Rules.pace_factor(dir, aim) * AutoRules.PACE


## L'arme en main ; si elle manque et que l'autre ensemble en a une, la demander.
func _weapon(client: MatchClient) -> String:
	var held: Array = client.me.weapons
	var slot: int = client.me.slot
	if held[slot] == "" and held[1 - slot] != "":
		client.send_action("slot", 1 - slot)
	var out: String = held[slot]
	if not Rules.WEAPONS.has(out) or (Rules.WEAPONS[out].speed > 0.0 and client.me.arrows <= 0):
		return "fists"
	return out


func _choose(client: MatchClient) -> void:
	var foe := _foe(client)
	_foe_id = foe.get("id", 0)
	_foe_is_beast = foe.has("kind")
	_item_id = _item(client).get("id", -1)


func _foe(client: MatchClient) -> Dictionary:
	var found := {}
	var best := AutoRules.SIGHT
	for info: Dictionary in client.fighters.values():
		var dist := pos.distance_to(info.pos)
		if dist < best and not client.is_ally(info.id):
			best = dist
			found = info
	best = minf(best, AutoRules.BEAST_SIGHT)
	for info: Dictionary in client.creatures.values():
		var dist := pos.distance_to(info.pos)
		if dist < best:
			best = dist
			found = info
	return found


## L'objet utile le plus proche, sans voler.
func _item(client: MatchClient) -> Dictionary:
	var found := {}
	var best := AutoRules.LOOT_SIGHT
	var me := client.me
	for item: Dictionary in client.loot.values():
		var dist := pos.distance_to(item.pos)
		if dist < best and int(item.get("owner", -1)) < 0 and Rules.wants(item, me.armor,
				me.supplies, me.arrows, me.shield, me.boots):
			best = dist
			found = item
	return found
