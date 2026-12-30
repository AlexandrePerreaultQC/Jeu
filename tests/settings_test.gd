extends "res://tests/run_tests.gd"
## Réglages de partie (docs/reglages.md) : table, fichier, île, partie, réseau et page.
## godot --headless --path . -s tests/settings_test.gd

const MatchSettings := preload("res://src/game/match_settings.gd")
const BotLevels := preload("res://src/bots/bot_levels.gd")
const Rank := preload("res://src/game/rank.gd")
const Rules := preload("res://src/game/rules.gd")
const Weather := preload("res://src/world/weather.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const LocalLink := preload("res://src/net/local_link.gd")
const SettingsPanel := preload("res://src/ui/match_settings_panel.gd")

const SEEDS := [1, 2, 3, 4, 5, 6, 7, 8]
const TEMP := "user://reglages_essai.json"
const TEMP_BESIDE := "user://reglages_essai_a_cote.json"


func _run() -> void:
	OS.add_logger(_errors)
	_test_clean()
	_test_file()
	_test_defaults_unchanged()
	_test_map_sizes()
	_test_match()
	_test_network()
	_test_page()
	for path: String in [TEMP, TEMP_BESIDE]:
		DirAccess.remove_absolute(path)
	_expect(_errors.count == 0, "%d erreur(s) de script ou du moteur" % _errors.count)
	print("RÉSUMÉ settings_test : %d échec(s)" % _failures)
	quit(1 if _failures > 0 else 0)


func _expect(ok: bool, what: String) -> void:
	if not ok:
		_fail(what)


func _with(changes: Dictionary) -> Dictionary:
	var out := MatchSettings.defaults()
	out.merge(changes, true)
	return out


func _test_clean() -> void:
	var normal := MatchSettings.defaults()
	for entry in MatchSettings.SETTINGS:
		var key: String = entry.key
		_expect(MatchSettings.clean({key: entry.default}) == normal, key + " : défaut hors des pas")
		_expect(MatchSettings.clean({key: -1.0e12})[key] == entry.min, key + " : minimum")
		_expect(MatchSettings.clean({key: INF})[key] == entry.max, key + " : maximum")
		for bad: Variant in [NAN, "12", null, [], {}, true]:
			_expect(MatchSettings.clean({key: bad}) == normal, "%s : %s accepté" % [key, bad])
	_expect(MatchSettings.clean({"inconnu": 3}) == normal, "clé inconnue gardée")
	_expect(MatchSettings.clean("n'importe quoi") == normal, "texte accepté")
	_expect(int(normal.players) == Rules.FIGHTERS and normal.truce == roundi(Rules.TRUCE)
			and normal.bot_damage == roundi(Rules.BOT_VS_HUMAN * 100.0)
			and normal.day_minutes == roundi(Weather.DAY_SECONDS / 60.0)
			and normal.mist_delay == roundi(Rules.MIST[0][0]), "défauts différents des règles")
	_expect(MatchSettings.SETTINGS.filter(func(e: Dictionary) -> bool:
			return e.key == "weather")[0].choices.size() == Weather.KINDS.size() + 1, "liste des temps")
	var hard := MatchSettings.clean({"bot_level": 2})
	_expect(hard.bot_skill == 100 and hard.bot_damage == 100, "niveau seul : curseurs pas suivis")
	_expect(MatchSettings.clean({"bot_level": 2, "bot_damage": 80}).bot_damage == 80,
			"le curseur donné passe avant le niveau")
	_expect(MatchSettings.SETTINGS[2].max == BotLevels.RANKED
			and MatchSettings.SETTINGS[2].choices.size() == BotLevels.RANKED + 1, "nombre de choix")
	var ranked := MatchSettings.clean({"bot_level": BotLevels.RANKED, "damage": 25})
	_expect(ranked.damage == 100 and ranked.bot_level == BotLevels.RANKED, "classée : réglages d'origine")
	_expect(Rank.bot_level([], true) == 1.0 and Rank.bot_level([800], true) == 0.0
			and Rank.bot_level([1600, 2000], true) == 2.0, "niveau selon la cote moyenne")
	_expect(Rank.bot_level([1500], false) == 1.0, "non classé : la cote moins 20 %")
	_expect(Rank.change(1, 50, 0) == 30 and Rank.change(50, 50, 0) == -30
			and Rank.after(Rank.FLOOR, 50, 50, 0) == Rank.FLOOR, "cote après une partie")
	_expect(BotLevels.profile(1.0) == BotLevels.LEVELS[1], "niveau entier inchangé")
	_expect(MatchSettings.clean({"bot_damage": 80}).bot_level == BotLevels.NORMAL,
			"curseur retouché sans niveau : ignoré par la cote")
	_expect(is_equal_approx(BotLevels.profile(1.5).damage, 80.0), "mélange de niveaux")
	for i in BotLevels.LEVELS.size():
		_expect(MatchSettings.SETTINGS[2].choices[i] == BotLevels.LEVELS[i].name, "noms des niveaux")


func _test_file() -> void:
	DirAccess.remove_absolute(TEMP_BESIDE)
	var mine := _with({"players": 12, "map_size": 95})
	_expect(MatchSettings.save(mine, TEMP), "écriture")
	_expect(MatchSettings.load_settings(TEMP_BESIDE, TEMP) == mine, "relecture")
	FileAccess.open(TEMP_BESIDE, FileAccess.WRITE).store_string("{ abîmé")
	_expect(MatchSettings.load_settings(TEMP_BESIDE, TEMP) == mine, "fichier abîmé à côté")
	FileAccess.open(TEMP_BESIDE, FileAccess.WRITE).store_string("{\"players\": 900, \"x\": 1}")
	_expect(MatchSettings.active_path(TEMP_BESIDE, TEMP) == TEMP_BESIDE
			and MatchSettings.load_settings(TEMP_BESIDE, TEMP) == MatchSettings.defaults(),
			"fichier à côté : priorité et bornes")
	DirAccess.remove_absolute(TEMP_BESIDE)


func _test_defaults_unchanged() -> void:
	var plain := IslandGenerator.generate(3)
	var explicit := IslandGenerator.generate(3, MatchSettings.defaults())
	_expect(_fingerprint(plain) == _fingerprint(explicit) and plain.settings == explicit.settings,
			"défauts : île différente")
	# Une île réglée ne laisse rien derrière elle.
	IslandGenerator.generate(3, _with({"map_size": 90}))
	_expect(_fingerprint(IslandGenerator.generate(3)) == _fingerprint(plain), "réglage qui fuit")
	for time: float in [0.0, 200.0, 500.0, 1100.0, 1300.0]:
		var gate := -1.0 if time < 1200.0 else 1200.0
		_expect(Rules.mist_at(time, gate) == Rules.mist_at(time, gate, MatchSettings.defaults()), "brume")
	_expect(Rules.gate_after() == Rules.GATE_TIME, "ouverture du château")


## Les îles restent valides aux deux bouts du réglage de taille.
func _test_map_sizes() -> void:
	var entry: Dictionary = MatchSettings.SETTINGS[0]
	for size: int in [entry.min, entry.max]:
		for s: int in SEEDS:
			if size == entry.max and s > 1:
				break # 100 % : voir run_tests.gd
			_seed = s
			var before := _failures
			var d := IslandGenerator.generate(s, _with({"map_size": size}))
			_check_island(d)
			_expect(d.places.size() > 0 and d.lairs.size() == IslandGenerator.generate(s).lairs.size(),
					"taille %d %% : lieux ou repaires manquants" % size)
			if _failures > before:
				printerr("  (taille %d %%, île %d)" % [size, s])


func _count(server: MatchServer, temper: String) -> int:
	return server.sim.population.list.filter(func(c: Object) -> bool:
			return c.stats.temper == temper).size()


func _start(changes: Dictionary, mode := "solo") -> MatchServer:
	var server := MatchServer.new()
	server.start(IslandGenerator.generate(2, _with(changes)), 11, 1, mode)
	return server


func _test_match() -> void:
	var normal := _start({})
	var none := _start({"players": 2, "animals": 0, "horses": 0, "villagers": 0, "guards": 0,
			"loot": 25, "weather": 4, "day_minutes": 2, "truce": 0}, "duo")
	_expect(normal.sim.fighters.size() == 50 and none.sim.fighters.size() == 4, "nombre de joueurs")
	_expect(Rules.gate_survivors() == 10 and Rules.gate_survivors(_with({"players": 10})) == 2
			and Rules.gate_survivors(_with({"players": 2})) == 0, "seuil des portes")
	var few := _start({"players": 2})
	for i in 40:
		few.tick()
	_expect(few.sim.gate_time < 0.0, "portes ouvertes dès le départ à 2 joueurs")
	_expect(_count(normal, "guard") > _count(none, "guard") and _count(normal, "tame") > 0
			and _count(none, "tame") == 0, "gardes et chevaux")
	_expect(none.sim.loot.size() < normal.sim.loot.size(), "butin")
	_expect(none.sim.sky.kind == "averse" and none.sim.truce == 0.0, "météo et trêve")
	var more := _start({"villagers": 200, "guards": 200, "animals": 200, "horses": 300, "loot": 300})
	_expect(more.sim.population.list.size() > normal.sim.population.list.size()
			and more.sim.loot.size() > normal.sim.loot.size(), "réglages au maximum")
	for server: MatchServer in [normal, none, more]:
		for i in 400:
			server.tick()
	# Dégâts doublés.
	var hard := _start({"damage": 200, "truce": 0})
	for pair: Array in [[normal, 10.0], [hard, 20.0]]:
		var sim: Object = pair[0].sim
		sim.time = 100.0
		sim._hits.clear()
		sim._hit(sim.fighters[1], 1, 10.0, "sword", Vector2.RIGHT)
		_expect(sim._hits.size() == 1 and is_equal_approx(sim._hits[0].damage,
				pair[1] * sim.fighters[0].strength), "dégâts")
	_expect(Rules.mist_at(100.0, -1.0, _with({"mist_damage": 0})).damage == 0.0, "brume sans dégâts")
	var slow := _with({"mist_delay": 600, "mist_pace": 300, "map_size": 90})
	_expect(is_equal_approx(Rules.mist_at(599.0, -1.0, slow).radius, 900.0)
			and Rules.gate_after(slow) > Rules.GATE_TIME, "brume retardée")


func _test_network() -> void:
	var changes := {"players": 8, "map_size": 90, "truce": 30}
	var server := _start(changes)
	var client := MatchClient.new()
	client.setup(LocalLink.new(server, 1), null)
	client.update(0.0)
	_expect(client.settings == _with(changes) and client.fighter_count == 8, "accueil")
	_expect(_fingerprint(IslandGenerator.generate(client.island_seed, client.settings))
			== _fingerprint(server.sim.data), "l'invité n'a pas la même île")
	# Un hôte malveillant : bornes et types revérifiés.
	var forged := MatchClient.new()
	var link := FakeLink.new()
	link.inbox.append({"k": "welcome", "id": 1, "seed": 2, "match_seed": 1, "mode": "solo",
			"fighters": 100000, "rules": {"map_size": 1.0e30, "players": "beaucoup", 4: 4}})
	forged.setup(link, null)
	forged.update(0.0)
	_expect(forged.settings == _with({"map_size": 100}) and forged.fighter_count == 50, "réglages forgés")


func _test_page() -> void:
	var page := SettingsPanel.new()
	root.add_child(page)
	page.path = TEMP
	page.open(MatchSettings.defaults())
	_expect(page.controls.size() == MatchSettings.SETTINGS.size(), "une ligne par réglage")
	(page.controls.players as HSlider).value = 10
	(page.controls.weather as OptionButton).item_selected.emit(2)
	_expect(MatchSettings.load_settings(TEMP_BESIDE, TEMP) == _with({"players": 10, "weather": 2}),
			"la page n'enregistre pas")
	page.reset()
	_expect(page.values == MatchSettings.defaults()
			and MatchSettings.load_settings(TEMP_BESIDE, TEMP) == page.values, "« Par défaut »")
	page.free()


class FakeLink extends RefCounted:
	var failed := false
	var inbox: Array[Dictionary] = []

	func is_open() -> bool:
		return true

	func send(_msg: Dictionary) -> void:
		pass

	func poll() -> Array[Dictionary]:
		var out := inbox
		inbox = []
		return out

	func close() -> void:
		pass
