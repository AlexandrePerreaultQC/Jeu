extends "res://tests/creatures_test.gd"
## Marchands : étals, échanges, refus, accueil, messages et bots.
## godot --headless --path . -s tests/trading_test.gd -- --seed=1

const Trading := preload("res://src/game/trading.gd")
const LootView := preload("res://src/view/loot_view.gd")

## Sans écran, la souris ne peut pas être prise : on fait comme si.
class HandPlayer extends "res://src/player/player.gd":
	func _mouse_captured() -> bool:
		return true


func _tests() -> void:
	_test_stalls()
	_test_everywhere()
	_test_deals()
	_test_refused()
	_test_two_merchants()
	_test_welcome()
	_test_trade_messages()
	_test_bot()
	_test_open_stall()


## Un combattant devant un marchand qui ne propose que cet échange.
func _shop(deal: Dictionary, humans := 2) -> Fighter:
	var f := _arena(humans)
	f.engaged_until = 1e9
	_put(f, Vector2.ZERO)
	var c := _spawn("pedlar", Vector2(2, 0))
	c.deals.assign([deal.duplicate(true)])
	f.intent.trade_with = c.id
	return f


func _merchant() -> Creature:
	return _server.sim.population.list[-1]


func _known(thing: Array) -> bool:
	match thing[0]:
		"weapon":
			return thing[1] == "" or Rules.WEAPONS.has(thing[1])
		"armor":
			return thing[2] >= 1 and thing[2] < Rules.ARMOR_FACTOR.size()
		"shield":
			return thing[2] >= 1 and thing[2] < Rules.SHIELD_NAMES.size()
		"arrows":
			return thing[2] > 0
	return Rules.CONSUMABLES.has(thing[0]) and thing[2] > 0


func _test_stalls() -> void:
	for kind: String in Catalog.KINDS:
		var stall: String = Catalog.KINDS[kind].get("stall", "")
		_check(stall == "" or Trading.STALLS.has(stall), "%s : étal %s inconnu" % [kind, stall])
	for stall: String in Trading.STALLS:
		_check(Trading.STALLS[stall].size() >= Trading.DEALS, "%s : trop peu d'échanges" % stall)
		for deal: Dictionary in Trading.STALLS[stall]:
			_check(_known(deal.give) and _known(deal.get) and deal.get[1] + deal.get[0] != "weapon"
					and deal.times > 0 and not deal.give[0] in ["armor", "shield"], "%s : %s" % [stall, deal])
			_check(Trading.label(deal.give) != "" and Trading.label(deal.get) != "", "échange sans nom")


func _test_everywhere() -> void:
	var server := MatchServer.new()
	server.start(_data, 1, 0)
	for c in server.sim.population.list:
		_check(c.deals.size() == (Trading.DEALS if c.stats.has("stall") else 0), "%s : %d échanges" % [c.kind, c.deals.size()])
		if c.stats.has("stall"):
			c.deals[0].left = 0
	for stall: String in Trading.STALLS: # le catalogue ne s'use pas
		for deal: Dictionary in Trading.STALLS[stall]:
			_check(deal.times > 0 and not deal.has("left"), "étal modifié")


func _test_deals() -> void:
	# Soin contre flèches, deux fois seulement.
	var f := _shop({"give": ["bandage", "", 1], "get": ["arrows", "", 10], "left": 2})
	f.supplies["bandage"] = 5
	for n in 3:
		f.intent.trade = 0
		var events := _run_for(0.1)
		_check(events.any(func(e: Dictionary) -> bool: return e.t == "traded" and e.id == f.id) == (n < 2), "échange %d" % n)
	_check(f.supplies.bandage == 3 and f.arrows == 20 and _merchant().deals[0].left == 0,
			"après deux échanges : %s, %d flèches" % [f.supplies, f.arrows])
	# L'arme en main contre une autre.
	f = _shop({"give": ["weapon", "", 1], "get": ["weapon", "crossbow", 10], "left": 1})
	f.weapons = ["axe", "sword"]
	f.active_slot = 1
	f.intent.trade = 0
	_run_for(0.1)
	_check(f.weapons == ["axe", "crossbow"] and f.arrows == 10, "arme échangée : %s" % [f.weapons])
	# Une armure remplace la sienne, qui reste au sol.
	f = _shop({"give": ["food", "", 3], "get": ["armor", "", 2], "left": 1})
	f.armor = 1
	f.supplies["food"] = 3
	f.intent.trade = 0
	_run_for(0.1)
	var old := _server.sim.loot_near(f.pos, 3.0).filter(func(i: Dictionary) -> bool: return i.kind == "armor" and i.amount == 1)
	_check(f.armor == 2 and f.supplies.food == 0 and old.size() == 1, "armure niveau %d" % f.armor)


