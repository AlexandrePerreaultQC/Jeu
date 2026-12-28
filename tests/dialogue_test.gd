extends SceneTree
## Les paroles des habitants : données complètes, qui parle et qui se tait, rien qui
## trahisse un joueur, variété sur cinq minutes, bulles limitées, et coût.
## godot --headless --path . -s tests/dialogue_test.gd

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Lines := preload("res://src/dialogue/lines.gd")
const Characters := preload("res://src/dialogue/characters.gd")
const TalkRules := preload("res://src/dialogue/talk_rules.gd")
const TalkSettings := preload("res://src/dialogue/talk_settings.gd")
const Director := preload("res://src/dialogue/director.gd")
const SimGround := preload("res://src/game/sim_ground.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const SpeechView := preload("res://src/view/speech_view.gd")
const SoundCatalog := preload("res://src/audio/sound_catalog.gd")
const Voice := preload("res://src/dialogue/voice.gd")
const VoiceRules := preload("res://src/dialogue/voice_rules.gd")
const TrainingServer := preload("res://src/training/training_server.gd")
const LocalLink := preload("res://src/net/local_link.gd")
const TalkWalk := preload("res://tools/talk_walk.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

class FakePlayer extends Node3D:
	var crouching := false


var _errors := ErrorCounter.new()
var _failures := 0
var _checks := 0
var _data: IslandData
var _ground := SimGround.new()
var _spot := Vector3.ZERO ## un terrain dégagé


func _initialize() -> void:
	OS.add_logger(_errors)
	_run()


func _check(ok: bool, what: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		printerr("ÉCHEC : %s" % what)


func _run() -> void:
	await process_frame
	_test_data()
	_test_characters()
	_data = IslandGenerator.generate(1)
	_ground.setup(_data)
	_spot = _open_spot()
	_test_greeting()
	_test_justice()
	_test_guards()
	_test_conditions()
	_test_silences()
	_test_situations()
	_test_crowd()
	_test_shared()
	await _test_view()
	_test_variety()
	_test_training()
	var failed := _failures > 0 or _errors.count > 0
	print("RÉSUMÉ : paroles, %d vérification(s), %d échec(s), %d erreur(s)%s"
			% [_checks, _failures, _errors.count, " : ÉCHEC" if failed else ""])
	OS.remove_logger(_errors)
	quit(1 if failed else 0)


# --- Données ------------------------------------------------------------------

func _test_data() -> void:
	var all := {}
	var by_role := {}
	for situation: String in TalkRules.SITUATIONS:
		_check(Lines.LINES.has(situation), "situation sans répliques : %s" % situation)
		var table: Dictionary = Lines.LINES.get(situation, {})
		for role: String in table:
			_check(role == "any" or role in TalkRules.SITUATIONS[situation].roles,
					"%s : répliques d'un rôle que la situation ignore (%s)" % [situation, role])
			for text: String in table[role]:
				all[text] = true
				by_role[role] = int(by_role.get(role, 0)) + 1
		for role: String in TalkRules.SITUATIONS[situation].roles:
			var own: Array = table.get(role, []) + table.get("any", [])
			_check(not own.is_empty(), "%s : rien à dire pour le rôle %s" % [situation, role])
	for situation: String in Lines.LINES:
		_check(TalkRules.SITUATIONS.has(situation), "répliques d'une situation inconnue : %s" % situation)
	for key: String in Lines.TRAIT_LINES:
		_check(Characters.TRAITS.has(key), "caractère inconnu : %s" % key)
		for situation: String in Lines.TRAIT_LINES[key]:
			_check(TalkRules.SITUATIONS.has(situation), "situation inconnue : %s" % situation)
			for text: String in Lines.TRAIT_LINES[key][situation]:
				all[text] = true
				by_role["caractère"] = int(by_role.get("caractère", 0)) + 1
	for talk: Dictionary in Lines.CHATTER:
		_check(talk.lines.size() >= 2 and talk.lines.size() <= 4, "conversation de 2 à 4 répliques : %s" % talk.lines[0])
		for text: String in talk.lines:
			all[text] = true
			by_role["conversation"] = int(by_role.get("conversation", 0)) + 1
	for text: String in Lines.WHEN:
		_check(all.has(text), "condition sur une réplique inconnue : %s" % text)
		for need: String in Lines.WHEN[text]:
			_check(TalkRules.NEEDS.has(need), "condition inconnue : %s" % need)
	for text: String in all:
		_check(text.length() > 0 and text.length() <= TalkRules.MAX_LENGTH, "trop longue : %s" % text)
	_check(all.size() >= 150, "pas assez de répliques : %d" % all.size())
	print("répliques différentes : %d ; par rôle : %s" % [all.size(), by_role])
	for tier: int in Catalog.VILLAGERS:
		for kind: String in Catalog.VILLAGERS[tier]:
			_check(Lines.ROLES.has(kind), "habitant muet : %s" % kind)
	for kind: String in Lines.ROLES:
		for role: String in Lines.ROLES[kind]:
			_check(Lines.TRADES.has(role) and Lines.TRADES_FEMININE.has(role), "métier sans nom : %s" % role)
		var guard: bool = Catalog.KINDS[kind].temper == "guard"
		_check(guard == (Lines.ROLES[kind][0] in TalkRules.GUARDS), "%s : garde mal rangé" % kind)
		_check(Catalog.KINDS[kind].has("stall") == (Lines.ROLES[kind][0] in TalkRules.SELLERS), "%s : marchand mal rangé" % kind)
	_check(int(SoundCatalog.SOUNDS.talk.variants) == VoiceRules.SYLLABLES.size(), "une variante par syllabe")
	for situation: String in VoiceRules.SITUATION_EMOTIONS:
		_check(TalkRules.SITUATIONS.has(situation), "émotion d'une situation inconnue : %s" % situation)
		_check(VoiceRules.EMOTIONS.has(VoiceRules.SITUATION_EMOTIONS[situation]), "émotion inconnue : %s" % situation)
	_test_voices(all.keys())


## La voix : même habitant et même réplique, même voix ; bornée ; la ponctuation s'entend.
func _test_voices(all: Array) -> void:
	var who := Characters.of(1, 1001)
	var say := func(line: String, situation := "idle", speaker := who) -> Array[Dictionary]:
		return Voice.of(speaker, line, situation, Director.duration(line))
	_check(say.call("Bien le bonjour.") == say.call("Bien le bonjour."), "voix instable")
	_check(say.call("Bien le bonjour.") != say.call("Bien le bonjour.", "idle", Characters.of(1, 1002)),
			"deux habitants, une même voix")
	var longest := 0.0
	var most := 0
	for line: String in all:
		for id in [1001, 1002, 1005, 1011]:
			for situation: String in ["idle", "theft", "fear"]:
				var voice: Array[Dictionary] = say.call(line, situation, Characters.of(1, id))
				var length := Voice.seconds(voice)
				longest = maxf(longest, length)
				most = maxi(most, voice.size())
				_check(voice.size() >= 1 and voice.size() <= VoiceRules.MAX_SYLLABLES,
						"%d syllabes : %s" % [voice.size(), line])
				_check(length <= VoiceRules.MAX_SECONDS + 0.001 and length < Director.duration(line),
						"voix de %.2f s : %s" % [length, line])
				for k in range(1, voice.size()):
					_check(voice[k].at > voice[k - 1].at, "syllabes dans le désordre : %s" % line)
	print("voix : au plus %d syllabes et %.2f s" % [most, longest])
	_check(say.call("Oui.").size() < say.call("Bienvenue à vous, étranger de la côte.").size(), "longueur ignorée")
	var asked: Array[Dictionary] = say.call("Vous venez de la côte ?")
	var told: Array[Dictionary] = say.call("Vous venez de la côte.")
	var shouted: Array[Dictionary] = say.call("Vous venez de la côte !")
	_check(asked[-1].pitch > asked[-2].pitch and asked[-1].pitch > asked[0].pitch * 1.15, "la question ne monte pas")
	_check(told[-1].pitch < told[0].pitch, "l'affirmation monte")
	_check(shouted[0].gain > told[0].gain and Voice.seconds(shouted) < Voice.seconds(told)
			and shouted[-1].pitch < asked[-1].pitch, "l'exclamation n'est ni plus forte ni plus vive")
	var gap := func(line: String) -> float:
		var voice: Array[Dictionary] = say.call(line)
		var widest := 0.0
		for k in range(1, voice.size()):
			widest = maxf(widest, voice[k].at - voice[k - 1].at)
		return widest
	_check(gap.call("Bonjour, voyageur") > gap.call("Bonjour voyageur") + 0.08, "pas de pause à la virgule")
	_check(gap.call("Bonjour… voyageur") > gap.call("Bonjour, voyageur"), "points de suspension trop brefs")
	var crying: Array[Dictionary] = say.call("Au voleur", "theft")
	var calm: Array[Dictionary] = say.call("Au voleur", "idle")
	_check(crying[0].pitch > calm[0].pitch and crying[0].gain > calm[0].gain, "le cri n'est pas plus fort")


func _test_characters() -> void:
	_check(Characters.NAMES.size() % 7 != 0, "le pas des prénoms doit parcourir toute la liste")
	_check(Characters.of(3, 1005) == Characters.of(3, 1005), "personnage instable")
	var names := {}
	var traits := {}
	var pitches := {}
	for k in 30:
		var who := Characters.of(1, 1001 + k)
		names[who.name] = true
		traits[who.trait] = true
		pitches[who.pitch] = true
	_check(names.size() == 30, "prénoms répétés chez des voisins : %d sur 30" % names.size())
	_check(traits.size() >= 5 and pitches.size() >= 20, "des clones : %d caractères" % traits.size())


# --- Scène d'essai ----------------------------------------------------------------

func _open_spot() -> Vector3:
	for k in 4000:
		var v: Dictionary = _data.villages[k % _data.villages.size()]
		var p: Vector2 = v.pos + Vector2.from_angle(k * 0.7) * (float(v.radius) * 0.4 + fmod(k * 0.31, 30.0))
		var y := _data.height_at(p.x, p.y)
		var clear := true
		for dx in range(-9, 10, 3):
			for dz in range(-21, 10, 3): # les essais placent des gens jusqu'à 20 m devant
				clear = clear and _ground.is_free(p.x + dx, p.y + dz) and _ground.homes.at(p.x + dx, p.y + dz).is_empty() \
						and absf(_data.height_at(p.x + dx, p.y + dz) - y) < (0.8 if dz >= -9 else 3.0)
		if clear:
			return Vector3(p.x, y, p.y)
	_check(false, "aucun terrain dégagé")
	return Vector3.ZERO


## Un client et son metteur en scène, par temps clair, sans habitant.
func _stage() -> Director:
	var client := MatchClient.new()
	client.data = _data
	client.my_id = 1
	client.match_seed = 1
	client.time = 5.0
	var director := Director.new()
	director.setup(_data, client, _ground)
	_set_sky(director, "clair", 12.0)
	return director


func _set_sky(director: Director, kind: String, hour: float) -> void:
	director._weather.start_hour = hour
	director._weather.spells.assign([{"from": 0.0, "kind": kind}])


## Un habitant à « offset » de la place, tourné vers elle (ou le dos tourné).
func _add(director: Director, id: int, kind: String, offset: Vector2, facing := true) -> Dictionary:
	var pos := _spot + Vector3(offset.x, 0, offset.y)
	pos.y = _data.height_at(pos.x, pos.z)
	var to := _spot - pos
	var info := {"id": id, "kind": kind, "pos": pos, "heading": atan2(-to.x, -to.z) + (0.0 if facing else PI),
			"speed": 0.0, "weapon": Catalog.KINDS[kind].get("weapon", "fists"), "armor": 0, "shield": 0,
			"guard": false, "stagger": false, "rider": 0}
	director._client.creatures[id] = info
	return info


## Fait passer le temps ; rend les répliques entendues.
func _listen(director: Director, seconds: float, at := Vector3.INF, crouched := false) -> Array:
	var heard: Array = []
	var note := func(b: Dictionary) -> void: heard.append(b)
	director.said.connect(note)
	for k in int(seconds / TalkRules.THINK):
		director._client.time += TalkRules.THINK
		director.update(TalkRules.THINK, _spot if at == Vector3.INF else at, crouched)
		_check(director.bubbles.size() <= TalkRules.MAX_BUBBLES, "trop de bulles")
	director.said.disconnect(note)
	return heard


## Seulement ce qui m'est adressé.
func _to_me(heard: Array) -> Array:
	return heard.filter(func(b: Dictionary) -> bool: return b.target != Vector3.INF and b.partner == 0)


func _situations(heard: Array) -> Array:
	return heard.map(func(b: Dictionary) -> String: return b.situation)


# --- Qui parle, qui se tait ---------------------------------------------------------

func _test_greeting() -> void:
	var d := _stage()
	_add(d, 1001, "farmer", Vector2(0, -5))
	var heard := _to_me(_listen(d, 20.0))
	_check(_situations(heard) == ["welcome"], "un étranger est salué une fois : %s" % [_situations(heard)])
	_check(_to_me(_listen(d, 200.0)).is_empty(), "il redit bonjour à qui reste là")
	_listen(d, TalkRules.REGREET + 5.0, _spot + Vector3(200, 0, 0))
	_check(_to_me(_listen(d, 8.0)).size() == 1, "pas de nouveau salut après une longue absence")
	d = _stage()
	_add(d, 1002, "pedlar", Vector2(0, -6))
	heard = _listen(d, 40.0)
	_check(_situations(_to_me(heard)).count("hail") >= 2, "le colporteur n'appelle pas")


func _test_justice() -> void:
	# Caché : jamais, même sous le nez d'un garde, l'arme à la main.
	var d := _stage()
	_add(d, 1001, "soldier", Vector2(0, -3))
	_add(d, 1002, "farmer", Vector2(2, -3))
	d._client.me.hidden = true
	d._client.me.weapons = ["sword", ""]
	d._client.me.wanted = true
	_check(_to_me(_listen(d, 30.0)).is_empty(), "un joueur caché est interpellé")
	d._client.crime_seen.emit("theft")
	_check(_to_me(_listen(d, 3.0)).is_empty(), "un joueur caché déclenche un cri")
	# Le dos tourné.
	d = _stage()
	_add(d, 1001, "farmer", Vector2(0, -7), false)
	_check(_to_me(_listen(d, 20.0)).is_empty(), "salué de dos")
	# Accroupi : de plus près seulement.
	d = _stage()
	_add(d, 1001, "farmer", Vector2(0, -8))
	_check(_to_me(_listen(d, 20.0, _spot, true)).is_empty(), "accroupi à 8 m : vu quand même")
	d = _stage()
	_add(d, 1001, "farmer", Vector2(0, -3))
	_check(_to_me(_listen(d, 20.0, _spot, true)).size() == 1, "accroupi à 3 m devant lui : pas vu")
	# Derrière un mur.
	var walled := 0
	for home: Dictionary in _ground.homes.list:
		var inside := Vector3(home.xf.origin.x, home.floor_y, home.xf.origin.z)
		var dir := Vector3(home.inside.x - home.outside.x, 0, home.inside.y - home.outside.y).normalized()
		var behind := inside + dir * (maxf(home.half.x, home.half.y) + 2.0)
		behind.y = inside.y
		if _ground.line_clear(inside + Vector3.UP * TalkRules.EYE, behind + Vector3.UP * TalkRules.EYE) \
				or inside.distance_to(behind) > 9.0:
			continue
		d = _stage()
		var info := _add(d, 1001, "farmer", Vector2.ZERO)
		info.pos = inside
		info.heading = atan2(-dir.x, -dir.z)
		_check(_to_me(_listen(d, 8.0, behind)).is_empty(), "salué à travers un mur")
		walled += 1
		if walled == 5:
			break
	_check(walled > 0, "aucun mur essayé")
	# Un autre joueur n'est jamais désigné : seul le mien compte.
	d = _stage()
	_add(d, 1001, "farmer", Vector2(0, -5))
	d._client.fighters[2] = {"id": 2, "pos": _spot + Vector3(0, 0, -4), "crouch": true}
	_check(_to_me(_listen(d, 30.0, _spot + Vector3(300, 0, 0))).is_empty(), "un autre joueur est interpellé")
	# Mort : plus personne ne me parle.
	d = _stage()
	_add(d, 1001, "farmer", Vector2(0, -4))
	d._client.me.alive = false
	_check(_to_me(_listen(d, 20.0)).is_empty(), "un mort est salué")


func _test_guards() -> void:
	var d := _stage()
	_add(d, 1001, "militia", Vector2(0, -6))
	d._client.me.weapons = ["sword", ""]
	var before: Dictionary = d._client.me.duplicate(true)
	var heard := _to_me(_listen(d, 4.0))
	_check("warn_weapon" in _situations(heard), "arme à la main : pas d'avertissement %s" % [_situations(heard)])
	_check(d._client.me == before, "une parole change mon état")
	d = _stage()
	_add(d, 1001, "soldier", Vector2(0, -8))
	d._client.loot[7] = {"id": 7, "kind": "bandage", "pos": _spot + Vector3(1, 0, 0), "owner": 0}
	heard = _to_me(_listen(d, 4.0))
	_check("warn_chest" in _situations(heard), "près du bien d'autrui : pas d'avertissement %s" % [_situations(heard)])
	d = _stage()
	_add(d, 1001, "soldier", Vector2(0, -3))
	d._client.me.chest_near = {"owned": true}
	_check("warn_chest" in _situations(_to_me(_listen(d, 4.0))), "devant un coffre : pas d'avertissement")
	_check(_to_me(_listen(d, 15.0)).is_empty(), "le garde répète sans cesse")
	# Armé, puis devant un coffre : l'avertissement pour l'arme ne fait pas taire celui du vol.
	d = _stage()
	_add(d, 1001, "soldier", Vector2(0, -5))
	d._client.me.weapons = ["sword", ""]
	_check("warn_weapon" in _situations(_to_me(_listen(d, 1.0))), "armé : pas d'avertissement")
	d._client.me.chest_near = {"owned": true}
	heard = _to_me(_listen(d, 1.0))
	_check(_situations(heard) == ["warn_chest"], "armé, puis coffre : %s" % [_situations(heard)])
	_check(_to_me(_listen(d, 15.0)).is_empty(), "armé devant le coffre, le garde répète")
	# Les deux à la fois : le vol d'abord.
	d = _stage()
	_add(d, 1001, "soldier", Vector2(0, -5))
	d._client.me.weapons = ["sword", ""]
	d._client.me.chest_near = {"owned": true}
	heard = _to_me(_listen(d, 0.5))
	_check(_situations(heard) == ["warn_chest"], "le vol ne passe pas avant l'arme : %s" % [_situations(heard)])
	# De nuit, dans le brouillard : prévenu d'aussi loin que le témoin voit.
	d = _stage()
	_set_sky(d, "brouillard", 0.0)
	_add(d, 1001, "soldier", Vector2(0, 1.0 - Catalog.WITNESS_SIGHT))
	d._client.me.chest_near = {"owned": true}
	_check("warn_chest" in _situations(_to_me(_listen(d, 4.0))), "de nuit, pris sans avertissement")
	# Des gardes différents conseillent le calme sans s'enchaîner.
	d = _stage()
	for k in 6:
		_add(d, 1001 + k, "soldier", Vector2(k - 3, -6))
	_check(_situations(_listen(d, 25.0)).count("calm") <= 1, "conseils de calme en rafale")


## Une réplique que la situation contredit ne sort pas.
func _test_conditions() -> void:
	var d := _stage()
	_listen(d, 0.5)
	for text: String in Lines.WHEN:
		_check(d._holds(text), "par beau temps, portes closes : refusée : %s" % text)
	_set_sky(d, "averse", 0.0)
	d._client.time += 60.0 # le temps que la pluie s'installe
	d._client.gates_open = true
	_listen(d, 0.5)
	for text: String in Lines.WHEN:
		_check(not d._holds(text), "de nuit, sous l'averse, portes ouvertes : dite : %s" % text)


func _test_silences() -> void:
	for state: Array in [["fuit", "speed", 6.5], ["pare", "guard", true], ["vacille", "stagger", true],
			["est monté", "rider", 3]]:
		var d := _stage()
		var info := _add(d, 1001, "farmer", Vector2(0, -4))
		info[state[1]] = state[2]
		_check(_listen(d, 30.0).is_empty(), "celui qui %s parle" % state[0])
	var d := _stage()
	_add(d, 1001, "farmer", Vector2(0, -4))
	d._client.fighter_hurt.emit(1001, 1, 10.0)
	_check(_listen(d, TalkRules.BUSY_SECONDS - 1.0).is_empty(), "frappé, il bavarde")
	d = _stage()
	_add(d, 1001, "farmer", Vector2(0, -4))
	_listen(d, 0.5)
	_check(d.bubbles.size() == 1, "pas de salut")
	d._client.creature_slain.emit(1001, 1, "farmer")
	d._client.creatures.erase(1001)
	_check(d.bubbles.is_empty() and _listen(d, 30.0).is_empty(), "un mort parle")
	# Bandits et garnison ne disent rien.
	d = _stage()
	_add(d, 1001, "bandit", Vector2(0, -4))
	_add(d, 1002, "lord", Vector2(3, -4))
	_add(d, 1003, "wolf", Vector2(-3, -4))
	_check(_listen(d, 30.0).is_empty(), "une bête ou un brigand fait la conversation")
	# Partie finie : tout s'efface.
	d = _stage()
	_add(d, 1001, "farmer", Vector2(0, -4))
	_listen(d, 0.5)
	d._client.match_over.emit(1)
	_check(d.bubbles.is_empty() and _listen(d, 30.0).is_empty(), "des bulles après la fin")


func _test_situations() -> void:
	var seen := {}
	var run := func(kind: String, offset: Vector2, set_up: Callable, seconds: float) -> void:
		var d := _stage()
		_add(d, 1001, kind, offset)
		set_up.call(d)
		for b: Dictionary in _listen(d, seconds):
			seen[b.situation] = true
	var near := Vector2(0, -3)
	run.call("farmer", near, func(_d: Director) -> void: pass, 2.0)
	run.call("farmer", near, func(d: Director) -> void: d._client.crime_seen.emit("theft"), 2.0)
	run.call("farmer", near, func(d: Director) -> void: d._client.crime_seen.emit("assault"), 2.0)
	run.call("soldier", near, func(d: Director) -> void: d._client.me.wanted = true, 2.0)
	run.call("merchant", near, func(d: Director) -> void:
		d._client.me.trade = {"id": 1001}
		d._client.traded.emit(), 2.0)
	run.call("pauper", near, func(d: Director) -> void: d._client.me.weapons = ["axe", ""], 2.0)
	run.call("militia", near, func(d: Director) -> void: d._client.me.crown = true, 2.0)
	run.call("farmer", near, func(d: Director) -> void: d._client.me.mount = "horse", 2.0)
	var brawl := _stage()
	for k in 3:
		_add(brawl, 1001 + k, "farmer", Vector2(k * 4 - 4, -18), false)
	for k in 12:
		brawl._client.fighter_attacked.emit(1, "sword")
		for b: Dictionary in _listen(brawl, 6.0):
			seen[b.situation] = true
	# Les remarques : on les entend même sans me montrer (dos tourné).
	var far := Vector2(0, -18)
	for case: Array in [["rain", "averse", 12.0], ["night", "clair", 0.0]]:
		var d := _stage()
		_set_sky(d, case[1], case[2])
		_add(d, 1001, "farmer", far, false)
		for b: Dictionary in _listen(d, 200.0):
			seen[b.situation] = true
	run.call("farmer", far, func(d: Director) -> void:
		d._client.mist = {"radius": Vector2(_spot.x, _spot.z).length() + 10.0}, 200.0)
	run.call("farmer", far, func(d: Director) -> void:
		for k in 3:
			_add(d, 1010 + k, "farmer", Vector2(k * 4 - 4, -20))
		d._client.gates_open = true, 55.0)
	run.call("pauper", far, func(d: Director) -> void: _add(d, 1009, "wolf", Vector2(2, -18)), 60.0)
	var d := _stage()
	_add(d, 1001, "farmer", Vector2(-3, -15), false)
	_add(d, 1002, "farmer", Vector2(3, -15), false)
	var heard := _listen(d, 200.0)
	for b: Dictionary in heard:
		seen[b.situation] = true
		if b.situation == "chatter":
			_check(b.partner != 0 and b.partner != b.id, "conversation sans vis-à-vis")
	var talk := heard.filter(func(b: Dictionary) -> bool: return b.situation == "chatter")
	_check(talk.size() >= 2 and talk[0].id != talk[1].id, "pas de réponse dans la conversation")
	for situation: String in ["theft", "assault", "wanted", "after_trade", "fear", "crown", "mounted", "fight",
			"rain", "night", "mist", "gates", "idle", "chatter", "welcome"]:
		_check(seen.has(situation), "situation jamais dite : %s" % situation)


func _test_crowd() -> void:
	var d := _stage()
	var kinds: Array = Lines.ROLES.keys()
	for k in 24:
		_add(d, 1001 + k, kinds[k % kinds.size()], Vector2((k % 6) * 2 - 5, -4.0 - 2.0 * floorf(k / 6.0)))
	d._client.me.weapons = ["sword", ""]
	var heard := _listen(d, 90.0) # _listen vérifie la limite à chaque tour
	for k in heard.size():
		for j in range(k + 1, heard.size()):
			if heard[j].text == heard[k].text:
				_check(heard[j].start - heard[k].start > 30.0, "redite à %.0f s : %s" % [heard[j].start - heard[k].start, heard[k].text])
	_check(heard.size() > 10, "village muet : %d" % heard.size())


## Deux joueurs voisins entendent les mêmes remarques.
func _test_shared() -> void:
	var lists: Array = []
	for at: Vector3 in [_spot + Vector3(1, 0, 0), _spot + Vector3(-2, 0, 1)]:
		var d := _stage()
		d._client.me.hidden = true # chacun ses saluts : on ne compare que le reste
		_add(d, 1001, "farmer", Vector2(-3, -10))
		_add(d, 1002, "pauper", Vector2(3, -10))
		lists.append(_listen(d, 120.0, at).map(func(b: Dictionary) -> String: return "%d %s" % [b.id, b.text]))
	_check(lists[0].size() > 4 and lists[0] == lists[1], "les remarques diffèrent : %s / %s" % lists)


# --- Affichage ----------------------------------------------------------------------

func _test_view() -> void:
	var viewport := SubViewport.new()
	viewport.size = Vector2i(1600, 900)
	root.add_child(viewport)
	var camera := Camera3D.new()
	viewport.add_child(camera)
	camera.make_current()
	camera.look_at_from_position(_spot + Vector3(0, 3, 5), _spot + Vector3(0, 1.4, -5))
	var client := _stage()._client
	var creatures := CreaturesView.new()
	viewport.add_child(creatures)
	creatures.setup(client)
	var player := FakePlayer.new()
	viewport.add_child(player)
	player.position = _spot
	var view := SpeechView.new()
	viewport.add_child(view)
	view.setup(_data, client, player, creatures)
	var voices: Array = []
	view.spoke.connect(func(voice: Dictionary) -> void: voices.append(voice))
	_set_sky(view.director, "clair", 12.0)
	var offsets: Array[Vector2] = [Vector2(0, -5), Vector2(-2, -6), Vector2(2, -6), Vector2(0.2, -7), Vector2(3, -5)]
	for k in offsets.size():
		var pos := _spot + Vector3(offsets[k].x, 0, offsets[k].y)
		client.creatures[1001 + k] = {"id": 1001 + k, "kind": "farmer", "pos": pos, "heading": PI, "speed": 0.0,
				"weapon": "fists", "armor": 0, "shield": 0, "rider": 0}
	await process_frame
	await process_frame
	view.director._think = INF
	for k in 5:
		view.director.say(client.creatures[1001 + k], "welcome", _spot)
	for b: Dictionary in view.director.bubbles:
		b.until = INF
	await process_frame
	var shown := view.shown()
	_check(view.director.bubbles.size() == TalkRules.MAX_BUBBLES and shown.size() >= 2
			and shown.size() <= TalkRules.MAX_BUBBLES, "bulles à l'écran : %d" % shown.size())
	var screen := Vector2(1600, 900)
	var aim := Rect2(screen * 0.5 - SpeechView.AIM_ZONE * 0.5, SpeechView.AIM_ZONE)
	for k in shown.size():
		var rect: Rect2 = shown[k].rect
		_check(not rect.intersects(aim), "une bulle couvre le viseur : %s" % rect)
		_check(Rect2(Vector2.ZERO, screen).encloses(rect), "une bulle sort de l'écran : %s" % rect)
		for j in k:
			_check(not rect.intersects(shown[j].rect), "deux bulles l'une sur l'autre")
	_check(voices.size() >= TalkRules.MAX_BUBBLES, "pas de voix")
	var voice: Dictionary = voices[-1]
	_check(voice.where.call() != Vector3.INF and voice.loud.call() == 1.0, "voix muette")
	view._fighting = 1.0
	_check(voice.loud.call() < 1.0 or view.director.bubbles[-1].cry, "en plein combat, la voix garde son volume")
	_check(view._bounce(view.director.bubbles[-1]) == 0.0, "la bulle bouge pendant le combat")
	view._fighting = 0.0
	# Il se tourne vers moi, sans s'écarter de son cap de plus que ce qui est prévu.
	var turned: Node3D = creatures._views[view.director.bubbles[0].id]
	for k in 90:
		await process_frame
	var off := absf(angle_difference(PI, turned.rotation.y))
	_check(off <= deg_to_rad(61.0), "il a pivoté de %.0f°" % rad_to_deg(off))
	# Le coût, avec les bulles à l'écran.
	var from := Time.get_ticks_usec()
	for k in 600:
		view._process(1.0 / 60.0)
	var each := (Time.get_ticks_usec() - from) / 600.0
	print("affichage des paroles : %.0f µs par image" % each)
	_check(each < 1000.0, "affichage trop coûteux : %.0f µs" % each)
	# B : voix, puis rien.
	var key := InputEventKey.new()
	key.keycode = TalkSettings.KEY
	key.pressed = true
	view._unhandled_input(key)
	_check(view.mode == "text", "B ne change pas le réglage : %s" % view.mode)
	_check(voice.where.call() == Vector3.INF, "voix coupées, celle en cours continue")
	voices.clear()
	view.director.bubbles.clear()
	view.director._recent.clear()
	view.director.say(client.creatures[1004], "idle", Vector3.INF)
	_check(voices.is_empty(), "voix coupées, on parle encore")
	view._unhandled_input(key)
	await process_frame
	_check(view.mode == "off" and view.shown().is_empty(), "paroles coupées, des bulles restent")
	viewport.queue_free()
	await process_frame


# --- Une vraie partie ---------------------------------------------------------------

func _test_variety() -> void:
	var walk := TalkWalk.new()
	walk.setup(_data, 2)
	var heard: Array = []
	walk.director.said.connect(func(b: Dictionary) -> void:
		heard.append({"id": b.id, "text": b.text, "situation": b.situation, "at": walk.time}))
	var ticks := 0
	while walk.time < 300.0:
		walk.step()
		ticks += 1
	var texts := {}
	var greeted := {}
	for k in heard.size():
		var b: Dictionary = heard[k]
		if texts.has(b.text):
			_check(b.at - texts[b.text] > 30.0, "redite trop tôt : %s" % b.text)
		texts[b.text] = b.at
		if b.situation in ["welcome", "calm"]:
			_check(b.at - float(greeted.get(b.id, -INF)) >= TalkRules.REGREET, "redit bonjour : %d" % b.id)
			greeted[b.id] = b.at
	var share := float(texts.size()) / maxi(heard.size(), 1)
	print("5 min au village : %d répliques, %d différentes (%.0f %%) ; %.0f µs par tic avec %d combattants (pire %d µs)"
			% [heard.size(), texts.size(), share * 100.0, float(walk.spent) / ticks, walk.server.sim.fighters.size(), walk.worst])
	_check(heard.size() >= 15, "village trop muet : %d" % heard.size())
	_check(share >= 0.8, "trop de redites : %.0f %%" % (share * 100.0))
	_check(walk.server.sim.fighters.size() == 50, "il faut 50 combattants")
	_check(float(walk.spent) / ticks < 300.0, "coût moyen : %.0f µs" % (float(walk.spent) / ticks))


func _test_training() -> void:
	var server := TrainingServer.new()
	server.start(IslandGenerator.generate(1), 1, 1, TrainingServer.MODE)
	var client := MatchClient.new()
	client.setup(LocalLink.new(server, 1), _data)
	var director := Director.new()
	director.setup(_data, client, server.sim.ground)
	for k in 300:
		server.tick()
		client.update(1.0 / 30.0)
		director.update(1.0 / 30.0, server.sim.fighters[0].pos, false)
	_check(director.bubbles.size() <= TalkRules.MAX_BUBBLES, "entraînement : trop de bulles")
	director.clear()
	_check(director.bubbles.is_empty(), "entraînement : des bulles restent")
