extends SceneTree
## Races de bêtes : modèles présents et complets, pieds tenus aux pattes, règles de voisinage
## d'Alexandre, robes et lumières, mailles tassées fidèles.
## godot --headless --path . -s tests/breeds_test.gd [-- --seeds=2]

const IslandGenerator := preload("res://src/world/island_generator.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Breeds := preload("res://src/creatures/breeds.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const Rules := preload("res://src/game/rules.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const Looks := preload("res://src/view/breed_looks.gd")
const PackedMesh := preload("res://src/view/packed_mesh.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const MOST_TRIANGLES := 28000 ## dessinés pour une bête entière, de près
const GAP := 0.7 ## cm : plus loin de sa patte, un pied s'en détache à l'œil
const CENTIMETRES := Transform3D(Vector3(100, 0, 0), Vector3(0, 100, 0), Vector3(0, 0, 100), Vector3.ZERO)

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
	_test_feet()
	_test_coats()
	_test_lights()
	_test_packing()
	_test_neighbours()
	_test_boss_breed()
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
	for kind: String in Breeds.BREEDS:
		_check(Catalog.KINDS.has(kind), "%s : bête inconnue" % kind)
		_check(not Breeds.of(kind)[0].has("boss"), "%s : la première race doit vivre partout" % kind)
		for line: Dictionary in Breeds.of(kind):
			_check(not models.has(line.model), "%s : modèle donné deux fois" % line.model)
			models[line.model] = kind
			if line.has("boss"):
				_check(Catalog.KINDS.has(line.boss), "%s : boss inconnu" % line.model)
				_check(line.share > 0.0 and line.share < 0.5, "%s : doit rester la plus rare" % line.model)
	for model: String in Looks.LOOKS:
		_check(models.has(model), "%s : réglages sans race" % model)
	var shapes: Dictionary = CreaturesView.AnimalView.SHAPES
	for kind: String in shapes:
		_check(shapes[kind].get("built", false) or not Breeds.of(kind).is_empty(), "%s : aucune race, donc aucun modèle" % kind)
	_check(Breeds.entry("wolf", 99) == Breeds.entry("wolf", 0) and Breeds.entry("wolf", -1) == Breeds.entry("wolf", 0),
			"rang inconnu : la première race")
	_check(Breeds.entry("farmer", 0).is_empty(), "un habitant n'a pas de race")


func _view(kind: String, breed: int) -> Node3D:
	var view := CreaturesView.make(kind)
	root.add_child(view)
	view.setup({"id": 1, "kind": kind, "breed": breed, "pos": Vector3.ZERO, "heading": 0.0, "speed": 1.0})
	view.set_process(false)
	return view


func _test_views() -> void:
	for kind: String in Breeds.BREEDS:
		var parts: Array = []
		for breed in Breeds.of(kind).size():
			var model: String = Breeds.entry(kind, breed).model
			var view := _view(kind, breed)
			var triangles := 0
			var far := 0
			for node: MeshInstance3D in view._meshes:
				_check(node.mesh != null, "%s : pièce vide" % model)
				triangles += node.mesh.surface_get_array_index_len(0) / 3
				far = maxi(far, (node.mesh.get("_surfaces") as Array)[0].get("lods", []).size() / 2)
			_check(triangles > 3000 and triangles <= MOST_TRIANGLES, "%s : %d triangles" % [model, triangles])
			_check(far == 3, "%s : %d formes pour le lointain" % [model, far])
			var skin: Texture2D = view._meshes[0].mesh.surface_get_material(0).get_shader_parameter("skin")
			_check(skin.get_width() >= 256 and skin.get_image().has_mipmaps(), "%s : image" % model)
			_check(parts.is_empty() or parts == view._pieces, "%s : d'autres pièces que la première race" % model)
			parts = view._pieces
			_check(view._lamps.size() == Looks.of(model).get("lights", []).size(), "%s : lumières" % model)
			for k in 30:
				view._process(1.0 / 60.0)
			view.free()


## À pleine vitesse, aucun jour ne s'ouvre entre une patte et son pied.
func _test_feet() -> void:
	for kind: String in Breeds.BREEDS:
		if CreaturesView.AnimalView.SHAPES[kind].has("form"):
			continue
		var stats: Dictionary = Catalog.KINDS[kind]
		for breed in Breeds.of(kind).size():
			var view := _view(kind, breed)
			view._speed = stats.ride.run if stats.has("ride") else Rules.RUN_SPEED * float(stats.pace)
			for k in 90: # le temps de prendre son allure
				view._animate(1.0 / 60.0)
			for end: String in ["avant", "arriere"]:
				var shin: MeshInstance3D = view._meshes[view._pieces.find(end + "_bas")]
				var foot: MeshInstance3D = view._meshes[view._pieces.find(end + "_pied")]
				var tip := _tip(shin.mesh)
				var solid := TriangleMesh.new() # en centimètres : Godot ne voit pas les triangles trop petits
				solid.create_from_faces(CENTIMETRES * foot.mesh.get_faces())
				var open := 0
				for k in 40:
					view._animate(1.0 / 60.0)
					open += int(not _touch(solid, CENTIMETRES * foot.global_transform.affine_inverse() * shin.global_transform * tip))
				_check(open == 0, "%s : un pied « %s » détaché de sa patte sur %d images de galop sur 40" % [
						Breeds.entry(kind, breed).model, end, open])
			view.free()


## Les arêtes du bout d'une patte, deux points par arête.
func _tip(mesh: Mesh) -> PackedVector3Array:
	var faces := mesh.get_faces()
	var low := INF
	for p in faces:
		low = minf(low, p.y)
	var edges := PackedVector3Array()
	for i in faces.size():
		var next := i + 1 if i % 3 < 2 else i - 2
		if minf(faces[i].y, faces[next].y) < low + 0.10:
			edges.append_array([faces[i], faces[next]])
	return edges


## Une de ces arêtes traverse-t-elle cette maille, ou passe-t-elle à moins de GAP ?
func _touch(solid: TriangleMesh, edges: PackedVector3Array) -> bool:
	for i in range(0, edges.size(), 2):
		if not solid.intersect_segment(edges[i], edges[i + 1]).is_empty():
			return true
	for i in range(0, edges.size(), 2):
		var middle := (edges[i] + edges[i + 1]) * 0.5
		for way: Vector3 in [Vector3.RIGHT, Vector3.UP, Vector3.BACK]:
			if not solid.intersect_segment(middle - way * GAP, middle + way * GAP).is_empty():
				return true
	return false


## Les robes du cavalier vont à toutes les montures, et « naturelle » rend la robe peinte.
func _test_coats() -> void:
	for kind: String in Breeds.BREEDS:
		if not CreaturesView.AnimalView.SHAPES[kind].has("mane"):
			continue
		for breed in Breeds.of(kind).size():
			var model: String = Breeds.entry(kind, breed).model
			for key: String in ["robe", "crins", "hoof"]:
				_check(Looks.of(model).has(key), "%s : « %s » manque dans breed_looks.gd" % [model, key])
			var view := _view(kind, breed)
			var natural: Mesh = view._meshes[0].mesh
			_check(not natural.surface_get_material(0).get_shader_parameter("robe_mean"), "%s : robe peinte teintée" % model)
			for coat: String in Cosmetics.COATS:
				view.set_coat(coat)
				var material: ShaderMaterial = view._meshes[0].mesh.surface_get_material(0)
				_check((material.get_shader_parameter("robe_mean") != null) == Cosmetics.COATS[coat].has("coat"),
						"%s : robe %s" % [model, coat])
			view.set_coat("naturelle")
			_check(view._meshes[0].mesh == natural, "%s : robe rendue" % model)
			view.free()


func _test_lights() -> void:
	var before := Looks.dark
	var view := _view("wolf", 1)
	var lamp: OmniLight3D = view._lamps[0][0]
	Looks.dark = 0.0
	view._process(0.1)
	_check(not lamp.visible, "en plein jour, une lumière portée est éteinte")
	Looks.dark = 1.0
	view._process(0.1)
	_check(lamp.visible and lamp.light_energy > 0.5, "la nuit, elle brille")
	for glow: Dictionary in Looks.of("ours_pierres").lights: # « la lumière sur son dos, pas sous lui »
		_check(glow.at.y - glow.range > 0.6, "les runes de l'ours n'éclairent que son dos")
	var ember := _view("warhorse", 0)
	for pair: Array in ember._lamps:
		_check(pair[0].global_position.y > pair[0].omni_range, "le feu du destrier de braise n'éclaire pas le sol")
	ember.free()
	# Même en pente ou couchées : ces lumières n'atteignent que les corps, la bête et son cavalier.
	var rider := FighterView.new()
	root.add_child(rider)
	rider.setup({"id": 3})
	rider.set_process(false)
	var ground := MeshInstance3D.new()
	for pair: Array in [["bear", 1], ["warhorse", 0]]:
		var own := _view(pair[0], pair[1])
		_check(Looks.of(own._model).get("own", false) and not own._lamps.is_empty(), "%s : lumières à lui" % own._model)
		for held: Array in own._lamps:
			var mask: int = held[0].light_cull_mask
			_check(mask & ground.layers == 0, "%s : sa lumière atteint le sol" % own._model)
			for node: MeshInstance3D in own._meshes + rider._rig.meshes:
				_check(mask & node.layers != 0 and node.layers & ground.layers != 0, "%s : un corps reste dans le noir" % own._model)
		var bright: float = own._lamps[0][0].light_energy
		own.play_death()
		for k in 300:
			own._process(1.0 / 60.0)
		_check(own._lamps[0][0].light_energy < bright * 0.4, "%s : mort, ses lumières s'éteignent" % own._model)
		own.free()
	ground.free()
	rider.free()
	_check(lamp.distance_fade_enabled and lamp.distance_fade_begin + lamp.distance_fade_length < CreaturesView.AnimalView.SEE,
			"elle s'éteint au loin")
	view.free()
	Looks.dark = before


## Une maille tassée puis dépliée : mêmes triangles, à moins d'un demi-millimètre.
func _test_packing() -> void:
	var ball := SphereMesh.new()
	ball.radial_segments = 24
	ball.rings = 12
	var arrays := ball.surface_get_arrays(0)
	arrays[Mesh.ARRAY_TANGENT] = null # comme les pièces du jeu
	var colors := PackedColorArray()
	for v: Vector3 in arrays[Mesh.ARRAY_VERTEX]:
		colors.append(Color8(roundi(v.y * 100.0) + 100, 7, 200, 255))
	arrays[Mesh.ARRAY_COLOR] = colors
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {0.25: index.slice(0, 90)}, Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	mesh.surface_set_name(0, "essai")
	var again := PackedMesh.unpack(PackedMesh.pack(mesh))
	var out := again.surface_get_arrays(0)
	_check(again.surface_get_name(0) == "essai" and out[Mesh.ARRAY_INDEX] == index, "maille tassée : triangles et nom")
	var worst := [0.0, 0.0, 0.0]
	for i in colors.size():
		worst[0] = maxf(worst[0], out[Mesh.ARRAY_VERTEX][i].distance_to(arrays[Mesh.ARRAY_VERTEX][i]))
		worst[1] = maxf(worst[1], out[Mesh.ARRAY_NORMAL][i].angle_to(arrays[Mesh.ARRAY_NORMAL][i]))
		worst[2] = maxf(worst[2], out[Mesh.ARRAY_TEX_UV][i].distance_to(arrays[Mesh.ARRAY_TEX_UV][i]))
	_check(worst[0] < 0.0005 and worst[1] < deg_to_rad(2.0) and worst[2] < 0.001, "maille tassée : écarts %s" % [worst])
	_check(out[Mesh.ARRAY_COLOR] == mesh.surface_get_arrays(0)[Mesh.ARRAY_COLOR], "maille tassée : couleurs")
	var far: Array = (again.get("_surfaces") as Array)[0].get("lods", [])
	_check(far.size() == 2 and is_equal_approx(far[0], 0.25), "maille tassée : formes lointaines")


# --- Où vit chaque race ------------------------------------------------------

func _beast(kind: String, group: int, at: Vector2) -> Creature:
	var c := Creature.new()
	c.kind = kind
	c.stats = Catalog.KINDS[kind]
	c.group = group
	c.home = at
	return c


## « On ne doit pas en retrouver deux différents l'un à côté de l'autre. »
func _test_neighbours() -> void:
	var near := float(Catalog.KINDS.wolf.leash) * Breeds.MIX
	for number in 20:
		var rng := RandomNumberGenerator.new()
		rng.seed = number
		var packs: Array[Creature] = [
				_beast("wolf", 1, Vector2.ZERO), _beast("wolf", 1, Vector2(near * 3.0, 0)), # une bande étirée
				_beast("wolf", 2, Vector2(near * 0.9, 0)), _beast("wolf", 3, Vector2(near * 1.8, 0)), # de proche en proche
				_beast("wolf", 4, Vector2(0, near * 5.0)), _beast("bat", 5, Vector2.ZERO), _beast("bat", 5, Vector2(5, 0))]
		Breeds.assign(packs, {}, rng)
		_check(packs[0].breed == packs[1].breed, "une bande n'a qu'une race")
		_check(packs[0].breed == packs[2].breed and packs[2].breed == packs[3].breed, "les bandes voisines ont la même race")
		_check(packs[4].breed != packs[0].breed, "deux territoires : on voit les deux races")
		_check(packs[5].breed == packs[6].breed, "une seule sorte de chauves-souris au même endroit")


## « Ours 31.1 plus régulier et 31.3 si nous avons le boss sorcier. »
func _test_boss_breed() -> void:
	var rng := RandomNumberGenerator.new()
	var bears: Array[Creature] = []
	for k in 7:
		bears.append(_beast("bear", k, Vector2(k * 400.0, 0)))
	Breeds.assign(bears, {"troll": Vector2.ZERO}, rng)
	_check(bears.all(func(c: Creature) -> bool: return c.breed == 0), "sans le sorcier, pas d'ours aux runes")
	Breeds.assign(bears, {"sorcerer": Vector2(2450.0, 0)}, rng)
	_check(bears[6].breed == 1, "le plus proche du sorcier porte les runes")
	_check(bears.filter(func(c: Creature) -> bool: return c.breed == 1).size() < bears.size() / 2.0, "ils restent les plus rares")
	Breeds.assign([bears[0]] as Array[Creature], {"sorcerer": Vector2.ZERO}, rng)
	_check(bears[0].breed == 1, "un seul territoire, avec le sorcier : les runes")


func _test_island(number: int) -> void:
	var data := IslandGenerator.generate(number)
	var server := MatchServer.new()
	server.start(data, 5, 1)
	var sim := server.sim
	var beasts := sim.population.list
	for kind: String in ["wolf", "bat", "spider", "brood_spider", "bear"]:
		var gap := float(Breeds.APART.get(kind, Breeds.MIX)) * float(Catalog.KINDS[kind].leash)
		var all := beasts.filter(func(c: Creature) -> bool: return c.kind == kind)
		for a: Creature in all:
			for b: Creature in all:
				_check(a.breed == b.breed or a.home.distance_to(b.home) >= gap, "île %d, %s : deux races à %.0f m" % [
						number, kind, a.home.distance_to(b.home)])
	var stones := beasts.filter(func(c: Creature) -> bool: return c.kind == "bear" and c.breed == 1).size()
	var bears := beasts.filter(func(c: Creature) -> bool: return c.kind == "bear").size()
	_check(stones * 2 < bears, "île %d : %d ours aux runes sur %d" % [number, stones, bears])
	var races := beasts.map(func(c: Creature) -> int: return c.breed)
	var twin := MatchServer.new()
	twin.start(data, 5, 1)
	_check(races == twin.sim.population.list.map(func(c: Creature) -> int: return c.breed), "île %d : le même numéro donne les mêmes races" % number)
	# Ce que reçoit un joueur : le rang de la race, sauf pour la première.
	for c in beasts:
		if Breeds.of(c.kind).size() < 2:
			continue
		var seen := sim.population.infos(c.pos, 1.0).filter(func(i: Dictionary) -> bool: return i.id == c.id)
		_check(seen.size() == 1 and seen[0].get("breed", 0) == c.breed and seen[0].has("breed") == (c.breed > 0), "race envoyée")
	var mount: Creature = beasts.filter(func(c: Creature) -> bool: return c.kind == "horse" and c.breed == 1).front()
	var rider := sim.fighters[0]
	rider.mount = mount
	_check(server._snapshot(rider).me.get("mount_breed", 0) == 1, "race de sa propre monture")
	rider.mount = null