func _test_refused() -> void:
	var deal := {"give": ["bandage", "", 2], "get": ["shield", "", 1], "left": 1}
	for why: String in ["pauvre", "équipé", "loin", "recherché", "effrayé", "numéro", "mort"]:
		var f := _shop(deal)
		f.supplies["bandage"] = 2
		f.intent.trade = 0
		match why:
			"pauvre":
				f.supplies["bandage"] = 1
			"équipé":
				f.shield = 1
			"loin":
				_put(f, Vector2(-Trading.REACH, 0))
			"recherché":
				f.wanted = true
			"effrayé":
				_merchant().fear_until = 1e9
			"numéro":
				f.intent.trade = 3
			"mort":
				_server.sim.population.kill(_merchant(), 0)
				for id: int in _server.sim.loot.keys(): # ses soins au sol, ramassés en passant, ne sont pas un échange
					_server.sim.remove_loot(id)
		var had: int = f.supplies.bandage
		var shield := f.shield
		_server.sim.step()
		var traded: bool = _server.sim.events.any(func(e: Dictionary) -> bool: return e.t == "traded")
		_check(not traded and f.supplies.bandage == had and f.shield == shield, "échange conclu malgré : %s" % why)
	# Le sac doit pouvoir tout prendre, une fois le prix payé.
	var me := {"weapons": ["", ""], "slot": 0, "armor": 0, "shield": 0, "arrows": 0,
			"supplies": {"food": 5, "bandage": 1}}
	_check(Trading.problem({"give": ["food", "", 1], "get": ["bandage", "", 1], "left": 1}, me) == "", "place libérée oubliée")
	_check(Trading.problem({"give": ["food", "", 1], "get": ["bandage", "", 2], "left": 1}, me) == "sac plein", "sac débordé")


## L'échange lu chez l'un ne se conclut jamais chez l'autre.
func _test_two_merchants() -> void:
	for human: bool in [true, false]:
		var f := _shop({"give": ["food", "", 3], "get": ["armor", "", 1], "left": 1}, 2 if human else 0)
		var chosen := _merchant()
		_put(f, Vector2(-0.9, 0)) # à 2,9 m de lui
		var other := _spawn("pedlar", Vector2(-0.9, 1.5))
		other.deals.assign([{"give": ["weapon", "", 1], "get": ["bandage", "", 3], "left": 1}])
		f.weapons[0] = "sword"
		f.supplies["food"] = 3
		if human:
			f.intent.trade = 0
			f.intent.trade_with = chosen.id
			_run_for(0.1)
			_check(f.supplies.food == 3 and chosen.deals[0].left == 1, "échange avec un marchand masqué")
		else:
			_run_for(6.0)
		_check(f.weapons[0] == "sword" and other.deals[0].left == 1, "épée perdue chez le mauvais marchand")


## Il s'arrête et se tourne vers son client.
func _test_welcome() -> void:
	var f := _shop({"give": ["food", "", 1], "get": ["bandage", "", 1], "left": 1})
	var c := _merchant()
	c.rest_until = 0.0
	c.heading = 0.0
	var from := c.pos
	_run_for(5.0)
	var to := f.pos - c.pos
	_check(c.pos.distance_to(from) < 0.5, "le marchand s'en va (%.1f m)" % c.pos.distance_to(from))
	_check(absf(angle_difference(c.heading, atan2(-to.x, -to.z))) < 0.1, "le marchand tourne le dos")


