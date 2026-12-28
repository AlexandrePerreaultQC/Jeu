extends SceneTree
## Gens de l'île (src/creatures/folk.gd) : modèles présents et complets, cousus et tenus comme il faut,
## armes et lumières à eux, un clan de gobelins par terrier.
## godot --headless --path . -s tests/folk_test.gd [-- --seeds=2]

const IslandGenerator := preload("res://src/world/island_generator.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Breeds := preload("res://src/creatures/breeds.gd")
const Folk := preload("res://src/creatures/folk.gd")
const Rules := preload("res://src/game/rules.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const ResidentView := preload("res://src/view/resident_view.gd")
const FolkLooks := preload("res://src/view/folk_looks.gd")
const Bearing := preload("res://src/view/bearing.gd")
const Glow := preload("res://src/view/breed_looks.gd")
const Body := preload("res://src/view/body_parts.gd")
const LootView := preload("res://src/view/loot_view.gd")
const Gestures := preload("res://src/view/gestures.gd")
const PackedMesh := preload("res://src/view/packed_mesh.gd")
const Decor := preload("res://src/view/decor.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const MOST_TRIANGLES := 41000 ## dessinés pour une personne de près, armes comprises
const FAR_SHAPES := 3
const HOLDERS: Array[String] = ["torse", "bassin", "tete", "bras_d", "bras_g", "arme", "ecu"] ## où une lumière s'accroche
const REACH := 0.35 ## une arme à soi a la longueur de celle du jeu, à cette part près

var _errors := ErrorCounter.new()
var _started := false
var _checks := 0
var _failures := 0


func _process(_delta: float) -> bool:
	if _started:
		quit(1) # _run s'est interrompu : erreur de script
		return true
	_started = true
	_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	var seeds := 2
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seeds="):
			seeds = arg.get_slice("=", 1).to_int()
	_test_data()
	_test_views()
	_test_mirror()
	_test_pictures()
	_test_lights()
	_test_clans()
	_test_newcomers()
	_test_packs()
	for number in range(1, seeds + 1):
		_test_island(number)
	print("RÉSUMÉ : %d vérification(s), %d échec(s), %d erreur(s) de script" % [_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _check(ok: bool, what: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : ", what)


# --- Données et modèles ------------------------------------------------------

func _test_data() -> void:
	var models := {}
	for kind: String in Folk.LOOKS:
		_check(Catalog.KINDS.has(kind) and Catalog.is_resident(kind), "%s : ce n'est pas un habitant" % kind)
		_check(Breeds.of(kind).is_empty(), "%s : à la fois race et personne" % kind)
		for line: Dictionary in Folk.of(kind):
			_check(not models.has(line.model), "%s : modèle donné deux fois" % line.model)
			models[line.model] = kind
			_check(not line.has("weapon") or Rules.WEAPONS.has(line.weapon), "%s : réservé à une arme inconnue" % line.model)
	for model: String in FolkLooks.LOOKS.merged(Bearing.BEARINGS):
		_check(models.has(model), "%s : réglages sans personne" % model)
	for kind: String in Catalog.KINDS:
		if Catalog.is_resident(kind):
			_check(Folk.of(kind).is_empty() == Catalog.KINDS[kind].has("look"), "%s : un modèle ou une tenue, pas les deux" % kind)
	_check(Folk.entry("bandit", 99) == Folk.entry("bandit", 0) and Folk.entry("bandit", -1) == Folk.entry("bandit", 0),
			"rang inconnu : la première apparence")
	_check(Folk.entry("wolf", 0).is_empty(), "une bête n'a pas d'apparence de personne")
	var looks := [{"model": "a", "weapon": "spear"}, {"model": "b", "weapon": "bow"}, {"model": "c"}, {"model": "d", "clan": "x"}]
	_check(Folk.fitting(looks, "", "bow") == [1, 2] and Folk.fitting(looks, "", "spear") == [0, 2] and Folk.fitting(looks, "x", "fists") == [2, 3],
			"une apparence réservée à une arme ou à un clan")
	_check(Folk.fitting(looks.slice(0, 2), "", "axe") == [0, 1], "aucune ne va : toutes")


func _view(kind: String, breed: int, weapon := "") -> ResidentView:
	var stats: Dictionary = Catalog.KINDS[kind]
	var view: ResidentView = CreaturesView.make(kind)
	root.add_child(view)
	view.setup({"id": 1, "kind": kind, "breed": breed, "pos": Vector3.ZERO, "heading": 0.0, "speed": 1.0,
			"weapon": weapon if weapon != "" else stats.get("archer", stats.get("weapon", "fists")), "armor": stats.get("armor", 0)})
	view.set_process(false)
	return view


func _test_views() -> void:
	for kind: String in Folk.LOOKS:
		var stats: Dictionary = Catalog.KINDS[kind]
		for breed in Folk.of(kind).size():
			var model: String = Folk.entry(kind, breed).model
			var own := FolkLooks.of(model)
			var alone: String = Folk.entry(kind, breed).get("weapon", "") # la seule arme qu'on lui donne, s'il y en a une
			var view := _view(kind, breed, alone)
			var triangles := 0
			for node: MeshInstance3D in view._rig._skin + [view._weapon_node, view._shield]:
				if node.mesh == null:
					continue
				triangles += node.mesh.surface_get_array_index_len(0) / 3
				_check((node.mesh.get("_surfaces") as Array)[0].get("lods", []).size() / 2 == FAR_SHAPES,
						"%s : formes pour le lointain" % model)
				var paint := node.get_active_material(0) as ShaderMaterial
				var skin: Texture2D = paint.get_shader_parameter("skin") if paint != null else null
				_check(skin != null and skin.get_width() >= 256 and skin.get_image().has_mipmaps(), "%s : image" % model)
			_check(triangles > 8000 and triangles <= MOST_TRIANGLES, "%s : %d triangles" % [model, triangles])
			for node: MeshInstance3D in [view._rig.torso, view._rig.skirt, view._rig.head, view._rig.fist]:
				_check(node.mesh != null, "%s : pièce vide" % model)
			for i in 2:
				for bone: Node3D in [view._rig.arms[i], view._rig.elbows[i], view._rig.legs[i], view._rig.knees[i]]:
					_check(view._rig._limb_node(bone).mesh != null, "%s : membre vide" % model)
			for weapon: String in [stats.get("weapon", "fists"), stats.get("archer", ""), alone]:
				if weapon in ["fists", ""] or not own.get("weapons", {}).has(weapon):
					continue
				var mine := view._weapon_mesh(weapon)
				if Rules.is_instrument(weapon): # sculpté avec le corps : la main n'en tient que ce qui bouge
					_check((mine == null) == (own.weapons[weapon] == ""), "%s : son instrument" % model)
					continue
				var common := LootView.weapon_mesh(weapon)
				_check(mine != null and mine != common, "%s : son arme « %s »" % [model, weapon])
				var ahead := 1 if Gestures.CARRY.get(weapon, {}).get("along", false) else 2 # une arbalète pointe vers -Y, les autres vers -Z
				var ratio := mine.get_aabb().position[ahead] / common.get_aabb().position[ahead]
				_check(absf(ratio - 1.0) < REACH, "%s : son arme fait %.0f %% de la longueur de celle du jeu" % [model, ratio * 100.0])
			_check(own.get("weapons", {}).keys().all(func(key: String) -> bool: return Rules.WEAPONS.has(key)), "%s : arme inconnue" % model)
			var carried := int(stats.get("shield", 0)) > 0
			_check(view._shield.visible == (own.get("shield", "x") != "" and (own.has("shield") or carried)), "%s : bouclier" % model)
			for lamp: Dictionary in own.get("lights", []):
				_check(lamp.piece in HOLDERS and float(lamp.range) <= 6.0, "%s : lumière sur « %s »" % [model, lamp.piece])
			_check(view._lamps.size() == own.get("lights", []).size(), "%s : lumières" % model)
			if stats.has("archer"):
				view.anim.draw = 1.0
			view.play_attack(view.weapon)
			for k in 40:
				view._process(1.0 / 60.0)
			view.play_hurt()
			view.play_death()
			view._process(0.1)
			view.free()


## Un membre gauche sans pièce à lui est celui de droite dans un miroir, faces dehors.
func _test_mirror() -> void:
	var model: String = Folk.entry("castle_guard", 0).model
	var right := Body.limb(model + "_", "bras_d").surface_get_arrays(0)
	var left := Body.limb(model + "_", "bras_g").surface_get_arrays(0)
	_check(not Body.has_piece(model + "_bras_g") and left[Mesh.ARRAY_INDEX].size() == right[Mesh.ARRAY_INDEX].size(), "membre en miroir")
	var out := [0, 0]
	for side in 2:
		var arrays: Array = [right, left][side]
		var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		for t in range(0, index.size(), 3):
			# Sens des triangles de Godot : horaire vu de dehors.
			var face := (at[index[t + 2]] - at[index[t]]).cross(at[index[t + 1]] - at[index[t]])
			if face.dot(arrays[Mesh.ARRAY_NORMAL][index[t]]) > 0.0:
				out[side] += 3
	_check(out[0] > right[Mesh.ARRAY_INDEX].size() * 0.9 and absi(out[0] - out[1]) < 30, "faces dehors : %s sur %d" % [out, right[Mesh.ARRAY_INDEX].size()])
	var worst := 0.0
	for i in mini(right[Mesh.ARRAY_VERTEX].size(), 500):
		worst = maxf(worst, (right[Mesh.ARRAY_VERTEX][i] * Vector3(-1, 1, 1)).distance_to(left[Mesh.ARRAY_VERTEX][i]))
	_check(worst < 0.002, "miroir à %.4f m près" % worst)
	_check(Body.limb("", "bras_g") == Body.piece("bras_g"), "le voyageur garde ses pièces")


## Un affichage léger réduit les images des personnes, même déjà montrées ; ni leurs armes, ni le décor.
func _test_pictures() -> void:
	var model: String = Folk.entry("goblin", 0).model
	var skin: Texture2D = Body.folk_paint(model).get_shader_parameter("skin")
	var ground := Decor.picture("roche").get_size()
	Decor.size_people(1.0)
	var full := skin.get_size()
	for key: String in ["leger", "minimal", DisplaySettings.DEFAULT]:
		var part: float = DisplaySettings.PRESETS[key].people_pictures
		Decor.size_people(part)
		_check(skin.get_size() == full * part and skin.get_image().has_mipmaps(), "%s : image de %s" % [key, skin.get_size()])
		_check(Decor.picture("roche").get_size() == ground, "%s : le décor garde ses images" % key)
	_check(DisplaySettings.PRESETS.leger.people_pictures < 1.0, "l'affichage léger réduit les images des personnes")
	_check(DisplaySettings.PRESETS.normal.people_pictures == 1.0, "l'affichage normal les garde entières")


func _test_lights() -> void:
	var before := Glow.dark
	var view := _view("convoy_guard", 0)
	var lamp: OmniLight3D = view._lamps[0][0]
	Glow.dark = 0.0
	view._process(0.1)
	_check(not lamp.visible, "en plein jour, une lumière portée est éteinte")
	Glow.dark = 1.0
	view._process(0.1)
	_check(lamp.visible and lamp.light_energy > 0.5, "la nuit, elle brille")
	view.apply({"id": 1, "kind": "convoy_guard", "weapon": "fists"})
	for k in 60:
		view._process(0.05)
	_check(view.weapon == "fists" and not lamp.visible, "sans la lance, pas de lanterne")
	view.free()
	Glow.dark = before


# --- Qui porte quoi ----------------------------------------------------------

func _person(kind: String, group: int, id := 0) -> Creature:
	var c := Creature.new()
	c.setup(id, kind, Vector3.ZERO)
	c.group = group
	return c


func _clan(c: Creature) -> String:
	return Folk.entry(c.kind, c.breed).get("clan", "")


func _test_clans() -> void:
	for number in 20:
		var rng := RandomNumberGenerator.new()
		rng.seed = number
		var people: Array[Creature] = []
		for group in 2:
			for kind: String in ["goblin", "goblin_chief", "goblin", "goblin", "goblin_archer"]:
				people.append(_person(kind, group))
		for k in 6:
			people.append(_person("wrecker", 5))
		Folk.assign(people, rng)
		for group in 2:
			var clans := {}
			for c in people.slice(group * 5, group * 5 + 4):
				clans[_clan(c)] = true
			_check(clans.size() == 1, "une bande n'a qu'un clan : %s" % [clans.keys()])
		_check(_clan(people[0]) != _clan(people[5]), "deux terriers : les deux clans")
		for breed in Folk.of("wrecker").size():
			_check(people.slice(10).filter(func(c: Creature) -> bool: return c.breed == breed).size() == 2, "naufrageurs à tour de rôle")


## Qui arrive en cours de partie : le clan de sa bande, ou un seul pour toute une bande nouvelle.
func _test_newcomers() -> void:
	for clan in Folk.clans():
		for group in 3:
			var people: Array[Creature] = [_person("goblin_chief", group)]
			people[0].breed = Folk.worn("goblin_chief", clan, "")[0]
			for id in 4:
				people.append(_person("goblin", group, id))
				Folk.join(people[-1], people)
				_check(_clan(people[-1]) == clan, "un gobelin rejoint le clan de son chef")
	for group in 4:
		var people: Array[Creature] = []
		for id in 5:
			people.append(_person("goblin", group, 1000 + id))
			Folk.join(people[-1], people)
			_check(_clan(people[-1]) == _clan(people[0]), "une bande nouvelle n'a qu'un clan")
	var looks := {}
	for id in 6:
		var c := _person("wrecker", 1, id)
		Folk.join(c, [c])
		looks[c.breed] = true
	_check(looks.size() == Folk.of("wrecker").size(), "des naufrageurs venus ensemble ne se ressemblent pas tous")
	var beast := _person("wolf", 1, 5)
	beast.breed = 3
	Folk.join(beast, [beast])
	_check(beast.breed == 3, "une bête garde sa race")


## Tout habitant a un modèle ; un milicien qui porte un arc a aussi un carquois au dos.
func _test_packs() -> void:
	for kind: String in Catalog.KINDS:
		_check(not Catalog.is_resident(kind) or not Folk.of(kind).is_empty(), "%s : aucun modèle" % kind)
	for weapon: String in ["spear", "bow"]:
		for breed in Folk.worn("militia", "", weapon):
			var view := _view("militia", breed, weapon)
			_check(view._kit().extras.has("carquois") == Catalog.RANGED.has(weapon), "milicien %d, %s : carquois" % [breed, weapon])
			view.free()


func _test_island(number: int) -> void:
	var data := IslandGenerator.generate(number)
	var server := MatchServer.new()
	server.start(data, 5, 1)
	var sim := server.sim
	var people := sim.population.list.filter(func(c: Creature) -> bool: return not Folk.of(c.kind).is_empty())
	_check(people.size() > 10, "île %d : %d personnes" % [number, people.size()])
	var clans := {}
	for c: Creature in people:
		_check(c.breed >= 0 and c.breed < Folk.of(c.kind).size(), "île %d : apparence inconnue" % number)
		_check(Folk.entry(c.kind, c.breed).get("weapon", c.weapon()) == c.weapon(), "île %d : l'apparence d'une autre arme" % number)
		if _clan(c) != "":
			_check(clans.get_or_add(c.group, _clan(c)) == _clan(c), "île %d : deux clans dans la bande %d" % [number, c.group])
		var seen := sim.population.infos(c.pos, 1.0).filter(func(i: Dictionary) -> bool: return i.id == c.id)
		_check(seen.size() == 1 and seen[0].get("breed", 0) == c.breed and seen[0].has("breed") == (c.breed > 0), "apparence envoyée")
	var twin := MatchServer.new()
	twin.start(data, 5, 1)
	var looks := func(list: Array) -> Array: return list.map(func(c: Creature) -> int: return c.breed)
	_check(looks.call(sim.population.list) == looks.call(twin.sim.population.list), "île %d : le même numéro donne les mêmes gens" % number)
	for k in 3: # réveillés en cours de partie (dragon_quest.gd)
		var c := sim.population.add(sim, "goblin", Vector2.ZERO, 9500, -1)
		_check(clans.get_or_add(c.group, _clan(c)) == _clan(c), "île %d : deux clans chez les gobelins réveillés" % number)
	for weapon: String in Catalog.RANGED:
		_check(sim.population.add(sim, "convoy_guard", Vector2.ZERO, 9600, -1, weapon).weapon() == weapon, "un tireur du convoi : %s" % weapon)
