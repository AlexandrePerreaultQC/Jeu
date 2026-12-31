extends SceneTree
## Les sons : fabrication, niveaux, raccords des boucles, bon son pour chaque signal, ce
## qui doit rester muet, nombre de lecteurs, réglage, coût, et une vraie partie.
## godot --headless --path . -s tests/sound_test.gd

const Catalog := preload("res://src/audio/sound_catalog.gd")
const BridgeCatalog := preload("res://src/world/bridge_catalog.gd")
const TalkVoice := preload("res://src/audio/talk_voice.gd")
const Voice := preload("res://src/dialogue/voice.gd")
const VoiceRules := preload("res://src/dialogue/voice_rules.gd")
const Characters := preload("res://src/dialogue/characters.gd")
const Synth := preload("res://src/audio/synth.gd")
const Library := preload("res://src/audio/sound_library.gd")
const SoundPlayer := preload("res://src/audio/sound_player.gd")
const Settings := preload("res://src/audio/sound_settings.gd")
const Surface := preload("res://src/audio/surface.gd")
const GameSounds := preload("res://src/audio/game_sounds.gd")
const AmbientSounds := preload("res://src/audio/ambient_sounds.gd")
const CaveDrips := preload("res://src/audio/cave_drips.gd")
const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Rules := preload("res://src/game/rules.gd")
const Creatures := preload("res://src/creatures/creature_catalog.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const PowerRules := preload("res://src/powers/power_rules.gd")
const Hud := preload("res://src/ui/hud.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")
const OutputMeter := preload("res://tools/output_meter.gd")

const TEMP := "user://sound_test_tmp.json"
const STEP := 0.05

class FakePlayer extends Node3D:
	signal action_requested(action: String, value: int)
	var velocity := Vector3.ZERO
	var crouching := false
	var swimming := false
	var flying := false


var _errors := ErrorCounter.new()
var _failures := 0
var _checks := 0
var _data: IslandData
var _library := Library.new()
var _sounds: SoundPlayer
var _game: GameSounds
var _client: MatchClient
var _player: FakePlayer
var _surface := Surface.new()
var _heard: Array[Dictionary] = []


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
	Settings.ensure_buses()
	_test_library()
	_test_catalog()
	_data = IslandGenerator.generate(1)
	_surface.setup(_data)
	_test_surfaces()
	_test_ambience()
	_test_settings()
	_test_pool()
	_test_talk()
	await _test_output()
	_test_signals()
	_test_powers()
	_test_dragon_voice()
	_test_silences()
	_test_movement()
	_test_frozen()
	_test_crouched_gestures()
	_test_outlaw_alarm()
	_test_walls()
	_test_cost()
	_close()
	await _test_game()
	var failed := _failures > 0 or _errors.count > 0
	print("RÉSUMÉ : sons, %d vérification(s), %d échec(s), %d erreur(s)%s"
			% [_checks, _failures, _errors.count, " : ÉCHEC" if failed else ""])
	OS.remove_logger(_errors)
	quit(1 if failed else 0)


# --- Fabrication --------------------------------------------------------------

## Les échantillons entre -1 et 1 : 16 bits (synthèse) ou QOA (enregistrements importés).
func _samples(sound: AudioStreamWAV) -> PackedFloat32Array:
	if sound.format == AudioStreamWAV.FORMAT_QOA:
		return _decode_qoa(sound.data)
	var out := PackedFloat32Array()
	@warning_ignore("integer_division")
	out.resize(sound.data.size() / 2)
	for i in out.size():
		out[i] = sound.data.decode_s16(i * 2) / 32767.0
	return out


## Décodeur QOA mono (qoaformat.org) : octets en gros-boutiste, tranches de 20 échantillons.
func _decode_qoa(data: PackedByteArray) -> PackedFloat32Array:
	const SCALES: Array[int] = [1, 7, 21, 45, 84, 138, 211, 304, 421, 562, 731, 928, 1157, 1419, 1715, 2048]
	const STEPS: Array[float] = [0.75, -0.75, 2.5, -2.5, 4.5, -4.5, 7.0, -7.0]
	var u16 := func(at: int) -> int: return data[at] << 8 | data[at + 1]
	var s16 := func(at: int) -> int: return ((data[at] << 8 | data[at + 1]) ^ 0x8000) - 0x8000
	var total: int = u16.call(4) << 16 | u16.call(6)
	var out := PackedFloat32Array()
	out.resize(total)
	var at := 8
	var done := 0
	while done < total:
		var frame: int = u16.call(at + 4)
		var history: Array[int] = []
		var weights: Array[int] = []
		for k in 4:
			history.append(s16.call(at + 8 + 2 * k))
			weights.append(s16.call(at + 16 + 2 * k))
		var slice_at := at + 24
		at += int(u16.call(at + 6))
		var left := frame
		while left > 0:
			var bits := 0
			for k in 8:
				bits = bits << 8 | data[slice_at + k]
			slice_at += 8
			var scale := SCALES[bits >> 60 & 15]
			for i in mini(left, 20):
				var step := scale * STEPS[bits >> (57 - 3 * i) & 7]
				var residual := int(signf(step) * floorf(absf(step) + 0.5))
				var predicted := 0
				for k in 4:
					predicted += history[k] * weights[k]
				var value := clampi((predicted >> 13) + residual, -32768, 32767)
				for k in 4:
					weights[k] += -(residual >> 4) if history[k] < 0 else residual >> 4
				for k in 3:
					history[k] = history[k + 1]
				history[3] = value
				out[done] = value / 32767.0
				done += 1
			left -= mini(left, 20)
	return out


func _test_library() -> void:
	var threaded := Library.new()
	var from := Time.get_ticks_msec()
	threaded.start()
	var wait := Time.get_ticks_msec() - from
	_check(wait < 200, "le démarrage attend la synthèse : %d ms" % wait)
	threaded.finish(true) # interrompre ne plante pas
	_library.build()
	print("synthèse : %d ms dans son fil (démarrage retenu %d ms)" % [_library.build_msec, wait])
	_check(_library.build_msec < 20000, "synthèse trop longue : %d ms" % _library.build_msec)
	var bytes := 0
	for table: Dictionary in [Catalog.SOUNDS, Catalog.LOOPS]:
		for name: String in table:
			var entry: Dictionary = table[name]
			var loop: bool = entry.get("loop", false)
			var variants := _library.get_variants(name)
			_check(variants.size() == int(entry.get("variants", 1)), "%s : %d variante(s)" % [name, variants.size()])
			for sound: AudioStreamWAV in variants:
				bytes += sound.data.size()
				var x := _samples(sound)
				var peak := 0.0
				var square := 0.0
				var jumps := PackedFloat32Array()
				jumps.resize(x.size() - 1)
				for i in x.size():
					peak = maxf(peak, absf(x[i]))
					square += x[i] * x[i]
					if i > 0:
						jumps[i - 1] = absf(x[i] - x[i - 1])
				var rms := sqrt(square / maxi(x.size(), 1))
				_check(absf(x.size() / float(sound.mix_rate) - float(entry.len)) < 0.01, "%s : durée" % name)
				_check(rms > 0.01, "%s : presque vide (rms %.4f)" % [name, rms])
				_check(peak <= Synth.TOP + 0.001, "%s : crête %.3f" % [name, peak])
				_check(rms <= 0.25, "%s : niveau moyen excessif %.3f" % [name, rms])
				if loop:
					jumps.sort()
					var seam := absf(x[0] - x[-1])
					_check(sound.loop_mode == AudioStreamWAV.LOOP_FORWARD and sound.loop_end == x.size(),
							"%s : ne boucle pas" % name)
					_check(seam <= jumps[int(jumps.size() * 0.999)] + 0.001, "%s : saut au raccord %.4f" % [name, seam])
				else:
					_check(absf(x[0]) < 0.05 and absf(x[-1]) < 0.02, "%s : clic au début ou à la fin" % name)
	print("sons en mémoire : %.1f Mo" % (bytes / 1048576.0))
	for name: String in ["step_grass", "wolf_cry", "forge", "talk"]:
		var recipe := Catalog.recipe(name, 0)
		_check(Synth.stream(recipe, name, 0).data == Synth.stream(recipe, name, 0).data,
				"%s : synthèse de repli pas reproductible" % name)
		_check(Library.make(name, 0).data == (_library.get_variants(name)[0] as AudioStreamWAV).data,
				"%s : pas reproductible" % name)
	_test_files()
	_test_drips()


## Les gouttes : sous la roche seulement, autour de l'auditeur, à intervalles irréguliers.
func _test_drips() -> void:
	var pool := SoundPlayer.new()
	root.add_child(pool)
	pool.setup(_library)
	var data := IslandGenerator.generate(1)
	var drips := CaveDrips.new()
	drips.setup(data, pool)
	var spots: Array[Vector3] = []
	pool.played.connect(func(name: String, pos: Vector3, _gain: float, _own: bool) -> void:
		if name == "drip":
			spots.append(pos))
	pool.listener = Vector3(0, 500, 0)
	for k in 200:
		drips._process(0.1)
		pool._process(0.1)
	_check(spots.is_empty(), "gouttes à ciel ouvert")
	for cave: Dictionary in data.mountains:
		spots.clear()
		pool.listener = Vector3(cave.pos.x, data.height_at(cave.pos.x, cave.pos.y) + 1.6, cave.pos.y)
		for k in 200:
			drips._process(0.1)
			pool._process(0.1)
		_check(spots.size() >= 5, "%s : %d goutte(s) en 20 s" % [cave.kind, spots.size()])
		for p in spots:
			_check(pool.listener.distance_to(p) < float(Catalog.SOUNDS.drip.range), "goutte trop loin")
	drips.free()
	pool.queue_free()


## Chaque fichier d'assets/sounds sert une variante du catalogue ; sans fichier, la synthèse.
func _test_files() -> void:
	var expected := {}
	for table: Dictionary in [Catalog.SOUNDS, Catalog.LOOPS]:
		for name: String in table:
			for k in int(table[name].get("variants", 1)):
				expected[Library.file_path(name, k).get_file()] = true
	var found := 0
	for file in DirAccess.get_files_at(Library.FOLDER):
		if file.ends_with(".wav"):
			found += 1
			_check(expected.has(file), "enregistrement que rien ne lit : %s" % file)
	_check(found > 100, "enregistrements absents : %d" % found)
	for name: String in ["step_grass", "headshot", "bow_release", "sea"]:
		_check(FileAccess.file_exists(Library.file_path(name, 0)), "%s : enregistrement absent" % name)
	_check(not FileAccess.file_exists(Library.file_path("neigh", 0)) and Library.make("neigh", 0).data.size() > 0,
			"sans fichier, pas de repli sur la synthèse")


## Toutes les références du catalogue mènent à un son.
func _test_catalog() -> void:
	var named: Array = Catalog.EVENTS.values() + Catalog.STEP_SURFACES.values()
	for gait in Catalog.GAITS:
		named.append(gait.sound)
	for table: Dictionary in [Catalog.WEAPON_SOUNDS, Catalog.ANIMAL_SOUNDS]:
		for row: Dictionary in table.values():
			named.append_array(row.values().filter(func(v: String) -> bool: return v != ""))
	for name: String in named:
		_check(Catalog.SOUNDS.has(name), "son inconnu : %s" % name)
	for weapon: String in Rules.WEAPONS:
		_check(Catalog.WEAPON_SOUNDS.has(weapon), "arme sans son : %s" % weapon)
	for kind: String in ["wolf", "bear", "boar", "deer"]:
		_check(Catalog.ANIMAL_SOUNDS.has(kind), "bête muette : %s" % kind)
	var measures := AmbientSounds.measure(_empty_island(), Vector3.ZERO, {}, {}, false)
	for name: String in Catalog.LOOPS:
		_check(measures.has(Catalog.LOOPS[name].level), "ambiance sans mesure : %s" % name)


func _empty_island() -> IslandData:
	var data := IslandData.new()
	data.inland.resize(IslandData.N * IslandData.N)
	return data


# --- Île : sols et ambiances --------------------------------------------------

## Premier point de la grille qui convient, au sol.
func _find(what: Callable) -> Variant:
	for i in range(0, IslandData.N * IslandData.N, 7):
		var p := _data.cell_pos(i)
		if maxf(absf(p.x), absf(p.y)) < IslandData.HALF - 8.0 and what.call(i):
			return Vector3(p.x, _data.height_at(p.x, p.y), p.y)
	return null


func _clear(i: int) -> bool:
	var p := _data.cell_pos(i)
	return _data.river_dist[i] > 6.0 and _surface.homes.at(p.x, p.y).is_empty() \
			and _data.villages.all(func(v: Dictionary) -> bool: return p.distance_to(v.pos) > v.radius + 70.0) \
			and maxf(absf(p.x), absf(p.y)) > IslandData.CASTLE_HALF + 30.0


func _beach() -> Vector3:
	return _find(func(i: int) -> bool:
		var p := _data.cell_pos(i)
		return (_clear(i) and _data.inland[i] > 0.0 and _data.inland[i] < 0.05
				and _data.heights[i] > 0.1 and _data.heights[i] < 3.0 and _data.slope_at(p.x, p.y) < 0.5))


func _meadow() -> Vector3:
	return _find(func(i: int) -> bool:
		var p := _data.cell_pos(i)
		return (_clear(i) and _data.inland[i] > 0.25 and _data.heights[i] < 60.0
				and _data.slope_at(p.x, p.y) < 0.3 and _data.road_dist[i] > 8.0))


func _test_surfaces() -> void:
	var found := {"sand": _beach(), "grass": _meadow(),
			"water": _find(func(i: int) -> bool: return _data.heights[i] < -0.6 and _data.heights[i] > -1.2),
			"stone": Vector3(20.0, _data.castle_y, 40.0)}
	for wanted: String in found:
		_check(found[wanted] != null and _surface.at(found[wanted]) == wanted,
				"sol « %s » : %s" % [wanted, "introuvable" if found[wanted] == null else _surface.at(found[wanted])])
	# La place pavée d'un bourg sonne la pierre, ses abords non.
	var paved := 0
	var grass := 0
	for v in _data.villages:
		if v.tier != 2:
			continue
		var well: Vector2 = IslandData.well_of(v)
		for k in 16:
			for reach: float in [3.0, 8.0, 14.0]:
				var p := well + Vector2.from_angle(k * TAU / 16.0) * reach
				if not _surface.homes.at(p.x, p.y).is_empty():
					continue
				var got := _surface.at(Vector3(p.x, _data.height_at(p.x, p.y), p.y))
				if reach < 10.0:
					paved += 1
					_check(got == "stone", "place pavée : sol « %s » en %s" % [got, p])
				else:
					grass += int(got != "stone")
	_check(paved > 50 and grass > 20, "places essayées : %d pavées, %d alentour" % [paved, grass])
	var home: Dictionary = _surface.homes.list[0]
	var inside := Vector3(home.xf.origin.x, home.floor_y, home.xf.origin.z)
	_check(_surface.at(inside) == "wood" and _surface.indoors(inside), "plancher d'une maison")
	# Chaque bâtiment a son sol ; un lieu à ciel ouvert n'abrite de rien.
	for kind: String in HomeCatalog.HOMES:
		_check(Catalog.STEP_SURFACES.has(HomeCatalog.HOMES[kind].get("floor", "")), "%s : sans sol" % kind)
	var floors := {"ruin_tower": "stone", "ruin_chapel": "stone", "bandit_camp": "earth", "wreck": "wood"}
	for kind: String in floors:
		var seen := 0
		for site: Dictionary in _surface.homes.list:
			if _data.buildings[site.index].kind != kind:
				continue
			seen += 1
			var middle := Vector3(site.xf.origin.x, site.floor_y, site.xf.origin.z)
			_check(_surface.at(middle) == floors[kind], "%s : sol « %s »" % [kind, _surface.at(middle)])
			_check(not _surface.indoors(middle), "%s : à ciel ouvert mais abrité" % kind)
		_check(seen > 0, "aucun %s sur l'île" % kind)
	_check(not _data.bridges.is_empty(), "aucun pont")
	for bridge in _data.bridges:
		var deck: String = "stone" if bridge.get("stone", false) else BridgeCatalog.KINDS[bridge.style].floor
		_check(_surface.at(bridge.pos) == deck, "pont de %s, pas de %s" % [deck, _surface.at(bridge.pos)])
	var river: PackedVector3Array = _data.rivers[0].points
	var wet := 0
	for p in river:
		wet += int(_surface.at(Vector3(p.x, _data.height_at(p.x, p.z), p.z)) == "water")
	_check(wet > river.size() / 2, "rivière : %d point(s) mouillé(s) sur %d" % [wet, river.size()])


func _test_ambience() -> void:
	var day := {"night": 0.0, "rain": 0.0}
	var shore := AmbientSounds.measure(_data, _beach(), day, {}, false)
	var meadow := AmbientSounds.measure(_data, _meadow(), day, {}, false)
	_check(shore.sea > 0.5 and meadow.sea < 0.05, "mer : plage %.2f, pré %.2f" % [shore.sea, meadow.sea])
	_check(meadow.birds > 0.8 and meadow.crickets == 0.0 and meadow.rain == 0.0, "pré de jour : %s" % meadow)
	var night := AmbientSounds.measure(_data, _meadow(), {"night": 1.0, "rain": 0.0}, {}, false)
	_check(night.birds == 0.0 and night.crickets > 0.8, "nuit : %s" % night)
	var wet := AmbientSounds.measure(_data, _meadow(), {"night": 0.0, "rain": 1.0}, {}, false)
	_check(wet.rain > 0.9 and wet.birds == 0.0, "averse : %s" % wet)
	var roof := AmbientSounds.measure(_data, _meadow(), {"night": 0.0, "rain": 1.0}, {}, true)
	_check(roof.rain < wet.rain * 0.6, "à l'abri, la pluie s'étouffe")
	_check(meadow.village < 0.05 and meadow.forge < 0.05, "village entendu en pleine campagne")
	for v in _data.villages:
		if v.tier >= 2:
			var there := AmbientSounds.measure(_data, Vector3(v.pos.x, v.y, v.pos.y), day, {}, false)
			_check(there.village > 0.9 and there.forge > 0.9, "forge et murmure au village : %s" % there)
			break
	var at: Vector3 = _meadow()
	var out := Vector2(at.x, at.z).length()
	_check(AmbientSounds.measure(_data, at, day, {"radius": out + 200.0}, false).mist == 0.0, "brume lointaine")
	_check(AmbientSounds.measure(_data, at, day, {"radius": out - 5.0}, false).mist > 0.99, "dans la brume")


# --- Réglage ------------------------------------------------------------------

func _write_temp(text: String) -> void:
	var file := FileAccess.open(TEMP, FileAccess.WRITE)
	file.store_string(text)


func _test_settings() -> void:
	var usual := Settings.defaults()
	DirAccess.remove_absolute(TEMP)
	_check(Settings.load_settings(TEMP) == usual, "fichier absent")
	for bad: String in ["", "{", "[1,2]", "\u00e9\u00e9", "{\"master\":\"fort\",\"muted\":3}",
			"{\"master\":-4}", "x".repeat(10000)]:
		_write_temp(bad)
		_check(Settings.load_settings(TEMP) == usual, "fichier abîmé : %s" % bad.left(30))
	_write_temp("{\"master\":7,\"effects\":0}")
	var odd := Settings.load_settings(TEMP)
	_check(odd.master == 1.0 and odd.effects == 0.0 and odd.ambience == usual.ambience, "valeurs bornées")
	Settings.save_settings({"master": 0.5, "effects": 0.25, "ambience": 0.0, "muted": true}, TEMP)
	var back := Settings.load_settings(TEMP)
	_check(back.master == 0.5 and back.effects == 0.25 and back.ambience == 0.0 and back.muted, "aller et retour")
	DirAccess.remove_absolute(TEMP)
	Settings.apply(back)
	var ambience := AudioServer.get_bus_index(Settings.AMBIENCE)
	_check(AudioServer.is_bus_mute(0) and AudioServer.is_bus_mute(ambience), "coupure et ambiance à zéro")
	Settings.apply(usual)
	_check(not AudioServer.is_bus_mute(0) and not AudioServer.is_bus_mute(ambience), "son rétabli")
	_check(is_equal_approx(AudioServer.get_bus_volume_db(0), linear_to_db(usual.master)), "volume général")


# --- Lecteurs -----------------------------------------------------------------

func _test_pool() -> void:
	var pool := SoundPlayer.new()
	root.add_child(pool)
	pool.setup(_library)
	var limit: int = Catalog.SOUNDS.step_grass.limit
	_check(not pool.play("step_grass", Vector3(100, 0, 0)), "son hors de portée joué")
	for k in limit:
		pool.play("step_grass", Vector3(10 + k, 0, 0))
	_check(pool.busy("step_grass") == limit, "limite : %d" % pool.busy("step_grass"))
	_check(not pool.play("step_grass", Vector3(20, 0, 0)), "un plus lointain a pris la place")
	_check(pool.play("step_grass", Vector3(1, 0, 0)) and pool.busy("step_grass") == limit,
			"le plus proche doit remplacer le plus lointain")
	for name: String in Catalog.SOUNDS:
		for k in 12:
			pool.play(name, Vector3(2 + k * 0.5, 0, 0))
			pool.play_own(name)
	_check(pool.busy() <= Catalog.VOICES + Catalog.UI_VOICES, "lecteurs : %d" % pool.busy())
	_check(pool.get_child_count() == Catalog.VOICES + Catalog.UI_VOICES, "des lecteurs ont été créés")
	for name: String in Catalog.SOUNDS:
		_check(pool.busy(name) <= 2 * int(Catalog.SOUNDS[name].limit), "%s : trop à la fois" % name)
	# Tout est pris : un son important et proche passe quand même.
	_check(pool.play("death", Vector3(1, 0, 0)), "un son important se tait quand tout est pris")
	pool.stop_all()
	_check(pool.busy() == 0, "arrêt")
	root.remove_child(pool)
	pool.free()


## Les voix des habitants : peu à la fois, à portée, et jamais à la place d'un autre son.
func _test_talk() -> void:
	var pool := SoundPlayer.new()
	root.add_child(pool)
	pool.setup(_library)
	pool.set_process(false)
	var heard: Array = []
	pool.played.connect(func(name: String, _p: Vector3, gain: float, _o: bool) -> void: heard.append([name, gain]))
	var talk := TalkVoice.new()
	talk.setup(pool)
	var syllables := Voice.of(Characters.of(1, 1001), "Holà ! Vous venez de la côte ?", "welcome", 4.0)
	var speaker := func(id: int, distance: float, priority := 3) -> Dictionary:
		return {"id": id, "priority": priority, "syllables": syllables,
				"where": func() -> Vector3: return Vector3(distance, 0, 0), "loud": func() -> float: return 1.0}
	_check(not talk.start(speaker.call(1, VoiceRules.RANGE + 1.0)), "voix entendue hors de portée")
	_check(talk.start(speaker.call(1, 4.0)) and heard.size() == 1, "la première syllabe attend")
	_check(talk.start(speaker.call(2, 6.0)), "deuxième voix refusée")
	_check(not talk.start(speaker.call(3, 8.0)) and talk.count() == VoiceRules.MAX_VOICES, "trop de voix")
	_check(talk.start(speaker.call(3, 2.0)) and talk.speaking(3) and not talk.speaking(2), "le plus proche ne passe pas")
	_check(talk.start(speaker.call(4, 9.0, 9)) and talk.speaking(4), "un cri ne passe pas")
	_check(talk.count() == VoiceRules.MAX_VOICES, "trop de voix : %d" % talk.count())
	heard.clear()
	for k in 200:
		pool._process(1.0 / 60.0)
		talk.tick(1.0 / 60.0)
		_check(pool.busy("talk") <= VoiceRules.MAX_VOICES * VoiceRules.OVERLAP, "trop de syllabes à la fois")
	_check(talk.count() == 0 and heard.size() >= syllables.size(), "la voix ne finit pas : %d" % heard.size())
	var mute := {"on": true}
	var cut: Dictionary = speaker.call(5, 3.0)
	cut.where = func() -> Vector3: return Vector3(3, 0, 0) if mute.on else Vector3.INF
	talk.start(cut)
	mute.on = false
	heard.clear()
	talk.tick(0.5)
	_check(talk.count() == 0 and heard.is_empty(), "une bulle partie parle encore")
	# Tous les lecteurs pris par des pas, même plus lointains : la voix se tait.
	pool.stop_all()
	var taken := 0
	for name: String in Catalog.SOUNDS:
		if name != "talk":
			for k in int(Catalog.SOUNDS[name].limit):
				if taken < Catalog.VOICES and pool.play(name, Vector3(0.5 * Catalog.SOUNDS[name].range, 0, 0)):
					taken += 1
	_check(pool.busy() == Catalog.VOICES, "lecteurs pas tous pris : %d" % pool.busy())
	_check(not pool.play("talk", Vector3(0.1, 0, 0)), "la voix a pris la place d'un autre son")
	for name: String in Catalog.SOUNDS:
		if name != "talk":
			_check(int(Catalog.SOUNDS[name].priority) > VoiceRules.PRIORITY, "%s : sous la voix" % name)
	for name: String in ["step_grass", "step_stone", "hit_blade", "swing_light"]:
		_check(Catalog.SOUNDS[name].volume > VoiceRules.VOLUME, "voix plus forte que %s" % name)
	root.remove_child(pool)
	pool.free()


## Ce qui sort : un son proche n'est pas amplifié au-delà du mien, et une mêlée ne sature pas.
func _test_output() -> void:
	Settings.apply({"master": 1.0, "effects": 1.0, "ambience": 1.0, "muted": false})
	var meter := OutputMeter.new()
	meter.open(self)
	var pool := SoundPlayer.new()
	root.add_child(pool)
	pool.setup(_library)
	await process_frame
	var mine := await meter.peak(pool, func() -> void: pool.play_own("step_stone"))
	var near := await meter.peak(pool, func() -> void: pool.play("step_stone", Vector3(0, 0, -1)))
	var far := await meter.peak(pool, func() -> void: pool.play("step_stone", Vector3(0, 0, -5)))
	print("sortie d'un pas : à moi %.1f dB, à 1 m %.1f dB, à 5 m %.1f dB" % [mine, near, far])
	_check(mine > -40.0 and far > -60.0, "rien ne sort : la mesure ne vaut rien")
	_check(near <= mine + 0.5, "à 1 m plus fort que moi : %.1f contre %.1f dB" % [near, mine])
	_check(far <= near + 0.5, "à 5 m plus fort qu'à 1 m")
	var melee := await meter.peak(pool, func() -> void:
		for name: String in ["hit_heavy", "hit_blade", "block", "parry", "guard_break", "death"]:
			pool.play_own(name)
			pool.play(name, Vector3(0, 0, -1)))
	print("mêlée de 12 sons : crête %.2f dB" % melee)
	_check(melee < -0.5, "la mêlée atteint %.2f dB" % melee)
	root.remove_child(pool)
	pool.free()
	meter.close()
	Settings.apply(Settings.defaults())


# --- Signaux ------------------------------------------------------------------

func _open() -> void:
	_sounds = SoundPlayer.new()
	root.add_child(_sounds)
	_sounds.setup(_library)
	_sounds.played.connect(func(name: String, pos: Vector3, gain: float, own: bool) -> void:
		_heard.append({"name": name, "pos": pos, "gain": gain, "own": own}))
	_player = FakePlayer.new()
	root.add_child(_player)
	_player.global_position = _meadow()
	_sounds.listener = _player.global_position
	_client = MatchClient.new()
	_client.data = _data
	_client.my_id = 1
	_client.me.weapons = ["sword", "bow"]
	_game = GameSounds.new()
	root.add_child(_game)
	_game.setup(_client, _player, _sounds, _surface)
	_game.set_process(false) # le test fait avancer le temps lui-même
	_sounds.set_process(false)


func _close() -> void:
	for node: Node in [_game, _sounds, _player]:
		root.remove_child(node)
		node.free()


func _tick(seconds := STEP) -> void:
	for k in maxi(roundi(seconds / STEP), 1):
		_frame(STEP)


## Une image d'une partie qui avance : un serveur vivant fait avancer l'heure.
func _frame(delta: float) -> void:
	_client.time += delta
	_game._process(delta)
	_sounds._process(delta)


func _near(distance: float) -> Vector3:
	return _player.global_position + Vector3(distance, 0, 0)


func _fighter(id: int, distance: float, more := {}) -> void:
	var info := {"id": id, "pos": _near(distance), "speed": 0.0, "weapon": "sword", "crouch": false,
			"draw": -1.0, "mount": ""}
	info.merge(more, true)
	_client.fighters[id] = info


func _creature(id: int, kind: String, distance: float, speed := 0.0, rider := 0) -> void:
	_client.creatures[id] = {"id": id, "kind": kind, "pos": _near(distance), "speed": speed,
			"weapon": Creatures.KINDS[kind].get("weapon", "fists"), "rider": rider}


func _names() -> Array:
	var out := _heard.map(func(h: Dictionary) -> String: return h.name)
	_heard.clear()
	_sounds.stop_all()
	return out


func _expect(names: Array, what: String) -> void:
	var got := _names()
	_check(got == names, "%s : %s au lieu de %s" % [what, got, names])


func _test_signals() -> void:
	_open()
	_fighter(2, 4.0)
	for weapon: String in ["fists", "dagger", "sword", "axe", "spear", "lordblade"]:
		_client.fighter_attacked.emit(2, weapon)
		_expect([Catalog.WEAPON_SOUNDS[weapon].swing], "élan %s" % weapon)
		_client.fighter_hurt.emit(3, 2, 10.0) # 3 inconnu : rien
		_fighter(3, 5.0)
		_client.fighter_hurt.emit(3, 2, 10.0)
		_expect([Catalog.WEAPON_SOUNDS[weapon].hit, "hurt"], "impact %s" % weapon)
		_client.fighters.erase(3)
	for ranged: Array in [["bow", "bow_release"], ["crossbow", "crossbow"]]:
		_client.fighter_attacked.emit(2, ranged[0])
		_expect([], "pas d'élan pour %s" % ranged[0])
		_client.arrow_fired.emit(7, 2, _near(4.0), Vector3.FORWARD, 40.0, ranged[0])
		_expect([ranged[1]], "tir %s" % ranged[0])
		_client.arrow_ended.emit(7, _near(30.0) + Vector3.UP)
		_expect([], "flèche plantée au-delà de sa portée")
		_client.arrow_ended.emit(8, _near(12.0) + Vector3.UP)
		_expect(["arrow_stick"], "flèche plantée")
	_tick()
	_client.arrow_ended.emit(9, _near(4.0) + Vector3.UP * 1.2)
	_expect([], "flèche dans un corps")
	_client.fighter_blocked.emit(2, 1, false, false)
	_expect(["block"], "coup bloqué")
	_client.fighter_blocked.emit(2, 1, true, false)
	_expect(["parry"], "parade")
	_client.fighter_blocked.emit(2, 1, false, true)
	_expect(["guard_break"], "garde brisée")
	_client.headshot.emit(2, 1)
	_check(_heard.size() == 1 and _heard[0].own, "mon tir à la tête")
	_expect(["headshot"], "tête")
	_fighter(3, 200.0) # très loin : je l'entends quand même, une seule fois
	_client.headshot.emit(3, 1)
	_expect(["headshot"], "tête au loin")
	_client.headshot.emit(2, 3)
	_check(_heard.size() == 1 and not _heard[0].own, "tête d'un autre : sur sa cible")
	_expect(["headshot"], "tête d'un autre")
	_client.fighters.erase(3)
	_test_confirm()
	_client.fighter_rolled.emit(2, Vector3.FORWARD)
	_expect(["roll"], "roulade")
	_client.item_picked.emit(2, 4)
	_expect(["pickup"], "objet ramassé par un autre")
	_client.chest_opened.emit(1, 0)
	_check(_heard.size() == 1 and _heard[0].own, "mon coffre est à moi")
	_expect(["chest_open"], "coffre")
	_client.traded.emit()
	_expect(["trade"], "échange")
	_client.too_tired.emit()
	_expect(["tired"], "à bout de souffle")
	_client.gates_opened.emit()
	var keep: Vector3 = _heard[0].pos if _heard.size() == 1 else Vector3.INF
	_check(not keep.is_equal_approx(Vector3.INF) and not _heard[0].own and Vector2(keep.x, keep.z).is_zero_approx()
			and is_equal_approx(keep.y, _data.height_at(0.0, 0.0) + Catalog.KEEP_BELL), "la cloche du château vient du donjon")
	_expect(["gates"], "portes")
	var bell: Dictionary = Catalog.SOUNDS.gates
	_check(bell.range >= 2000.0 and bell.open and bell.len >= 10.0, "la cloche du château porte loin")
	var ears := _sounds.listener
	for b in _data.buildings:
		if b.kind == "castle_gate":
			_sounds.listener = b.pos + Vector3(3.0, 1.6, 0.0)
			break
	_client.gates_opened.emit()
	_expect(["gates", "gate_doors"], "près d'une porte : la cloche et les vantaux")
	_sounds.listener = ears
	_client.fighter_attacked.emit(1, "sword")
	_check(_heard.size() == 1 and _heard[0].own, "mon coup est à moi")
	_names()
	_client.fighter_hurt.emit(1, 0, 1.0)
	_check(_heard.size() == 1 and _heard[0].gain < 1.0, "la brume blesse en sourdine")
	_expect(["hurt"], "brume")
	# Ma roulade : tout de suite, et pas deux fois.
	_player.action_requested.emit("roll", 0)
	_client.fighter_rolled.emit(1, Vector3.FORWARD)
	_expect(["roll"], "ma roulade")
	# Soin : au début, et à la fin seulement s'il a réussi.
	_client.me.hp = 40.0
	_client.me.heal_left = 2.0
	_tick()
	_expect(["heal"], "soin")
	_client.me.heal_left = 0.0
	_client.me.hp = 70.0
	_tick()
	_expect(["heal_done"], "soin fini")
	_client.me.heal_left = 2.0
	_tick()
	_client.heal_interrupted.emit()
	_client.me.heal_left = 0.0
	_tick()
	_expect(["heal"], "soin interrompu")
	# Un mort a déjà quitté la vue quand on l'apprend.
	_tick()
	_client.fighters.erase(2)
	_client.fighter_died.emit(2, 1, "sword", 30)
	_expect(["death"], "mort")
	# Bêtes et habitants.
	for kind: String in ["wolf", "bear", "boar"]:
		_creature(1000, kind, 6.0)
		_client.fighter_attacked.emit(1000, Creatures.KINDS[kind].weapon)
		_expect([kind + "_cry"], "attaque %s" % kind)
		_client.creature_slain.emit(1000, 1, kind)
		_expect([kind + "_cry"], "mort %s" % kind)
		_client.creatures.clear()
		_tick(1.5)
		_names()
	_creature(1001, "deer", 20.0, 1.0)
	_tick()
	_creature(1001, "deer", 20.0, 7.0)
	_tick()
	_check("deer_cry" in _names(), "le cerf ne crie pas en fuyant")
	_tick(1.0)
	_check(not "deer_cry" in _names(), "le cerf crie sans arrêt")
	_client.creatures.clear()
	_creature(1002, "soldier", 8.0)
	_creature(1003, "farmer", 3.0)
	_client.crime_seen.emit("theft")
	_check(_heard.size() == 1 and _heard[0].pos.is_equal_approx(_near(8.0)), "l'alarme vient du garde")
	_expect(["alarm"], "alarme")
	_client.creature_slain.emit(1003, 1, "farmer")
	_expect(["death"], "mort d'un habitant")
	_client.creatures.clear()
	_client.crime_seen.emit("theft")
	_expect([], "alarme sans témoin visible")


## Ce que le client ne voit pas ne s'entend pas.
## Le « toc » du tireur : au loin seulement, pour moi seul, jamais avec le tintement de tête.
func _test_confirm() -> void:
	_fighter(3, 40.0)
	_client.fighter_hurt.emit(3, 1, 10.0)
	_tick()
	_check(_heard.any(func(h: Dictionary) -> bool: return h.name == "hit_confirm" and h.own), "toc au loin")
	_names()
	_client.fighter_hurt.emit(3, 1, 10.0)
	_client.headshot.emit(3, 1)
	_tick()
	var names := _names()
	_check(names.has("headshot") and not names.has("hit_confirm"), "tête sans toc : %s" % [names])
	for case: Array in [[3, 2, 40.0], [3, 1, 2.0]]: # le coup d'un autre ; le mien au contact
		_fighter(3, case[2])
		_client.fighter_hurt.emit(case[0], case[1], 10.0)
		_tick()
		_check(not _names().has("hit_confirm"), "toc de trop : %s" % [case])
	_client.fighters.erase(3)


## Tout ce qu'on vient d'entendre est ce son-là, et vient de là.
func _only(name: String, pos: Vector3) -> bool:
	return _heard.all(func(h: Dictionary) -> bool:
		return h.name == name and not h.own and h.pos.is_equal_approx(pos))


## Pouvoirs : l'appel des autels éveillés, une note par pierre pendant la prière, la boule de
## feu de l'incantation à l'explosion.
func _test_powers() -> void:
	var notes: Array = Catalog.ALTAR.notes
	var whole: float = PowerRules.ALTAR.channel
	var stones := _near(3.0)
	_client.fighters.clear()
	_client.creatures.clear()
	_tick(1.5)
	_names()
	_game.altars = [{"power": "dash", "pos": stones}, {"power": "fire", "pos": _near(500.0)},
			{"power": "sprint", "pos": _near(-9.0)}]
	_client.me.altars = 1 << 2 # le troisième dort, le deuxième est trop loin
	_tick(float(Catalog.ALTAR.every) + STEP)
	_check(_heard.size() in [1, 2] and _only(Catalog.EVENTS.altar, stones), "appel des autels : %s" % [_heard])
	_client.me.altars = 7 # tous dorment : on n'entend plus que les prières
	_names()
	_fighter(3, 4.0, {"channel": true})
	for id: int in [1, 3]:
		_client.me.channel = whole if id == 1 else -1.0
		_client.altar_woken.emit(id, 0)
		_tick(whole * 0.5)
		var half := _heard.size()
		_tick(whole * 0.5)
		_check(half >= 2 and half < notes.size() and _heard.size() == notes.size()
				and _only(Catalog.EVENTS.prayer, stones), "prière de %d : %d puis %s" % [id, half, _heard])
		_names()
	# Interrompue, plus une note ; un autel inconnu ne fait rien.
	_client.me.channel = whole
	_client.altar_woken.emit(1, 0)
	_tick(whole * 0.5)
	_client.me.channel = -1.0
	_names()
	_client.altar_woken.emit(3, 99)
	_tick(whole)
	_expect([], "prière interrompue")
	var steps := {
		"fire": _client.power_used.emit.bind(3, "fire"), "sprint": _client.power_used.emit.bind(3, "sprint"),
		"leap": _client.power_used.emit.bind(3, "leap"), "dash": _client.fighter_dashed.emit.bind(3, Vector3.RIGHT),
		"power_gain": _client.power_gained.emit.bind(3, "fire"),
		"throw": _client.fireball_fired.emit.bind(1, _near(4.0), Vector3.RIGHT),
		"boom": _client.fireball_ended.emit.bind(1, _near(20.0)),
	}
	for event: String in steps:
		(steps[event] as Callable).call()
		_expect([Catalog.EVENTS[event]], event)
	# Mon saut s'entend dès mon geste ; l'annonce du serveur ne le répète pas.
	_player.action_requested.emit("jump", 0)
	_expect([Catalog.EVENTS.leap], "mon saut")
	_client.power_used.emit(1, "leap")
	_expect([], "mon saut, annoncé par le serveur")
	# L'incantation s'entend jusqu'au moment où la boule part.
	_check(is_equal_approx(Catalog.SOUNDS[Catalog.EVENTS.fire].len, PowerRules.POWERS.fire.cast), "durée de l'incantation")
	_game.altars = []
	_client.fighters.clear()


## Un dragon crie une chose à la fois : un mot coupe son rugissement, et il ne rugit pas par-dessus un mot.
func _test_dragon_voice() -> void:
	var kind: String = _data.dragon.kind
	var word: String = Catalog.DRAGON_VOICES[kind].word[0]
	var roar: String = Catalog.DRAGON_VOICES[kind].roar[0]
	_client.creatures[900] = {"id": 900, "kind": kind, "pos": _near(20.0), "speed": 0.0}
	_names()
	_client.dragon_news.emit("dragon_roar", {"pos": _near(20.0)})
	_check(_sounds.busy(roar) == 1, "le dragon ne rugit pas")
	_client.boss_warned.emit(900, "dragon_breath", [], 2.0)
	_check(_sounds.busy(word) == 1 and _sounds.busy(roar) == 0, "un mot ne coupe pas son rugissement")
	_client.dragon_news.emit("dragon_roar", {"pos": _near(20.0)})
	_check(_sounds.busy(word) == 1 and _sounds.busy(roar) == 0, "il rugit par-dessus un mot")
	_names()
	_game._later.clear()
	_client.creatures.clear()


func _test_silences() -> void:
	_client.fighters.clear()
	_client.creatures.clear()
	_tick(1.5)
	_names()
	_client.fighter_attacked.emit(40, "axe")
	_client.arrow_fired.emit(20, 40, _near(5.0), Vector3.FORWARD, 40.0, "bow")
	_client.fighter_hurt.emit(40, 41, 10.0)
	_client.fighter_blocked.emit(40, 41, true, false)
	_client.headshot.emit(40, 41)
	_client.fighter_died.emit(40, 41, "axe", 20)
	_client.fighter_rolled.emit(40, Vector3.FORWARD)
	_client.item_picked.emit(40, 2)
	_client.chest_opened.emit(40, 2)
	_client.creature_slain.emit(1040, 41, "wolf")
	_expect([], "un invisible fait du bruit")


func _listen(distance: float, more: Dictionary, seconds := 2.0) -> Array[Dictionary]:
	_client.fighters.clear()
	_tick(1.5)
	_names()
	_fighter(2, distance, more)
	for k in roundi(seconds / STEP):
		_frame(STEP)
	var out := _heard.duplicate()
	_names()
	return out


func _test_movement() -> void:
	var walk := _listen(5.0, {"speed": Rules.WALK_SPEED})
	_check(walk.size() >= 4 and walk.all(func(h: Dictionary) -> bool: return h.name == "step_grass"),
			"pas de marche : %d" % walk.size())
	var run := _listen(5.0, {"speed": Rules.RUN_SPEED})
	_check(run.size() > walk.size() and run[0].gain > walk[0].gain, "course plus fréquente et plus forte")
	_check(_listen(25.0, {"speed": Rules.WALK_SPEED}).is_empty(), "marche entendue à 25 m")
	_check(not _listen(25.0, {"speed": Rules.RUN_SPEED}).is_empty(), "course inaudible à 25 m")
	var sneak := {"speed": Rules.CROUCH_SPEED, "crouch": true}
	_check(_listen(6.0, sneak).is_empty(), "accroupi entendu à 6 m")
	for h in _listen(1.5, sneak):
		_check(h.gain < 0.2, "accroupi trop fort : %.2f" % h.gain)
	_check(_listen(2.0, {"crouch": true}).is_empty(), "caché et immobile : muet")
	_check(_listen(12.0, {"crouch": true, "draw": 0.5}).is_empty(), "arc bandé accroupi entendu à 12 m")
	var draw := _listen(8.0, {"draw": 0.5})
	_check(draw.size() == 1 and draw[0].name == "bow_draw", "arc bandé : une fois")
	for gait: Array in [[4.0, "hoof_walk"], [7.0, "hoof_trot"], [11.3, "hoof_gallop"]]:
		var ride := _listen(10.0, {"speed": gait[0], "mount": "horse"})
		_check(not ride.is_empty() and ride.all(func(h: Dictionary) -> bool: return h.name == gait[1]),
				"sabots à %.1f m/s" % gait[0])
	_creature(1100, "horse", 10.0, 11.0, 2)
	_check(_listen(40.0, {}).is_empty(), "le cheval monté double les sabots de son cavalier")
	_client.creatures.clear()
	_client.fighters.clear()
	_tick(1.5)
	_names()
	# Mes pas, sans position ; immobile, rien.
	_player.velocity = Vector3(Rules.WALK_SPEED, 0, 0)
	_tick(2.0)
	_check(_heard.size() >= 4 and _heard.all(func(h: Dictionary) -> bool: return h.own), "mes pas")
	_names()
	_player.velocity = Vector3.ZERO
	_tick(2.0)
	_expect([], "immobile")
	_client.me.draw = 0.3
	_tick()
	_expect(["bow_draw"], "je bande mon arc")
	_client.me.draw = -1.0


## Partie gagnée ou serveur muet : le dernier instantané garde des vitesses, sans bruit.
func _test_frozen() -> void:
	_client.fighters.clear()
	_client.creatures.clear()
	_tick(1.5)
	_fighter(2, 4.0, {"speed": Rules.RUN_SPEED})
	_fighter(3, 6.0, {"speed": 11.0, "mount": "horse"})
	_creature(1300, "deer", 10.0, 1.0)
	_player.velocity = Vector3(Rules.RUN_SPEED, 0, 0)
	_tick(1.0)
	_check(not _names().is_empty(), "partie en cours : aucun bruit")
	_creature(1300, "deer", 10.0, 7.0) # se mettrait à fuir
	_client.winner_id = 1
	_tick(2.0)
	_expect([], "après la victoire, on marche encore à l'oreille")
	_client.winner_id = 0
	_tick(1.0)
	_names()
	# Connexion perdue : plus d'instantané, donc l'heure s'arrête.
	for k in roundi((Catalog.STALE_SECONDS + 0.1) / STEP):
		_game._process(STEP)
		_sounds._process(STEP)
	_names()
	for k in 40:
		_game._process(STEP)
		_sounds._process(STEP)
	_expect([], "sans instantané nouveau, on marche encore à l'oreille")
	_tick(1.0)
	_check(not _names().is_empty(), "le serveur revient : toujours muet")
	_player.velocity = Vector3.ZERO
	_client.fighters.clear()
	_client.creatures.clear()


## Les gestes possibles accroupi (le serveur relève pour bander l'arc) sont étouffés.
func _test_crouched_gestures() -> void:
	_client.fighters.clear()
	_tick(1.5)
	_names()
	var quiet: Dictionary = Catalog.CROUCH_QUIET
	for event: Array in [["pickup", _client.item_picked], ["chest_open", _client.chest_opened]]:
		var signal_: Signal = event[1]
		_fighter(2, 3.0)
		signal_.emit(2, 0)
		var loud: float = _heard[0].gain
		_names()
		_fighter(2, 3.0, {"crouch": true})
		signal_.emit(2, 0)
		_check(_heard.size() == 1 and is_equal_approx(_heard[0].gain, loud * quiet.gain),
				"%s accroupi : %s" % [event[0], _heard])
		_names()
		_fighter(2, float(Catalog.SOUNDS[event[0]].range) * float(quiet.reach) + 1.0, {"crouch": true})
		signal_.emit(2, 0)
		_expect([], "%s accroupi porte trop loin" % event[0])
		_player.crouching = true
		signal_.emit(1, 0)
		_check(_heard.size() == 1 and _heard[0].own and is_equal_approx(_heard[0].gain, quiet.gain),
				"%s, moi accroupi : %s" % [event[0], _heard])
		_names()
		_player.crouching = false
		_client.fighters.clear()
	_player.crouching = true
	_client.me.hp = 40.0
	_client.me.heal_left = 2.0
	_tick()
	_client.me.heal_left = 0.0
	_client.me.hp = 70.0
	_tick()
	_check(_heard.size() == 2 and _heard.all(func(h: Dictionary) -> bool:
			return is_equal_approx(h.gain, quiet.gain)), "soin accroupi : %s" % [_heard])
	_names()
	_player.crouching = false
	# Un coup reçu, lui, ne s'étouffe pas.
	_fighter(2, 3.0, {"crouch": true})
	_client.fighter_hurt.emit(2, 0, 5.0)
	_check(_heard.size() == 1 and is_equal_approx(_heard[0].gain, Catalog.MIST_HURT_GAIN), "cri étouffé")
	_names()
	_client.fighters.clear()


func _test_outlaw_alarm() -> void:
	_client.creatures.clear()
	_creature(1002, "bandit", 3.0)
	_client.crime_seen.emit("theft")
	_expect([], "un bandit donne l'alarme")
	_creature(1003, "farmer", 9.0)
	_client.crime_seen.emit("theft")
	_check(_heard.size() == 1 and _heard[0].pos.is_equal_approx(_near(9.0)), "l'alarme sort d'un bandit")
	_names()
	_client.creatures.clear()


## Un mur entre la source et moi étouffe un peu ; sans mur, rien ne change.
func _test_walls() -> void:
	_client.fighters.clear()
	var home: Dictionary = {}
	for candidate: Dictionary in _surface.homes.list:
		if _data.buildings[candidate.index].kind == "house":
			home = candidate
			break
	var half: Vector2 = home.half
	var inside: Vector3 = home.xf * Vector3(0, 0.1, 0)
	var behind: Vector3 = home.xf * Vector3(0, 0, -half.y - 2.0) # dos à la maison, sans fenêtre au milieu
	var before := _sounds.listener
	_sounds.listener = behind + Vector3.UP * 1.6
	_check(_surface.walled(_sounds.listener, inside + Vector3.UP * 1.2), "le mur du fond n'arrête rien")
	_check(_sounds.play("block", inside), "son derrière un mur perdu")
	_check(is_equal_approx(_heard[0].gain, Catalog.WALL.gain), "pas étouffé : %.2f" % _heard[0].gain)
	_names()
	_sounds.play("block", behind + Vector3(0.5, 0, 0))
	_check(_heard.size() == 1 and _heard[0].gain == 1.0, "étouffé sans mur")
	_names()
	_sounds.listener = before
	# Coût d'un départ de son, sur des trajets de toutes longueurs autour des villages.
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	var from := Time.get_ticks_usec()
	const RAYS := 3000
	var hidden := 0
	for k in RAYS:
		var centre: Vector2 = _data.villages[k % _data.villages.size()].pos
		var a := centre + Vector2(rng.randf_range(-30, 30), rng.randf_range(-30, 30))
		var b := a + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(2.0, 75.0)
		hidden += int(_surface.walled(Vector3(a.x, _data.height_at(a.x, a.y) + 1.6, a.y),
				Vector3(b.x, _data.height_at(b.x, b.y) + 1.2, b.y)))
	var each := (Time.get_ticks_usec() - from) / float(RAYS)
	print("un mur cherché en %.1f µs (%d %% des trajets barrés)" % [each, roundi(hidden * 100.0 / RAYS)])
	_check(each < 200.0, "recherche des murs trop lente : %.1f µs" % each)


## Cinquante combattants qui courent autour de moi, et vingt bêtes.
func _test_cost() -> void:
	var spot := _player.global_position
	for v in _data.villages:
		if v.tier == 3:
			_player.global_position = Vector3(v.pos.x, v.y, v.pos.y)
			_sounds.listener = _player.global_position + Vector3.UP * 1.6
			break
	_client.fighters.clear()
	for k in 49:
		_fighter(2 + k, 3.0 + k * 1.5, {"speed": Rules.RUN_SPEED})
	for k in 20:
		_creature(1200 + k, "wolf" if k % 2 == 0 else "horse", 5.0 + k * 3.0, 6.0)
	const FRAMES := 600
	var from := Time.get_ticks_usec()
	for k in FRAMES:
		_frame(1.0 / 60.0)
		_check_pool()
	var each := (Time.get_ticks_usec() - from) / 1000.0 / FRAMES
	print("coût avec 50 combattants et 20 bêtes : %.3f ms par image, %d sons en 10 s" % [each, _heard.size()])
	_check(each < 3.0, "coût par image : %.3f ms" % each)
	_check(_heard.size() > 100, "trop peu de sons : %d" % _heard.size())
	_names()
	_player.global_position = spot
	_sounds.listener = spot


func _check_pool() -> void:
	if _sounds.busy() > Catalog.VOICES + Catalog.UI_VOICES:
		_check(false, "trop de lecteurs : %d" % _sounds.busy())


# --- Une vraie partie ---------------------------------------------------------

func _test_game() -> void:
	var saved := FileAccess.get_modified_time(Settings.PATH) if FileAccess.file_exists(Settings.PATH) else 0
	var main: Node = load("res://src/main.tscn").instantiate()
	main.match_mode = "solo"
	root.add_child(main)
	var names := {}
	for island in 2:
		while main._thread != null or main.player == null:
			await process_frame
		var sound: Node = main._sound
		sound.library.finish()
		if island == 0:
			sound.player.played.connect(func(name: String, _p: Vector3, _g: float, _o: bool) -> void:
				names[name] = true)
		for k in 240:
			await physics_frame
			await process_frame
		_check(sound.ambient.current.values().any(func(v: float) -> bool: return v > 0.0), "aucune ambiance")
		_check(sound.game != null and sound.player.busy() <= Catalog.VOICES + Catalog.UI_VOICES, "son non branché")
		if island == 0:
			var nodes: int = sound.get_child_count()
			main.new_island(2)
			while main._thread == null:
				await process_frame
			_check(sound.game == null and sound.get_child_count() < nodes, "son non détaché entre deux îles")
	# Une annonce, un son : le HUD ne joue plus les siens, les portes n'appellent pas le cor.
	var hud: Node = main._hud
	_check(hud.find_children("*", "AudioStreamPlayer", true, false).is_empty(), "le HUD joue ses propres sons")
	names.clear()
	hud._on_gates()
	_check(not names.has("horn"), "le cor double le son des portes")
	hud._show_banner("Essai")
	_check(names.has("horn"), "annonce muette")
	# Un bouton cliqué fait « clic », et le réglage change le bus sans rien écrire.
	names.clear()
	main._sound_panel.open(main._sound.values)
	main._sound_panel.sliders.effects.value = 0.3
	main._sound_panel.mute.button_pressed = true
	main._sound_panel.mute.pressed.emit()
	_check(names.has("click"), "clic muet")
	_check(AudioServer.is_bus_mute(0) and main._sound.values.effects == 0.3, "réglage sans effet")
	var now := FileAccess.get_modified_time(Settings.PATH) if FileAccess.file_exists(Settings.PATH) else 0
	_check(now == saved, "réglage écrit pendant un test")
	main._sound.set_values(Settings.defaults())
	# Le curseur s'entend tout de suite mais n'écrit qu'au relâchement ; K coupe en partie.
	var system: Node = main._sound
	system.path = TEMP
	system.keep_saves = true
	DirAccess.remove_absolute(TEMP)
	main._sound_panel.sliders.effects.value = 0.6
	_check(system.values.effects == 0.6 and not FileAccess.file_exists(TEMP), "écrit pendant le glissement")
	main._sound_panel.sliders.effects.drag_ended.emit(true)
	_check(Settings.load_settings(TEMP).effects == 0.6, "pas écrit au relâchement")
	main._sound_panel.sliders.effects.value = 0.4
	main._sound_panel.close()
	_check(Settings.load_settings(TEMP).effects == 0.4, "pas écrit à la fermeture")
	var muted: bool = system.values.muted
	var key := InputEventKey.new()
	key.keycode = Settings.MUTE_KEY
	key.physical_keycode = Settings.MUTE_KEY
	key.pressed = true
	main._unhandled_input(key)
	_check(system.values.muted != muted and AudioServer.is_bus_mute(0) != muted, "K ne coupe pas le son")
	_check(Settings.load_settings(TEMP).muted != muted, "coupure non gardée")
	main._unhandled_input(key)
	_check(system.values.muted == muted, "K ne rétablit pas le son")
	_check("K : couper le son" in Hud.match_help(), "touche absente de l'aide")
	system.keep_saves = false
	DirAccess.remove_absolute(TEMP)
	main._sound.set_values(Settings.defaults())
	root.remove_child(main)
	main.free()
