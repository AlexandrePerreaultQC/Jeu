extends SceneTree
## Combat : endurance, élan, garde, parade, roulade, deux ensembles (docs/combat.md).
## godot --headless --path . -s tests/combat_test.gd -- --seed=1 --match=7

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const Techniques := preload("res://src/game/techniques.gd")
const Wounds := preload("res://src/game/wounds.gd")
const BotBrain := preload("res://src/bots/bot_brain.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const Player := preload("res://src/player/player.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const LINE_Z := 35.0 ## bande dégagée de la cour, entre le donjon et le mur
const MELEE := ["fists", "dagger", "axe", "sword", "spear"]

var _errors := ErrorCounter.new()
var _data: IslandData
var _island_seed := 1
var _match_seed := 7
var _checks := 0
var _failures := 0
var _started := false
var _events: Array[Dictionary] = [] ## événements depuis la dernière remise à zéro


func _process(_delta: float) -> bool:
	if _started:
		quit(1) # _run s'est interrompu : erreur de script
		return true
	_started = true
	_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			_island_seed = arg.substr(7).to_int()
		elif arg.begins_with("--match="):
			_match_seed = arg.substr(8).to_int()
	_data = IslandGenerator.generate(_island_seed)
	_test_stamina()
	_test_impact()
	_test_guard()
	_test_parry()
	_test_held_guard()
	_test_stagger()
	_test_roll()
	_test_swap()
	_test_shield_loot()
	_test_engaged()
	_test_aim()
	_test_head()
	_test_ballistics()
	_test_charge()
	_test_melee_charge()
	_test_charge_limits()
	_test_backpedal()
	_test_breath()
	_test_hurt_pace()
	_test_techniques()
	_test_boss_prizes()
	print("RÉSUMÉ : île %d, partie %d, %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_island_seed, _match_seed, _checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC île %d partie %d : %s" % [_island_seed, _match_seed, message])


## Partie sans butin, après la trêve. Les 4 premiers combattants sont humains
## (ils avancent à chaque tic).
func _arena() -> MatchSim:
	var sim := MatchSim.new()
	sim.setup(_data, _match_seed, 4)
	for id in sim.loot.keys():
		sim.remove_loot(id)
	for f in sim.fighters:
		f.alive = f.id <= 16
		if f.id > 4:
			_put(sim, f, -40.0 + (f.id - 5) * 6.0, -40.0)
		else:
			_put(sim, f, -40.0 + f.id * 3.0, -30.0)
	sim.alive_count = 16
	sim.tick = 400
	sim.time = 400 * Rules.TICK
	_events.clear()
	return sim


func _put(sim: MatchSim, f: Fighter, x: float, z: float) -> void:
	f.pos = Vector3(x, sim.ground.ground_y(x, z), z)


func _give(f: Fighter, weapon: String, arrows := 0, shield := 0) -> void:
	f.weapons = [weapon if weapon != "fists" else "", ""]
	f.active_slot = 0
	f.arrows = arrows
	f.shield = shield


func _step(sim: MatchSim, ticks := 1) -> void:
	for k in ticks:
		sim.step()
		_events.append_array(sim.events.duplicate(true))


func _count(type: String, id := 0) -> int:
	return _events.filter(func(e: Dictionary) -> bool:
			return e.t == type and (id == 0 or e.id == id)).size()


## Tics d'attaque tenue avant de relâcher : un arc avec des flèches se bande à fond.
func _hold_ticks(f: Fighter) -> int:
	return _ticks_of(Rules.DRAW_FULL) if f.weapon() == "bow" and f.arrows > 0 else 0


func _ticks_of(seconds: float) -> int:
	return roundi(seconds / Rules.TICK)


## Attaquant a, défenseur b à `dist` mètres, face à face, angle de garde en degrés.
func _pair(weapon: String, guard_weapon := "sword", shield := 0, angle := 0.0,
		dist := 1.2) -> MatchSim:
	var sim := _arena()
	var a := sim.fighters[0]
	var b := sim.fighters[1]
	_give(a, weapon, 10)
	_give(b, guard_weapon, 0, shield)
	_put(sim, a, 30.0, LINE_Z)
	_put(sim, b, 30.0 + dist, LINE_Z)
	a.intent.aim = Vector3.RIGHT
	b.intent.aim = Vector3.LEFT.rotated(Vector3.UP, deg_to_rad(angle))
	for f: Fighter in [a, b]: # au départ, chacun regarde le milieu de son île (match_sim.gd)
		f.heading = atan2(-f.intent.aim.x, -f.intent.aim.z)
	return sim


## Un coup de a, départ puis impact (flèches : le temps du vol).
func _swing(sim: MatchSim) -> void:
	var a := sim.fighters[0]
	a.cooldown = 0.0
	a.recover_left = 0.0
	a.stamina = Rules.MAX_STAMINA
	a.intent.attack = true
	var ticks := _ticks_of(Rules.WEAPONS[a.weapon()].windup)
	_step(sim, 1 + _hold_ticks(a))
	a.intent.attack = false
	_step(sim, ticks + (4 if Rules.WEAPONS[a.weapon()].speed > 0.0 else 0))


## Un humain en charge, qui propose des positions à « speed » après « lag » tics de course.
func _charge_claims(speed: float, lag: int) -> Array:
	var sim := _pair("sword")
	var a := sim.fighters[0]
	_put(sim, a, -28.0, LINE_Z)
	a.intent.run = true
	a.intent.attack = true
	a.intent.hold = true
	_step(sim, 6)
	var from := a.pos.x
	var refused := 0
	for t in 40:
		var pace := Rules.RUN_SPEED if t < lag else speed
		a.intent.has_claim = true
		a.intent.claim = a.pos + Vector3(pace * Rules.TICK, 0, 0)
		_step(sim)
		refused += int(a.id in sim.refused)
	return [refused, a.pos.x - from]


## Vitesse imposée en charge, et roulade refusée qui ne coûte pas la charge.
func _test_charge_limits() -> void:
	var cheat := _charge_claims(Rules.RUN_SPEED, 0)
	_check(cheat[0] > 0 and cheat[1] < Rules.RUN_SPEED * 1.6,
			"course en charge : %d refus, %.1f m" % cheat)
	var honest := _charge_claims(Rules.CHARGE.speed, 8) # 0,4 s d'aller-retour
	_check(honest[0] == 0, "client honnête en retard refusé %d fois" % honest[0])
	for stamina: float in [Rules.ROLL_COST - 5.0, Rules.MAX_STAMINA]:
		var sim := _pair("sword")
		var a := sim.fighters[0]
		a.intent.attack = true
		a.intent.hold = true
		_step(sim, 10)
		a.stamina = stamina
		a.intent.roll = true
		_events.clear()
		_step(sim)
		var rolls := stamina >= Rules.ROLL_COST
		_check((a.charge < 0.0) == rolls and (a.roll_left > 0.0) == rolls
				and (_count("tired", a.id) == 0) == rolls,
				"roulade en charge à %.0f de souffle : charge %.2f" % [stamina, a.charge])
	var state := {"charge": 0.5, "windup": 0.05, "recover": 0.0, "stagger": 0.0, "roll_left": 0.0}
	_check(not Player.roll_must_wait(state, 0.0, true), "clic tenu : la roulade part tout de suite")
	_check(Player.roll_must_wait(state, 0.0, false), "clic relâché : la roulade attend le coup")


## Mêlée chargée : tenir suspend l'élan ; la puissance et le coût sont comptés ici.
func _test_melee_charge() -> void:
	var windup: float = Rules.WEAPONS.sword.windup
	# Appui bref (élan pas encore armé) : même instant et mêmes dégâts qu'avant.
	var sim := _pair("sword")
	var a := sim.fighters[0]
	var b := sim.fighters[1]
	a.intent.attack = true
	a.intent.hold = true
	_step(sim)
	a.intent.attack = false
	a.intent.hold = false
	_step(sim, _ticks_of(windup))
	_check(b.hp == Rules.MAX_HP - 28.0, "appui bref : %.1f PV" % b.hp)
	# Tenu à fond : arme levée sans impact, puis dégâts et coût plafonnés.
	for seconds: float in [1.4, 2.0]:
		sim = _pair("sword")
		a = sim.fighters[0]
		b = sim.fighters[1]
		_events.clear()
		a.intent.attack = true
		a.intent.hold = true
		_step(sim, _ticks_of(seconds))
		_check(b.hp == Rules.MAX_HP and a.charge > 0.5 and _count("attack") == 1,
				"charge tenue : %.1f PV, charge %.2f" % [b.hp, a.charge])
		a.intent.attack = false
		a.intent.hold = false
		_step(sim, _ticks_of(windup) + 1)
		_check(is_equal_approx(b.hp, Rules.MAX_HP - 28.0 * Rules.CHARGE.damage),
				"charge pleine (%.1f s) : %.1f PV" % [seconds, b.hp])
		var spent: float = Rules.MAX_STAMINA - a.stamina
		_check(spent >= 14.0 * Rules.CHARGE.cost - 1.0 and spent < 14.0 * Rules.CHARGE.cost + 12.0,
				"coût de la charge : %.1f" % spent)
	# Trop longtemps : le coup part seul. À bout de souffle aussi.
	sim = _pair("sword")
	a = sim.fighters[0]
	a.intent.attack = true
	a.intent.hold = true
	_step(sim, _ticks_of(float(Rules.CHARGE.hold) + windup) + 8)
	_check(a.charge < 0.0 and sim.fighters[1].hp < Rules.MAX_HP, "le coup tenu trop longtemps part : charge %.2f, %.0f PV, %.0f de souffle, %d coup(s)" % [
			a.charge, sim.fighters[1].hp, a.stamina, _count("attack")])
	# Roulade, blocage, coup fort et vacillement annulent ; un coup faible non.
	for case: String in ["roll", "block", "fort", "faible", "stagger"]:
		sim = _pair("sword")
		a = sim.fighters[0]
		b = sim.fighters[1]
		_events.clear()
		a.intent.attack = true
		a.intent.hold = true
		_step(sim, 10)
		_check(a.charge >= 0.0, "en charge avant : %s" % case)
		match case:
			"roll":
				a.intent.roll = true
			"block":
				a.intent.block = true
			"stagger":
				a.stamina = 0.0
				sim._stagger(a, 0.5)
			_:
				# Un coup adverse : une hache (fort) ou un poing (faible).
				_give(b, "axe" if case == "fort" else "fists")
				b.swing = b.weapon()
				b.windup_left = 0.0
				b.intent.aim = Vector3.LEFT
		a.intent.attack = case == "faible"
		a.intent.hold = case == "faible"
		_step(sim)
		_check((a.charge >= 0.0) == (case == "faible"), "annulation : %s (%.2f)" % [case, a.charge])
		if case == "roll":
			_check(a.roll_left > 0.0, "la roulade part en pleine charge")
	# Un arc ne se charge pas de cette façon.
	_check(not Rules.can_charge("bow") and not Rules.can_charge("lute") and Rules.can_charge("fists"),
			"armes chargeables")


func _test_stamina() -> void:
	var sim := _arena()
	var a := sim.fighters[0]
	_give(a, "axe")
	_put(sim, a, 30.0, LINE_Z)
	a.intent.attack = true
	_step(sim)
	a.intent.attack = false
	_check(is_equal_approx(a.stamina, 78.0), "coût de la hache, sans cible : %.1f" % a.stamina)
	_step(sim, 15)
	_check(is_equal_approx(a.stamina, 78.0), "retour avant 0,8 s : %.2f" % a.stamina)
	_step(sim)
	_check(is_equal_approx(a.stamina, 79.25), "retour à 25/s : %.2f" % a.stamina)
	# En courant, puis garde levée.
	for case: Array in [[true, false, -Rules.RUN_DRAIN], [false, true, -Rules.GUARD_UPKEEP],
			[false, false, Rules.STAMINA_REGEN]]:
		a.stamina = 50.0
		a.intent.run = case[0]
		a.intent.move_dir = Vector3.RIGHT if case[0] else Vector3.ZERO
		a.intent.block = case[1]
		_step(sim, 20)
		_check(is_equal_approx(a.stamina, 50.0 + case[2]), "retour : %.1f au lieu de %.1f" % [
				a.stamina - 50.0, case[2]])
	a.intent.run = false
	a.intent.block = false
	# Aucun retour pendant l'élan ni la roulade.
	for field: String in ["swing", "roll_left"]:
		a.stamina = 50.0
		a.stamina_wait = 0.0
		if field == "swing":
			a.swing = "axe"
			a.windup_left = 0.3
		else:
			a.roll_left = 0.3
		_step(sim, 4)
		_check(a.stamina == 50.0, "retour pendant %s" % field)
		a.swing = ""
		a.roll_left = 0.0
	# Geste refusé sans endurance, signalé au plus toutes les 0,5 s.
	_step(sim, 20)
	_events.clear()
	a.stamina = 5.0
	a.stamina_wait = 10.0
	a.cooldown = 0.0
	a.intent.attack = true
	_step(sim, 9)
	_check(_count("attack") == 0 and _count("tired", a.id) == 1 and a.stamina == 5.0,
			"attaque sans endurance : %d coup(s), %d « tired »" % [_count("attack"), _count("tired")])
	_step(sim, 2)
	_check(_count("tired", a.id) == 2, "« tired » après 0,5 s : %d" % _count("tired"))
	a.intent.attack = false
	a.intent.roll = true
	_step(sim)
	_check(_count("roll") == 0 and a.stamina == 5.0, "roulade sans endurance acceptée")


func _test_impact() -> void:
	for key: String in MELEE:
		var sim := _pair(key, "fists")
		var a := sim.fighters[0]
		var b := sim.fighters[1]
		var windup := _ticks_of(Rules.WEAPONS[key].windup)
		a.intent.attack = true
		_step(sim)
		a.intent.attack = false
		_check(_count("attack", a.id) == 1 and b.hp == 100.0, "%s : départ sans dégât" % key)
		_step(sim, windup - 1)
		_check(b.hp == 100.0, "%s : impact avant la fin de l'élan" % key)
		_step(sim)
		_check(is_equal_approx(b.hp, 100.0 - Rules.WEAPONS[key].damage),
				"%s : pas d'impact au tic %d (%.1f PV)" % [key, windup, b.hp])
		_check(a.recover_left > 0.0 and a.busy(), "%s : pas de reprise" % key)
		_step(sim, _ticks_of(Rules.RECOVERY))
		_check(not a.busy(), "%s : reprise trop longue" % key)
		# Cible sortie de portée pendant l'élan.
		sim = _pair(key, "fists")
		a = sim.fighters[0]
		b = sim.fighters[1]
		a.intent.attack = true
		_step(sim)
		a.intent.attack = false
		_put(sim, b, 30.0 + Rules.WEAPONS[key].range + 0.1, LINE_Z)
		_step(sim, windup + 2)
		_check(b.hp == 100.0, "%s : touché hors de portée à l'impact" % key)


func _test_guard() -> void:
	for key: String in MELEE:
		var stats: Dictionary = Rules.WEAPONS[key]
		# [arme du défenseur, bouclier, part qui passe, facteur de perte]
		var guards: Array = [["sword", 1, 0.2, 0.7], ["sword", 2, 0.1, 0.5], ["spear", 2,
				Rules.WEAPONS.spear.leak, 1.0]]
		for own: String in MELEE:
			guards.append([own, 0, Rules.WEAPONS[own].leak, 1.0])
		for g: Array in guards:
			var sim := _pair(key, g[0], g[1])
			var b := sim.fighters[1]
			b.intent.block = true
			_step(sim, 10)
			b.stamina = 100.0
			_swing(sim)
			var passing: float = stats.damage * g[2]
			var lost: float = stats.damage * stats.crush * g[3] + _upkeep(key)
			_check(is_equal_approx(100.0 - b.hp, passing) and is_equal_approx(100.0 - b.stamina, lost),
					"%s contre %s/%d : %.2f dégâts, %.2f d'endurance (au lieu de %.2f, %.2f)" % [
					key, g[0], g[1], 100.0 - b.hp, 100.0 - b.stamina, passing, lost])
	for angle: float in [59.0, -59.0, 61.0, -61.0]:
		var sim := _pair("sword", "sword", 1, angle)
		var b := sim.fighters[1]
		b.intent.block = true
		_step(sim, 10)
		_swing(sim)
		var covered := absf(angle) < 60.0
		_check(is_equal_approx(100.0 - b.hp, 28.0 * (0.2 if covered else 1.0)),
				"garde à %.0f° : %.1f dégâts" % [angle, 100.0 - b.hp])
	# Flèches : arrêtées par un bouclier seulement.
	for key: String in ["bow", "crossbow"]:
		for shield in 3:
			var sim := _pair(key, "sword", shield, 0.0, 6.0)
			var b := sim.fighters[1]
			b.intent.block = true
			_step(sim, 10)
			b.stamina = 100.0
			_swing(sim)
			var passing: float = Rules.WEAPONS[key].damage if shield == 0 else 0.0
			_check(is_equal_approx(100.0 - b.hp, passing),
					"%s contre bouclier %d : %.1f dégâts" % [key, shield, 100.0 - b.hp])
			var lost: float = _upkeep(key) + (Rules.ARROW_SHIELD_DRAIN if shield > 0 else 0.0)
			_check(is_equal_approx(100.0 - b.stamina, lost), "%s contre bouclier %d : %.1f d'endurance" % [
					key, shield, b.stamina])
	# L'arc ne garde pas, et le bouclier est alors au dos.
	var sim := _pair("sword", "bow", 2)
	sim.fighters[1].intent.block = true
	_step(sim, 10)
	_swing(sim)
	_check(not sim.fighters[1].guard and sim.fighters[1].hp == 72.0, "garde avec un arc")
	# L'armure réduit ce qui passe.
	sim = _pair("sword", "sword", 1)
	sim.fighters[1].armor = 3
	sim.fighters[1].intent.block = true
	_step(sim, 10)
	_swing(sim)
	_check(is_equal_approx(100.0 - sim.fighters[1].hp, 28.0 * 0.2 * 0.5), "garde et armure : %.2f" % [
			100.0 - sim.fighters[1].hp])
	# Bris au 3e coup de hache, au 6e d'épée.
	for case: Array in [["axe", 3], ["sword", 5]]:
		sim = _pair(case[0], "sword", 1)
		var b := sim.fighters[1]
		b.intent.block = true
		_step(sim, 10)
		var broke_at := 0
		for n in range(1, 8):
			var hp := b.hp
			_events.clear()
			_swing(sim)
			if _events.any(func(e: Dictionary) -> bool: return e.t == "blocked" and e.broken):
				broke_at = n
				_check(is_equal_approx(hp - b.hp, Rules.WEAPONS[case[0]].damage) and b.stamina == 0.0
						and b.stagger_left > 0.9 and not b.guard, "%s : effet du bris" % case[0])
				break
			_step(sim, _ticks_of(Rules.WEAPONS[case[0]].cooldown) - 12)
		_check(broke_at == case[1], "%s : garde brisée au coup %d" % [case[0], broke_at])
	# Trêve : ni dégât, ni perte.
	sim = _pair("sword", "sword", 1)
	sim.tick = 100
	sim.fighters[1].intent.block = true
	_step(sim, 10)
	sim.fighters[1].stamina = 100.0
	_swing(sim)
	_check(sim.fighters[1].hp == 100.0
			and is_equal_approx(sim.fighters[1].stamina, 100.0 - _upkeep("sword"))
			and _count("blocked") == 0, "garde pendant la trêve")


## Impact `delay` secondes après l'appui ; `rest` : durée du relâchement d'avant.
func _parry_case(delay: float, rest: float, weapon := "axe", shield := 1) -> Array:
	var ranged: bool = Rules.WEAPONS[weapon].speed > 0.0
	var sim := _pair(weapon, "sword", shield, 0.0, 1.2 if not ranged else 2.0)
	var a := sim.fighters[0]
	var b := sim.fighters[1]
	b.intent.block = true
	_step(sim, 2)
	b.intent.block = false
	var windup := _ticks_of(Rules.WEAPONS[weapon].windup)
	var before := _ticks_of(delay)
	var released := _ticks_of(rest)
	# L'appui tombe `before` tics avant l'impact, après `released` tics relâché.
	var lead := maxi(windup - before, released)
	var depart := lead - (windup - before)
	b.stamina = 50.0
	b.stamina_wait = 10.0
	var held := 0 # tics de garde, chacun usant un peu d'endurance
	for t in lead + before + 1:
		b.intent.block = t < lead - released or t >= lead
		held += int(b.intent.block)
		a.intent.attack = t == depart
		_step(sim)
	var parried := _events.any(func(e: Dictionary) -> bool: return e.t == "blocked" and e.parry)
	return [parried, b.hp, b.stamina + held * Rules.GUARD_UPKEEP * Rules.TICK, a.stagger_left]


func _test_parry() -> void:
	var r := _parry_case(0.1, 0.5)
	_check(r[0] and r[1] == 100.0 and is_equal_approx(r[2], 65.0) and r[3] > 0.7,
			"parade à 0,10 s : %s" % [r])
	r = _parry_case(0.0, 0.6)
	_check(r[0], "parade à l'appui : %s" % [r])
	r = _parry_case(0.15, 0.5)
	_check(not r[0] and r[1] < 100.0 and r[3] == 0.0, "parade à 0,15 s : %s" % [r])
	r = _parry_case(0.1, 0.45)
	_check(not r[0], "parade après 0,45 s relâché : %s" % [r])
	# Flèche : parée avec un bouclier, sans faire vaciller le tireur.
	var sim := _pair("crossbow", "sword", 1, 0.0, 2.0)
	var a := sim.fighters[0]
	var b := sim.fighters[1]
	b.stamina = 50.0
	b.stamina_wait = 10.0
	a.intent.attack = true
	b.intent.block = true
	_step(sim)
	a.intent.attack = false
	_step(sim, 2)
	_check(_events.any(func(e: Dictionary) -> bool: return e.t == "blocked" and e.parry)
			and b.hp == 100.0 and is_equal_approx(b.stamina, 65.0 - 3.0 * Rules.GUARD_UPKEEP * Rules.TICK)
			and a.stagger_left == 0.0,
			"flèche parée : %.0f PV, %.0f, vacillement %.2f" % [b.hp, b.stamina, a.stagger_left])
	# Deux coups au même tic : même résultat en inversant les numéros.
	var results := []
	for order: Array in [[0, 1], [1, 0]]:
		sim = _arena()
		a = sim.fighters[order[0]]
		b = sim.fighters[order[1]]
		for f: Fighter in [a, b]:
			_give(f, "sword", 0, 1)
		_put(sim, a, 30.0, LINE_Z)
		_put(sim, b, 31.2, LINE_Z)
		a.intent.aim = Vector3.RIGHT
		b.intent.aim = Vector3.LEFT
		a.intent.attack = true
		b.intent.attack = true
		_step(sim)
		a.intent.attack = false
		b.intent.attack = false
		_step(sim, 5)
		results.append([a.hp, b.hp, a.stamina, b.stamina])
	_check(results[0] == results[1] and results[0][0] == 72.0 and results[0][1] == 72.0,
			"coups simultanés : %s / %s" % [results[0], results[1]])


## Endurance usée par la garde pendant un _swing avec cette arme.
func _upkeep(weapon: String) -> float:
	var stats: Dictionary = Rules.WEAPONS[weapon]
	var ticks := 1 + _ticks_of(stats.windup) + (4 if stats.speed > 0.0 else 0) \
			+ (_ticks_of(Rules.DRAW_FULL) if weapon == "bow" else 0)
	return ticks * Rules.GUARD_UPKEEP * Rules.TICK


## Garde tenue : pas de vacillement en boucle, ni de garde relevée sans nouvel appui.
func _test_held_guard() -> void:
	# Hache répétée contre une garde jamais relâchée.
	var sim := _pair("axe", "sword", 1)
	var a := sim.fighters[0]
	var b := sim.fighters[1]
	b.intent.block = true
	a.intent.attack = true
	var breaks := 0
	var staggers := 0
	var was := false
	for t in 200:
		a.stamina = Rules.MAX_STAMINA
		b.hp = 100.0
		_events.clear()
		_step(sim)
		breaks += int(_events.any(func(e: Dictionary) -> bool: return e.t == "blocked" and e.broken))
		staggers += int(b.stagger_left > 0.0 and not was)
		was = b.stagger_left > 0.0
	_check(breaks == 1 and staggers == 1 and not b.guard,
			"garde tenue, hache répétée : %d bris, %d vacillement(s)" % [breaks, staggers])
	# Nouvel appui avec trop peu d'endurance : la garde reste basse.
	a.intent.attack = false
	_step(sim, 20)
	b.intent.block = false
	_step(sim)
	b.stamina = Rules.GUARD_REARM - 5.0
	b.stamina_wait = 10.0
	b.intent.block = true
	_step(sim, 2)
	_check(not b.guard, "garde relevée sous le seuil")
	b.stamina = Rules.GUARD_REARM
	_step(sim)
	_check(b.guard, "garde non relevée après un nouvel appui")
	# Tenue à bout d'endurance : elle tombe et ne remonte pas seule.
	b.stamina = 0.3
	b.stamina_wait = 0.0
	_step(sim, 2)
	_check(not b.guard and b.stagger_left == 0.0, "garde tenue sans endurance")
	_step(sim, 60)
	_check(not b.guard and b.stamina > Rules.GUARD_REARM, "garde remontée sans nouvel appui")
	# Second bris dans les 1,5 s : la garde tombe, sans vacillement.
	sim = _pair("axe", "sword", 1)
	b = sim.fighters[1]
	b.intent.block = true
	_step(sim, 10)
	b.steady_until = sim.time + Rules.STAGGER_REST
	b.stamina = 25.0
	_events.clear()
	_swing(sim)
	_check(_events.any(func(e: Dictionary) -> bool: return e.t == "blocked" and e.broken)
			and b.stagger_left == 0.0 and not b.guard, "second vacillement avant 1,5 s")


func _test_stagger() -> void:
	var sim := _pair("sword", "sword")
	var a := sim.fighters[0]
	a.stagger_left = 0.8
	a.bandages = 1
	a.hp = 50.0
	a.intent.attack = true
	a.intent.block = true
	a.intent.roll = true
	a.intent.heal = true
	a.intent.slot = 1
	_step(sim, 10)
	_check(_count("attack") + _count("roll") == 0 and not a.guard and a.heal_left == 0.0
			and a.active_slot == 0 and a.bandages == 1, "geste accepté en vacillant")
	a.intent.attack = false
	_step(sim, 8)
	_check(a.active_slot == 1, "l'échange demandé n'attend pas la fin du vacillement")


func _test_roll() -> void:
	var sim := _arena()
	var bot := sim.fighters[4]
	bot.awake = true
	_put(sim, bot, 0.0, LINE_Z)
	bot.intent.roll = true
	bot.intent.roll_dir = Vector3.RIGHT
	sim.fighters[0].pos = bot.pos + Vector3(-20, 0, 0) # reste éveillé
	bot.hp = 50.0
	bot.bandages = 1
	bot.heal_left = 2.0
	_step(sim, 15)
	_check(absf(bot.pos.x - 4.05) < 0.01, "roulade : %.2f m" % bot.pos.x)
	_check(bot.heal_left == 0.0 and bot.bandages == 1 and is_equal_approx(bot.stamina, 75.0),
			"roulade : soin ou coût (%.1f)" % bot.stamina)
	# Sans direction : en arrière de la visée.
	_put(sim, bot, 0.0, LINE_Z)
	bot.stamina = 100.0
	bot.intent.aim = Vector3.RIGHT
	bot.intent.roll = true
	bot.intent.roll_dir = Vector3.ZERO
	_step(sim, 12)
	_check(bot.pos.x < -3.9, "roulade en arrière : %.2f m" % bot.pos.x)
	# Un mur l'arrête.
	bot.stamina = 100.0
	_put(sim, bot, 52.0, 30.0)
	bot.intent.roll = true
	bot.intent.roll_dir = Vector3.RIGHT
	_step(sim, 12)
	_check(sim.ground.is_free(bot.pos.x, bot.pos.z) and bot.pos.x < 54.0 and bot.pos.z == 30.0,
			"roulade à travers le mur : %s" % bot.pos)
	# Intouchable à 0,25 s, touché à 0,35 s.
	for case: Array in [[0.25, false], [0.35, true]]:
		sim = _pair("sword", "fists")
		var a := sim.fighters[0]
		var b := sim.fighters[1]
		var impact := _ticks_of(case[0])
		var windup := _ticks_of(Rules.WEAPONS.sword.windup)
		for t in impact + 1:
			b.intent.roll = t == 0
			b.intent.roll_dir = Vector3.BACK
			a.intent.attack = t == impact - windup
			_put(sim, b, 31.2, LINE_Z) # sur place : seule l'invulnérabilité est jugée
			_step(sim)
		_check((b.hp < 100.0) == case[1], "roulade, impact à %.2f s : %.0f PV" % [case[0], b.hp])
	# La flèche continue à travers ; la brume touche.
	sim = _pair("bow", "fists", 0, 0.0, 5.0)
	var target := sim.fighters[1]
	var behind := sim.fighters[2]
	_put(sim, behind, 37.0, LINE_Z)
	target.roll_left = Rules.ROLL_SECONDS
	target.roll_dir = Vector3.ZERO
	sim.fighters[0].intent.attack = true
	_step(sim, 1 + _hold_ticks(sim.fighters[0]))
	sim.fighters[0].intent.attack = false
	target.roll_left = Rules.ROLL_SECONDS # encore en roulade quand la flèche passe
	_step(sim, 4)
	_check(target.hp == 100.0 and behind.hp == 70.0, "flèche et roulade : %.0f et %.0f PV" % [
			target.hp, behind.hp])
	sim = _arena()
	var lost := sim.fighters[0]
	lost.pos = Vector3(0, 0, 1100)
	lost.roll_left = Rules.ROLL_SECONDS
	_step(sim, 3)
	_check(lost.hp < 100.0, "la brume épargne une roulade")
	# Demandée trop tôt : gardée 0,25 s, puis oubliée.
	for case: Array in [[0.2, 1], [0.3, 0]]:
		sim = _arena()
		var a := sim.fighters[0]
		a.recover_left = case[0] + Rules.TICK
		a.intent.roll = true
		_step(sim, 12)
		_check(_count("roll") == case[1], "roulade gardée, geste de %.1f s : %d" % [case[0], _count("roll")])
	# Impossible en l'air.
	sim = _arena()
	sim.fighters[0].pos.y += 3.0
	sim.fighters[0].intent.roll = true
	_step(sim)
	_check(_count("roll") == 0, "roulade en l'air")


func _test_swap() -> void:
	var sim := _arena()
	var a := sim.fighters[0]
	a.weapons = ["crossbow", "sword"]
	a.arrows = 5
	_put(sim, a, 30.0, LINE_Z)
	a.intent.attack = true
	_step(sim)
	a.intent.attack = false
	_step(sim, 4)
	a.intent.slot = 1
	_step(sim)
	_check(a.weapon() == "sword" and a.cooldown == 0.0 and a.stowed_cooldown > 2.0,
			"délais séparés : %.2f et %.2f" % [a.cooldown, a.stowed_cooldown])
	a.intent.attack = true
	a.intent.block = true
	_step(sim, 5)
	_check(_count("attack") == 1 and not a.guard, "attaque ou garde pendant l'échange")
	_step(sim)
	_check(_count("attack") == 2, "échange de plus de 0,3 s")
	a.intent.attack = false
	a.intent.block = false
	# Demandé pendant un élan : après la reprise, et le coup part.
	a.intent.slot = 0
	_step(sim)
	_check(a.weapon() == "sword", "échange pendant un élan")
	_step(sim, 12)
	_check(a.weapon() == "crossbow", "échange oublié")
	var left := a.cooldown
	_check(left > 0.0 and left < 2.6 - 1.0, "délai rangé non écoulé : %.2f" % left)
	# Deux arbalètes partagent le plus long des délais.
	sim = _arena()
	a = sim.fighters[0]
	a.weapons = ["crossbow", "crossbow"]
	a.arrows = 5
	a.intent.attack = true
	_step(sim)
	a.intent.attack = false
	_step(sim, 4)
	a.intent.slot = 1
	_step(sim)
	a.intent.attack = true
	_step(sim, 20)
	_check(_count("attack") == 1 and a.arrows == 4, "deux arbalètes : %d tirs" % _count("attack"))


func _test_shield_loot() -> void:
	var sim := _arena()
	var a := sim.fighters[0]
	_put(sim, a, 30.0, LINE_Z)
	var take := func(level: int) -> int:
		var id := sim.add_loot("shield", "", level, a.pos + Vector3(1, 0, 0))
		a.intent.pickup = id
		sim.step()
		return id
	take.call(1)
	_check(a.shield == 1 and sim.loot.is_empty(), "bouclier non ramassé")
	take.call(2)
	_check(a.shield == 2 and sim.loot.size() == 1 and sim.loot.values()[0].amount == 1,
			"bouclier non remplacé")
	for id in sim.loot.keys():
		sim.remove_loot(id)
	var weak: int = take.call(1)
	_check(a.shield == 2 and sim.loot.has(weak), "bouclier moins bon pris")
	sim.remove_loot(weak)
	var b := sim.fighters[1]
	_give(b, "sword")
	_put(sim, b, 31.0, LINE_Z)
	b.intent.aim = Vector3.LEFT
	a.hp = 1.0
	b.intent.attack = true
	_step(sim, 8)
	_check(not a.alive and a.shield == 0 and sim.loot.values().any(func(l: Dictionary) -> bool:
			return l.kind == "shield" and l.amount == 2), "bouclier non lâché à la mort")
	# Dans la partie : aucun bouclier près d'un départ, fer seul dans la cour.
	var full := MatchSim.new()
	full.setup(_data, _match_seed, 0)
	var shields := 0
	for item: Dictionary in full.loot.values():
		if item.kind != "shield":
			continue
		shields += 1
		_check(item.amount == 1 or item.amount == 2, "niveau de bouclier %d" % item.amount)
		if Vector2(item.pos.x, item.pos.z).length() < 46.0:
			_check(item.amount == 2, "bouclier de bois dans la cour")
	_check(shields > 0, "aucun bouclier sur l'île")


## Un bot endormi qui se bat avance à chaque tic.
func _test_engaged() -> void:
	var sim := _arena()
	var a := sim.fighters[4]
	var b := sim.fighters[5]
	_put(sim, a, 30.0, LINE_Z)
	_put(sim, b, 33.0, LINE_Z)
	for f in sim.fighters:
		if f.human:
			f.pos = Vector3(900, 0, 900)
			f.hp = 100000.0
	_step(sim, 2)
	_check(not a.awake, "bot resté éveillé")
	_give(a, "sword")
	a.intent.attack = true
	_step(sim, 4)
	a.intent.attack = false
	var full := 0
	for k in 20:
		full += int(sim.step_dt(a) == Rules.TICK and sim.step_dt(b) == Rules.TICK)
		_step(sim)
	_check(full == 20, "bots engagés : %d tics pleins sur 20" % full)
	_step(sim, 60)
	full = 0
	for k in 20:
		full += int(sim.step_dt(a) > 0.0)
		_step(sim)
	_check(full == 5, "bot toujours engagé après 3 s : %d tours sur 20" % full)


## Direction de flèche d'un tir de a, visée horizontale, en marchant ou non.
func _shot_dir(moving: bool, aiming: bool) -> Vector3:
	var sim := _pair("bow", "fists", 0, 0.0, 5.0)
	var a := sim.fighters[0]
	a.intent.move_dir = Vector3.BACK if moving else Vector3.ZERO
	a.intent.block = aiming
	a.intent.attack = true
	_step(sim, 1 + _hold_ticks(a))
	_check(a.aiming == aiming and not a.guard, "visée : %s, garde %s" % [a.aiming, a.guard])
	a.intent.attack = false
	_step(sim)
	for e in _events:
		if e.t == "arrow":
			return e.dir
	_check(false, "aucune flèche")
	return Vector3.ZERO


func _test_aim() -> void:
	var true_dir := Rules.zeroed(Vector3.RIGHT, Rules.WEAPONS.bow.speed)
	_check(_shot_dir(false, false).is_equal_approx(true_dir), "tir à l'arrêt dévié")
	_check(_shot_dir(true, true).is_equal_approx(true_dir), "tir visé en marchant dévié")
	var loose := _shot_dir(true, false)
	_check(not loose.is_equal_approx(true_dir)
			and loose.angle_to(true_dir) <= deg_to_rad(Rules.HIP_SPREAD) * 1.5,
			"écart en marchant : %s" % loose)
	_check(Rules.move_speed(true, false, false, false, false, true) == Rules.AIM_SPEED,
			"vitesse en visée")
	var sim := _pair("sword")
	var a := sim.fighters[0]
	a.intent.block = true
	_step(sim)
	_check(a.guard and not a.aiming, "l'épée doit garder, pas viser")


## Dégâts d'un coup de a vers un point à `height` des pieds de la cible, et drapeau tête.
func _head_case(weapon: String, height: float, side := 0.0, dist := 1.5) -> Array:
	_events.clear()
	var sim := _pair(weapon, "fists", 0, 0.0, dist)
	var a := sim.fighters[0]
	var b := sim.fighters[1]
	var from := a.pos + Vector3.UP * Rules.SHOT_HEIGHT
	a.intent.aim = (b.pos + Vector3(0, height, side) - from).normalized()
	_swing(sim)
	var head := false
	for e in _events:
		if e.t == "hurt":
			head = e.get("head", false)
	return [Rules.MAX_HP - b.hp, head]


func _test_head() -> void:
	for weapon: String in ["sword", "bow"]:
		var damage: float = Rules.WEAPONS[weapon].damage
		var factor: float = Rules.HEAD_ARROW if weapon == "bow" else Rules.HEAD_MELEE
		var dist := 6.0 if weapon == "bow" else 1.5
		var body := _head_case(weapon, 1.1, 0.0, dist)
		var head := _head_case(weapon, 1.7, 0.0, dist)
		_check(is_equal_approx(body[0], damage) and not body[1], "%s au corps : %s" % [weapon, body])
		_check(is_equal_approx(head[0], damage * factor) and head[1],
				"%s à la tête : %s" % [weapon, head])
		var over := _head_case(weapon, 2.15, 0.0, dist)
		_check(not over[1], "%s au-dessus de la tête : %s" % [weapon, over])
	var beside := _head_case("bow", 1.7, 0.5, 6.0)
	_check(beside[0] > 0.0 and not beside[1], "flèche à côté de la tête : %s" % [beside])


## Tir de a vers l'est, à vide : la flèche suit la courbe et le zéro tient à 15 m.
func _test_ballistics() -> void:
	for key: String in ["bow", "crossbow"]:
		var speed: float = Rules.WEAPONS[key].speed
		var dir := Rules.zeroed(Vector3.RIGHT, speed)
		var t := Rules.ARROW_ZERO / (dir.x * speed)
		_check(absf(Rules.arrow_point(Vector3.ZERO, dir, speed, t).y) < 0.02, "zéro : %s" % key)
		t = 40.0 / (dir.x * speed)
		var drop := Rules.arrow_point(Vector3.ZERO, dir, speed, t).y
		_check(drop < -0.5, "chute à 40 m : %s, %.2f m" % [key, drop])
		_check(Rules.unzeroed(dir, speed).angle_to(Vector3.RIGHT) < 0.002, "zéro inverse : %s" % key)
		var pitch := Rules.launch_pitch(40.0, 1.0, speed)
		t = 40.0 / (cos(pitch) * speed)
		var up := Rules.arrow_point(Vector3.ZERO, Vector3(cos(pitch), sin(pitch), 0), speed, t).y
		_check(absf(up - 1.0) < 0.01, "hauteur de départ : %s, %.2f" % [key, up])
	# Une cible à 40 m : manquée en visant droit sur elle, touchée en visant plus haut.
	for raise: bool in [false, true]:
		var sim := _pair("crossbow", "fists", 0, 0.0, 22.0)
		var a := sim.fighters[0]
		var b := sim.fighters[1]
		_put(sim, a, -20.0, LINE_Z)
		_put(sim, b, 20.0, LINE_Z)
		var aim := b.pos + Vector3.UP * (0.8 if not raise else 2.7) - a.pos - Vector3.UP * Rules.SHOT_HEIGHT
		a.intent.aim = aim.normalized()
		_swing(sim)
		_step(sim, 30)
		_check((b.hp < 100.0) == raise, "carreau à 40 m, visée %s : %.0f PV" % [
				"relevée" if raise else "droite", b.hp])


## Arc bandé « ticks » tics puis relâché : [vitesse de la flèche, dégâts à 4 m].
func _charge_case(ticks: int) -> Array:
	_events.clear()
	var sim := _pair("bow", "fists", 0, 0.0, 4.0)
	var a := sim.fighters[0]
	a.intent.attack = true
	_step(sim, ticks)
	_check(_count("arrow") == 0 and a.draw >= 0.0, "flèche partie avant le relâchement")
	a.intent.attack = false
	_step(sim, 8)
	var speed := 0.0
	for e in _events:
		if e.t == "arrow":
			speed = e.speed
	return [speed, Rules.MAX_HP - sim.fighters[1].hp]


func _test_charge() -> void:
	var weak := _charge_case(1)
	var half := _charge_case(1 + _ticks_of((Rules.DRAW_MIN + Rules.DRAW_FULL) * 0.5))
	var full := _charge_case(1 + _ticks_of(Rules.DRAW_FULL))
	var over := _charge_case(1 + _ticks_of(Rules.DRAW_FULL * 2.0))
	_check(is_equal_approx(weak[0], Rules.BOW_WEAK.speed)
			and is_equal_approx(weak[1], Rules.BOW_WEAK.damage), "tir sans bander : %s" % [weak])
	_check(half[0] > weak[0] and half[0] < full[0] and half[1] > weak[1] and half[1] < full[1],
			"demi-puissance : %s" % [half])
	_check(is_equal_approx(full[0], Rules.WEAPONS.bow.speed)
			and is_equal_approx(full[1], Rules.WEAPONS.bow.damage) and over == full,
			"pleine puissance : %s puis %s" % [full, over])
	# L'arbalète part au clic.
	var sim := _pair("crossbow")
	sim.fighters[0].intent.attack = true
	_step(sim)
	_check(_count("arrow") == 1 and sim.fighters[0].draw < 0.0, "l'arbalète se bande")
	# Roulade, échange et vacillement : l'arc retombe sans tirer.
	for cause: String in ["roll", "swap", "stagger", "lower"]:
		sim = _pair("bow")
		var a := sim.fighters[0]
		a.intent.attack = true
		_step(sim, 10)
		match cause:
			"roll":
				a.intent.roll = true
			"swap":
				a.intent.slot = 1
			"stagger":
				sim._stagger(a, 0.5)
			"lower":
				a.intent.lower = true
		a.intent.attack = cause != "lower"
		_step(sim)
		_check(a.draw < 0.0 and a.arrows == 10 and _count("arrow") == 0, "arc bandé et %s" % cause)
	# Tenir trop longtemps épuise et fait retomber l'arc.
	sim = _pair("bow")
	var tired := sim.fighters[0]
	tired.intent.attack = true
	_step(sim, 1)
	tired.stamina = 3.0
	_step(sim, _ticks_of(Rules.DRAW_FULL) + 15)
	_check(tired.draw < 0.0 and tired.arrows == 10 and _count("arrow") == 0, "arc tenu sans endurance")


## Distance parcourue en 1 s par un bot qui regarde « look » et marche vers l'est.
func _walk_case(look: Vector3, run: bool, weapon := "sword", attack := false) -> float:
	var sim := _arena()
	var bot := sim.fighters[4]
	bot.awake = true
	_give(bot, weapon, 5)
	_put(sim, bot, 0.0, LINE_Z)
	bot.intent.move_dir = Vector3.RIGHT
	bot.intent.aim = look
	bot.intent.run = run
	bot.intent.attack = attack
	_step(sim, 20)
	return bot.pos.x


func _test_backpedal() -> void:
	for run: bool in [false, true]:
		var full := _walk_case(Vector3.RIGHT, run)
		var side := _walk_case(Vector3.FORWARD, run)
		var back := _walk_case(Vector3.LEFT, run)
		_check(absf(side / full - Rules.SIDE_FACTOR) < 0.01 and absf(back / full - Rules.BACK_FACTOR) < 0.01,
				"recul : devant %.2f, côté %.2f, arrière %.2f" % [full, side, back])
	var drawn := _walk_case(Vector3.LEFT, true, "bow", true)
	# Le premier tic, arc pas encore bandé, se fait à la course.
	drawn -= (Rules.RUN_SPEED - Rules.DRAW_SPEED) * Rules.BACK_FACTOR * Rules.TICK
	_check(absf(drawn - Rules.DRAW_SPEED * Rules.BACK_FACTOR) < 0.1, "recul arc bandé : %.2f m" % drawn)
	# Qui court après un archer qui recule le rattrape vite.
	_check(Rules.RUN_SPEED - Rules.DRAW_SPEED * Rules.BACK_FACTOR > 5.0, "l'archer n'est pas rattrapé")
	# Le serveur le vérifie pour les humains : reculer à pleine course est refusé.
	for case: Array in [[1.0, true], [Rules.BACK_FACTOR, false]]:
		var sim := _arena()
		var a := sim.fighters[0]
		_put(sim, a, -30.0, LINE_Z)
		a.intent.aim = Vector3.LEFT
		var refusals := 0
		a.intent.run = true
		for k in 60:
			a.intent.has_claim = true
			a.intent.claim = a.pos + Vector3(Rules.RUN_SPEED * Rules.TICK * float(case[0]), 0, 0)
			_step(sim)
			refusals += int(1 in sim.refused)
		_check((refusals > 10) == case[1], "recul à %.1f fois la course : %d refus" % [case[0], refusals])
	# Ni en annonçant un petit saut puis une descente sur terrain plat.
	var sim := _arena()
	var a := sim.fighters[0]
	_put(sim, a, -30.0, LINE_Z)
	a.intent.aim = Vector3.LEFT
	a.intent.run = true
	var refusals := 0
	for k in 60:
		a.intent.has_claim = true
		# Un tic on monte sur place, le suivant on recule en redescendant d'autant.
		var step := Vector3(0, 0.6, 0) if k % 2 == 0 \
				else Vector3(Rules.RUN_SPEED * Rules.TICK * 1.8, -0.6, 0)
		a.intent.claim = a.pos + step
		_step(sim)
		refusals += int(1 in sim.refused)
	_check(refusals > 10, "recul en zigzag de hauteur : %d refus" % refusals)


## Courir use, à zéro on marche jusqu'à RUN_REARM, bots comme humains.
func _test_breath() -> void:
	var sim := _arena()
	var bot := sim.fighters[4]
	bot.awake = true
	_put(sim, bot, -30.0, LINE_Z)
	bot.stamina = Rules.RUN_DRAIN
	bot.intent.run = true
	bot.intent.move_dir = Vector3.RIGHT
	bot.intent.aim = Vector3.RIGHT
	var x := bot.pos.x
	_step(sim, 20)
	_check(bot.winded and bot.stamina == 0.0 and absf(bot.pos.x - x - Rules.RUN_SPEED) < 0.5,
			"course jusqu'à zéro : %.2f m, %.2f" % [bot.pos.x - x, bot.stamina])
	x = bot.pos.x
	_step(sim, 10)
	_check(bot.winded and absf(bot.pos.x - x - Rules.WALK_SPEED * 0.5) < 0.05,
			"essoufflé, il court encore : %.2f m en 0,5 s" % (bot.pos.x - x))
	# 0,8 s d'attente puis RUN_REARM à 25/s : on marche, puis on recourt.
	_step(sim, 30)
	_check(not bot.winded, "souffle pas revenu : %.1f" % bot.stamina)
	x = bot.pos.x
	var before := bot.stamina
	_step(sim, 10)
	_check(absf(bot.pos.x - x - Rules.RUN_SPEED * 0.5) < 0.05
			and is_equal_approx(before - bot.stamina, Rules.RUN_DRAIN * 0.5), "ne recourt pas")
	# Sans avancer plus vite que la marche, rien n'est dépensé.
	for field: String in ["run", "move_dir"]:
		bot.stamina = 50.0
		bot.stamina_wait = 0.0
		bot.intent.run = field != "run"
		bot.intent.move_dir = Vector3.ZERO if field == "move_dir" else Vector3.RIGHT
		_step(sim, 10)
		_check(bot.stamina > 50.0, "dépense sans course (%s)" % field)
	# Un humain essoufflé, ou qui ne demande pas la course, ne va pas plus vite que la marche.
	for case: Array in [[true, true, true], [false, false, true], [true, false, false]]:
		sim = _arena()
		var a := sim.fighters[0]
		_put(sim, a, -30.0, LINE_Z)
		a.intent.aim = Vector3.RIGHT
		a.intent.run = case[0]
		a.intent.move_dir = Vector3.RIGHT
		if case[1]:
			a.stamina = 0.0
		var refusals := 0
		for k in 30:
			a.intent.has_claim = true
			a.intent.claim = a.pos + Vector3(Rules.RUN_SPEED * Rules.TICK, 0, 0)
			_step(sim)
			refusals += int(1 in sim.refused)
		_check((refusals > 5) == case[2], "demande %s, à bout %s : %d refus" % [case[0], case[1], refusals])
	# Qui rattrape un archer à 40 m garde de quoi rouler et frapper deux fois.
	var closing := Rules.RUN_SPEED - Rules.DRAW_SPEED
	_check(Rules.MAX_STAMINA - 40.0 / closing * Rules.RUN_DRAIN
			>= Rules.ROLL_COST + 2.0 * float(Rules.WEAPONS.sword.cost), "la poursuite épuise trop")
	# Les bots gardent une réserve en route et au combat, pas devant la brume.
	var brain := BotBrain.new()
	brain.f = Fighter.new()
	brain._run = true
	for case: Array in [[BotBrain.Mode.TRAVEL, 40.0, false], [BotBrain.Mode.FIGHT, 40.0, false],
			[BotBrain.Mode.FIGHT, 90.0, true], [BotBrain.Mode.MIST, 1.0, true],
			[BotBrain.Mode.FLEE, 1.0, true]]:
		brain.mode = case[0]
		brain.f.stamina = case[1]
		_check(brain._sprints() == case[2], "bot, mode %d à %.0f d'endurance" % [case[0], case[1]])


func _test_hurt_pace() -> void:
	_check(Rules.hurt_pace(Rules.MAX_HP) == 1.0 and Rules.hurt_pace(Rules.HURT_BELOW) == 1.0
			and is_equal_approx(Rules.hurt_pace(0.0), Rules.HURT_SLOWEST)
			and Rules.hurt_pace(20.0) < Rules.hurt_pace(50.0), "ralentissement du blessé")
	var sim := _arena()
	var bot := sim.fighters[4]
	bot.awake = true
	_put(sim, bot, -30.0, LINE_Z)
	bot.hp = 30.0
	bot.intent.run = true
	bot.intent.move_dir = Vector3.RIGHT
	bot.intent.aim = Vector3.RIGHT
	var x := bot.pos.x
	_step(sim, 20)
	_check(absf(bot.pos.x - x - Rules.RUN_SPEED * Rules.hurt_pace(30.0)) < 0.05,
			"bot blessé : %.2f m en 1 s" % (bot.pos.x - x))
	# Le serveur le vérifie : à pleine vitesse, un blessé est corrigé.
	for case: Array in [[1.0, true], [Rules.HURT_SLOWEST, false]]:
		sim = _arena()
		var a := sim.fighters[0]
		_put(sim, a, -30.0, LINE_Z)
		a.hp = 1.0
		a.intent.aim = Vector3.RIGHT
		a.intent.run = true
		var refusals := 0
		for k in 100:
			a.intent.has_claim = true
			a.intent.claim = a.pos + Vector3(Rules.RUN_SPEED * Rules.TICK * float(case[0]) * 1.1, 0, 0)
			_step(sim)
			refusals += int(1 in sim.refused)
		_check((refusals > 0) == case[1], "blessé à %.2f fois la course : %d refus" % [case[0], refusals])


## Un coup d'épée de a sur b (sans armure), et les PV qu'il lui retire.
func _hurt_by_swing(sim: MatchSim) -> float:
	var b := sim.fighters[1]
	b.hp = Rules.MAX_HP
	_swing(sim)
	return Rules.MAX_HP - b.hp


## Face à face, corps compris.
func _facing(weapon: String) -> MatchSim:
	var sim := _pair(weapon)
	sim.fighters[0].heading = -PI * 0.5
	sim.fighters[1].heading = PI * 0.5
	return sim


func _test_techniques() -> void:
	var base: float = Rules.WEAPONS.sword.damage
	var all := Techniques.TECHNIQUES
	# De face : rien. De dos : bonus. C'est le corps qui compte, pas la visée.
	var sim := _facing("sword")
	_check(is_equal_approx(_hurt_by_swing(sim), base), "de face, les dégâts de l'arme")
	sim = _facing("sword")
	sim.fighters[1].heading = -PI * 0.5
	_events.clear()
	_check(is_equal_approx(_hurt_by_swing(sim), base * all.back.damage), "coup dans le dos")
	_check(_events.any(func(e: Dictionary) -> bool: return e.t == "hurt" and e.get("tech") == "back"),
			"l'événement annonce la technique")
	# Enchaînement : le troisième coup d'affilée, puis la série repart.
	sim = _facing("sword")
	_hurt_by_swing(sim)
	_hurt_by_swing(sim)
	_check(is_equal_approx(_hurt_by_swing(sim), base * all.combo.damage), "troisième coup d'affilée")
	_check(is_equal_approx(_hurt_by_swing(sim), base), "la série repart après le coup d'enchaînement")
	# Trop lent : la série tombe.
	_hurt_by_swing(sim)
	_step(sim, _ticks_of(all.combo.window) + 2)
	_check(is_equal_approx(_hurt_by_swing(sim), base), "série trop vieille oubliée")
	# Un coup gardé rompt la série.
	sim = _facing("sword")
	_hurt_by_swing(sim)
	sim.fighters[1].intent.block = true
	_step(sim, _ticks_of(Rules.PARRY_WINDOW) + 4)
	_hurt_by_swing(sim)
	_check(sim.fighters[0].chain == 0, "un coup gardé rompt la série")
	# Une vraie parade ouvre la riposte, une seule fois.
	sim = _facing("sword")
	var a := sim.fighters[0]
	var b := sim.fighters[1]
	b.block_rest = 1.0
	a.intent.attack = true
	_step(sim, 1)
	a.intent.attack = false
	_step(sim, _ticks_of(Rules.WEAPONS.sword.windup) - 2)
	b.intent.block = true
	_events.clear()
	_step(sim, 4)
	_check(_events.any(func(e: Dictionary) -> bool: return e.t == "blocked" and e.parry), "parade")
	_check(Techniques.judge(sim.time, b, a) == "riposte", "riposte après parade")
	_check(Techniques.judge(sim.time, b, a) == "", "une seule riposte par parade")
	# Élan : en courant, plus fort et plus cher ; sans ce souffle, coup ordinaire.
	for enough: bool in [true, false]:
		sim = _facing("sword")
		a = sim.fighters[0]
		a.running = true
		a.cooldown = 0.0
		a.stamina = Rules.WEAPONS.sword.cost * (all.rush.cost if enough else 1.0)
		sim._start_attack(a)
		_check(a.swing == "sword" and a.swing_rush == enough, "coup d'élan selon le souffle")
	# Un coup de mêlée fait tomber l'arc bandé, sans perdre la flèche.
	sim = _pair("sword", "bow")
	b = sim.fighters[1]
	b.arrows = 3
	b.intent.attack = true
	_step(sim, 6)
	_check(b.draw >= 0.0, "l'arc est bandé")
	_swing(sim)
	_check(b.draw < 0.0 and b.arrows == 3, "le coup fait tomber l'arc, la flèche reste")


## Les armes laissées par les boss : ce que chacune fait de plus.
func _test_boss_prizes() -> void:
	# Neuvième lame : son propre bonus dans le dos.
	var ninth: Dictionary = Rules.WEAPONS.ninth_blade
	var sim := _facing("ninth_blade")
	_check(is_equal_approx(_hurt_by_swing(sim), ninth.damage), "neuvième lame, de face")
	sim = _facing("ninth_blade")
	sim.fighters[1].heading = -PI * 0.5
	_check(is_equal_approx(_hurt_by_swing(sim), ninth.damage * ninth.techniques.back), "neuvième lame, dans le dos")
	_check(ninth.techniques.back > Techniques.TECHNIQUES.back.damage, "neuvième lame sans avantage")
	# Hache d'obsidienne : l'armure protège moins.
	for key: String in ["obsidian_axe", "sword"]:
		sim = _facing(key)
		sim.fighters[1].armor = 3
		var share := _hurt_by_swing(sim) / float(Rules.WEAPONS[key].damage)
		var wanted := lerpf(Rules.ARMOR_FACTOR[3], 1.0, Rules.WEAPONS[key].get("pierce", 0.0))
		_check(is_equal_approx(share, wanted), "%s contre une armure : %.2f" % [key, share])
	# Épée aux ronces : la victime saigne, puis cela s'arrête ; elle peut se soigner pendant ce temps.
	var bleed: float = Rules.WEAPONS.thorn_sword.bleed
	sim = _facing("thorn_sword")
	var b := sim.fighters[1]
	var cut := _hurt_by_swing(sim)
	sim.fighters[0].pos.x -= 20.0
	_events.clear()
	_step(sim, _ticks_of(Wounds.BLEED_SECONDS) + 4)
	var lost: float = Rules.MAX_HP - b.hp
	_check(absf(lost - float(Rules.WEAPONS.thorn_sword.damage) - bleed) < 0.05 and cut < lost,
			"saignement : %.1f PV perdus en tout" % lost)
	_check(_count("hurt", b.id) == int(Wounds.BLEED_SECONDS) - 1 or _count("hurt", b.id) == int(Wounds.BLEED_SECONDS),
			"saignement annoncé %d fois" % _count("hurt", b.id))
	_check(_events.all(func(e: Dictionary) -> bool: return e.t != "hurt" or e.by == 0),
			"un saignement passe pour un coup")
	var hp := b.hp
	_step(sim, 40)
	_check(b.hp == hp and b.bleeding.is_empty(), "le saignement ne s'arrête pas")
	sim = _facing("thorn_sword")
	b = sim.fighters[1]
	b.supplies = {"bandage": 1}
	_hurt_by_swing(sim)
	sim.fighters[0].pos.x -= 20.0
	b.intent.heal = true
	_step(sim, _ticks_of(Rules.CONSUMABLES.bandage.seconds) + 2)
	_check(b.supplies.bandage == 0 and b.bleeding.is_empty(), "un bandage n'arrête pas le saignement")
	# La garde et l'armure amortissent aussi la plaie.
	for case: Array in [[2, 0, Rules.SHIELD_LEAK[2]], [0, 3, Rules.ARMOR_FACTOR[3]]]:
		sim = _pair("thorn_sword", "sword", case[0])
		b = sim.fighters[1]
		b.armor = case[1]
		b.intent.block = int(case[0]) > 0
		_step(sim, 12)
		_swing(sim)
		_check(is_equal_approx(float(b.bleeding.each) * Wounds.BLEED_SECONDS, bleed * float(case[2])),
				"saignement à travers bouclier %d et armure %d : %.1f PV" % [case[0], case[1],
				float(b.bleeding.each) * Wounds.BLEED_SECONDS])
	# Un coup gardé n'adoucit pas la plaie déjà ouverte.
	sim = _pair("thorn_sword", "sword", 2)
	b = sim.fighters[1]
	_swing(sim)
	var open: Dictionary = b.bleeding.duplicate()
	b.intent.block = true
	_step(sim, 9)
	_swing(sim)
	_check(_count("blocked", b.id) == 1 and b.bleeding == open, "frapper sur la garde arrête le saignement")
	# Mourir de cette plaie compte comme une élimination de mêlée.
	sim = _facing("thorn_sword")
	b = sim.fighters[1]
	b.hp = float(Rules.WEAPONS.thorn_sword.damage) + 1.0
	_swing(sim)
	_check(b.alive, "le coup seul suffisait")
	sim.fighters[0].pos.x -= 20.0
	_step(sim, _ticks_of(Wounds.BLEED_SECONDS))
	_check(not b.alive and sim.fighters[0].kills == 1 and sim.fighters[0].tally.get("melee_kills", 0.0) == 1.0,
			"mort d'un saignement mal comptée")
	# Lance des aurores : la plus longue des armes de main ; marteau-menhir : le plus lourd.
	for key: String in Rules.WEAPONS:
		var stats: Dictionary = Rules.WEAPONS[key]
		if stats.speed == 0.0 and key != "aurora_spear":
			_check(stats.range < Rules.WEAPONS.aurora_spear.range, "%s porte plus loin que la lance des aurores" % key)
		if stats.speed == 0.0 and key != "menhir_hammer":
			_check(stats.damage < Rules.WEAPONS.menhir_hammer.damage and stats.crush < Rules.WEAPONS.menhir_hammer.crush,
					"%s frappe plus fort que le marteau-menhir" % key)
	# Un niveau de bouclier de plus : toutes ses lignes existent, chacune protège mieux.
	_check(Rules.SHIELD_LEAK.size() == Rules.SHIELD_NAMES.size() and Rules.SHIELD_DRAIN.size() == Rules.SHIELD_NAMES.size(),
			"boucliers : une ligne manque")
	for level in range(1, Rules.SHIELD_NAMES.size()):
		_check(Rules.SHIELD_LEAK[level] < Rules.SHIELD_LEAK[level - 1] and Rules.SHIELD_DRAIN[level] < Rules.SHIELD_DRAIN[level - 1],
				"bouclier %d : ne protège pas mieux que le précédent" % level)