func _test_trade_messages() -> void:
	var f := _shop({"give": ["food", "", 1], "get": ["bandage", "", 1], "left": 1})
	f.supplies["food"] = 1
	_server.take_messages(1)
	_run_for(0.2)
	var client := MatchClient.new()
	client.my_id = 1
	for m in _server.take_messages(1):
		client._read(m)
	_check(client.me.trade.get("kind", "") == "pedlar" and client.me.trade.deals.size() == 1, "offre absente")
	if not client.me.trade.is_empty():
		client.me.trade.deals[0].left = 99
		_check(_merchant().deals[0].left == 1, "le client modifie le marchand")
	_server.receive(1, {"k": "act", "a": "trade", "v": 99})
	_check(f.intent.trade == -1, "numéro absurde accepté")
	_server.receive(1, {"k": "act", "a": "trade", "v": 0, "to": _merchant().id})
	var told := [0]
	client.traded.connect(func() -> void: told[0] += 1)
	_run_for(0.2)
	for m in _server.take_messages(1):
		client._read(m)
	_check(f.supplies.bandage == 1 and told[0] == 1, "échange non conclu ou non annoncé")
	_put(f, Vector2(-10, 0))
	_run_for(0.2)
	for m in _server.take_messages(1):
		client._read(m)
	_check(client.me.trade.is_empty(), "offre visible de loin")


func _test_bot() -> void:
	var f := _shop({"give": ["food", "", 3], "get": ["armor", "", 1], "left": 1}, 0)
	_server.sim.fighters[1].human = true
	_put(f, Vector2(-12, 0))
	f.weapons[0] = "sword"
	f.supplies["food"] = 3
	for id: int in _server.sim.loot.keys():
		_server.sim.remove_loot(id)
	_run_for(10.0)
	_check(f.armor == 1, "le bot n'échange pas")


func _button(index: MouseButton, down: bool, player: HandPlayer) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = index
	event.pressed = down
	Input.parse_input_event(event)
	Input.flush_buffered_events()
	player._read_keyboard()


## Étal ouvert, le clic ne frappe pas ; fermé, il frappe aussitôt. La garde reste permise.
func _test_open_stall() -> void:
	var player := HandPlayer.new()
	root.add_child(player)
	player.set_physics_process(false)
	player.set_process_unhandled_input(false)
	player.combat = {"weapons": ["sword", "bow"], "slot": 0, "arrows": 5, "draw": -1.0,
			"cooldown": 0.0, "stamina": 100.0}
	_button(MOUSE_BUTTON_LEFT, true, player)
	_check(player.wants_attack, "étal fermé : le clic ne frappe pas")
	_button(MOUSE_BUTTON_LEFT, false, player)
	player.trading = true
	_button(MOUSE_BUTTON_LEFT, true, player)
	player._read_keyboard()
	_check(not player.wants_attack, "étal ouvert : le clic frappe")
	_button(MOUSE_BUTTON_RIGHT, true, player)
	_check(player.wants_block, "étal ouvert : impossible de se défendre")
	_button(MOUSE_BUTTON_RIGHT, false, player)
	player.trading = false # T
	player._read_keyboard()
	_check(not player.wants_attack, "le clic fait sur l'étal frappe à sa fermeture")
	_button(MOUSE_BUTTON_LEFT, false, player)
	_button(MOUSE_BUTTON_LEFT, true, player)
	_check(player.wants_attack, "étal refermé : on ne frappe plus")
	# Un arc bandé avant d'ouvrir l'étal le reste : l'ouvrir ne décoche pas la flèche.
	_button(MOUSE_BUTTON_LEFT, false, player)
	player.combat.slot = 1
	_button(MOUSE_BUTTON_LEFT, true, player)
	player.combat.draw = 0.3
	player.trading = true
	player._read_keyboard()
	_check(player.wants_attack, "ouvrir l'étal décoche la flèche")
	_button(MOUSE_BUTTON_LEFT, false, player)
	root.remove_child(player)
	player.free()
