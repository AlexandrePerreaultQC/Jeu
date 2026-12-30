extends SceneTree
## Races de bêtes : modèles présents et complets, pattes cousues, parures attachées aux queues, règles de
## voisinage d'Alexandre, robes et lumières, mailles tassées fidèles.
## godot --headless --path . -s tests/breeds_test.gd [-- --seeds=2]

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandStyles := preload("res://src/world/island_styles.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Breeds := preload("res://src/creatures/breeds.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const Rules := preload("res://src/game/rules.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const Body := preload("res://src/view/body_parts.gd")
const Flex := preload("res://src/view/beast_flex.gd")
const Looks := preload("res://src/view/breed_looks.gd")
const PackedMesh := preload("res://src/view/packed_mesh.gd")
const StableCatalog := preload("res://src/world/stable_catalog.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const MOST_TRIANGLES := 28000 ## dessinés pour une bête entière, de près
const GAP := 0.7 ## cm : plus loin de sa patte, un pied s'en détache à l'œil
const SEAM := 0.001 ## m : deux bords cousus bougent ensemble, à cela près
const ZONE_COAT := 1 ## numéros de zone peints dans les mailles (tools/blender/graver.gd, ZONES)
const ZONE_HAIR := 6
const NOTHING := -1 ## le regard passe à côté de la pièce
const HOLE := -2 ## il n'en croise que l'intérieur, que le jeu ne dessine pas
const EAR_TIP := 0.8 ## part de la hauteur d'une oreille qui doit plier
const PIERCED := [0.03, 0.06, 0.15] ## part du harnais où la peau ou un trou peut se voir, dans chaque forme lointaine (maille_fine.gd)
const LOOKS_AT := 40 ## regards par côté de la grille qui vise un tronc
const BAR := Vector3(0.85, 1.05, 0.05) ## barre d'une écurie (home_mesh.gd) : bas, haut et demi-épaisseur (m)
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
	_test_legs()
	_test_tails()
	_test_ears()
	_test_covers()
	_test_hitched()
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


## Les pièces d'une patte se touchent debout, et leurs bords bougent ensemble au galop : rien ne s'en détache.
func _test_legs() -> void:
	for kind: String in Breeds.BREEDS:
		if CreaturesView.AnimalView.SHAPES[kind].has("form"):
			continue
		var stats: Dictionary = Catalog.KINDS[kind]
		for breed in Breeds.of(kind).size():
			var view := _view(kind, breed)
			var model: String = Breeds.entry(kind, breed).model
			var seams: Array[Array] = [] # par patte : [bords du haut de la cuisse, du genou, de la cheville]
			for k in 4:
				seams.append(_seams(view, k, model))
			view._speed = stats.ride.run if stats.has("ride") else Rules.RUN_SPEED * float(stats.pace)
			for k in 90: # le temps de prendre son allure
				view._animate(1.0 / 60.0)
			var gaps := [0.0, 0.0, 0.0]
			for frame in 40:
				view._animate(1.0 / 60.0)
				for k in 4:
					for seam in 3:
						gaps[seam] = maxf(gaps[seam], _apart(view, k, seam, seams[k][seam]))
			for seam in 3:
				_check(gaps[seam] < SEAM, "%s : au galop, %s s'ouvre de %.1f mm" % [
						model, ["la hanche", "le genou", "la cheville"][seam], gaps[seam] * 1000.0])
			view.free()


## Les points à suivre à la hanche, au genou et à la cheville de la patte k, dans le repère de la pièce du dessus
## (de la cuisse, pour la hanche). Vérifie au passage que, debout, le pied touche sa patte.
func _seams(view: Node3D, k: int, model: String) -> Array[PackedVector3Array]:
	var pieces: Array[MeshInstance3D] = view._flex.limb(k)
	var folds: Vector4 = pieces[0].get_instance_shader_parameter(&"folds")
	var top := PackedVector3Array() # ce que le tronc tient tout à fait
	for p in pieces[0].mesh.get_faces():
		if (view._flex.standing(k)[0] * p).y >= folds.y:
			top.append(p)
	_check(not top.is_empty(), "%s : la cuisse %d ne monte pas dans le tronc" % [model, k])
	var solid := TriangleMesh.new() # en centimètres : Godot ne voit pas les triangles trop petits
	solid.create_from_faces(CENTIMETRES * pieces[2].mesh.get_faces())
	_check(_touch(solid, CENTIMETRES * _standing(view, k, 2).affine_inverse() * _tip(pieces[1].mesh)),
			"%s : debout, le pied %d ne touche pas sa patte" % [model, k])
	return [_some(top), _some(_hem(pieces[0])), _some(_hem(pieces[1]))]


## Les points de cette pièce que l'os d'après emporte.
func _hem(piece: MeshInstance3D) -> PackedVector3Array:
	var out := PackedVector3Array()
	for p in piece.mesh.get_faces():
		if _carried(piece, p):
			out.append(p)
	return out


## L'os d'après emporte-t-il ce point, tout à fait ou en partie ?
func _carried(piece: MeshInstance3D, p: Vector3) -> bool:
	var low := Vector3(0, (piece.get_instance_shader_parameter(&"joints") as Vector3).z, 0)
	var across: Vector4 = piece.get_instance_shader_parameter(&"across")
	return (p - low).dot(Vector3(0, across.z, across.w)) < (piece.get_instance_shader_parameter(&"folds") as Vector4).w


## Debout, une pièce de la patte k dans le repère de celle du dessus : la cuisse dans le tronc, la jambe dans la
## cuisse, le pied dans la jambe.
func _standing(view: Node3D, k: int, piece: int) -> Transform3D:
	var hind := int(k >= 2)
	var turn: Basis = view._flex.standing(k)[piece]
	match piece:
		0: return Transform3D(turn, view._roots[k])
		1: return Transform3D(turn, Vector3(0, -view._upper[hind], 0))
	return Transform3D(turn, Vector3(0, -view._lower[hind], 0) - turn * view._ankles[hind])


## Le plus grand écart entre un même point porté par une pièce de la patte k et par celle du dessus (m).
func _apart(view: Node3D, k: int, piece: int, points: PackedVector3Array) -> float:
	var pieces: Array[MeshInstance3D] = view._flex.limb(k)
	var rest := _standing(view, k, piece)
	var most := 0.0
	for p in points:
		if piece == 0: # le haut de la cuisse, porté par le tronc comme s'il y était sculpté
			var skin: Vector3 = view._rig.global_transform * view._flex.spine_at(view._roots[k].z) * rest * p
			most = maxf(most, skin.distance_to(pieces[0].global_transform * Flex.leg_point(pieces[0], p)))
			continue
		var q := rest.affine_inverse() * p
		if _carried(pieces[piece], q): # dans une jambe courte, déjà pris dans le pli d'après
			continue
		var above := pieces[piece - 1].global_transform * Flex.leg_point(pieces[piece - 1], p)
		most = maxf(most, above.distance_to(pieces[piece].global_transform * Flex.leg_point(pieces[piece], q)))
	return most


## Une vingtaine de ces points, pris un peu partout.
func _some(points: PackedVector3Array) -> PackedVector3Array:
	var out := PackedVector3Array()
	var step := maxi(points.size() / 20, 1)
	for i in range(0, points.size(), step):
		out.append(points[i])
	return out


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


## Ce qui pend derrière la croupe sans être des crins (braises, anneaux, rubans) suit la queue quand elle se lève.
func _test_tails() -> void:
	for kind: String in Breeds.BREEDS:
		if not CreaturesView.AnimalView.SHAPES[kind].has("mane"):
			continue
		for breed in Breeds.of(kind).size():
			var model: String = Breeds.entry(kind, breed).model
			var arrays := Body.piece("%s_corps" % model).surface_get_arrays(0)
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
			var rump := -INF
			for i in points.size():
				if _zone(colors[i]) == ZONE_COAT:
					rump = maxf(rump, points[i].z)
			var loose := 0
			for i in points.size():
				loose += int(points[i].z > rump + 0.01 and _zone(colors[i]) != ZONE_HAIR and colors[i].g < 0.5)
			_check(loose == 0, "%s : %d points derrière la croupe ne suivent pas la queue" % [model, loose])


## Les deux oreilles d'une monture se couchent : elles dépassent du crâne là où beast_flex.gd les cherche, et sont
## de la robe, seule à plier (beast.gdshader, coat_ears).
func _test_ears() -> void:
	for kind: String in Breeds.BREEDS:
		var parts: Dictionary = Flex.PARTS.get(kind, {})
		if not parts.get("hair", false):
			continue
		for breed in Breeds.of(kind).size():
			var model: String = Breeds.entry(kind, breed).model
			var arrays := Body.piece("%s_tete" % model).surface_get_arrays(0)
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
			var tips := [0.0, 0.0] # part de l'oreille qui plie, à gauche et à droite
			for i in points.size():
				if absf(points[i].x) > parts.ears[2] and _zone(colors[i]) == ZONE_COAT:
					var side := int(points[i].x > 0.0)
					tips[side] = maxf(tips[side], (points[i].y - (parts.ears[0] as Vector2).x) / float(parts.ears[1]))
			_check(minf(tips[0], tips[1]) > EAR_TIP, "%s : oreilles qui se couchent à %.0f %% et %.0f %%" % [
					model, tips[0] * 100.0, tips[1] * 100.0])


func _zone(color: Color) -> int:
	return roundi(color.r * 8.0)


## De loin, la peau d'une monture ne perce pas son tapis, et le tapis n'a pas de trou : ce que le harnais couvre de
## près, il le couvre encore.
func _test_covers() -> void:
	for kind: String in Breeds.BREEDS:
		if not Catalog.KINDS[kind].has("ride"):
			continue
		for breed in Breeds.of(kind).size():
			var model: String = Breeds.entry(kind, breed).model
			var parts := PackedMesh.spread(load(Body.FOLDER % (model + "_corps")))
			var near := _seen(parts.arrays, parts.arrays[Mesh.ARRAY_INDEX])
			var worn := range(near.size()).filter(func(i: int) -> bool: return not near[i] in [NOTHING, HOLE, ZONE_COAT, ZONE_HAIR])
			_check(worn.size() > near.size() / 10, "%s : aucun harnais à regarder" % model)
			for n in PIERCED.size():
				var far := _seen(parts.arrays, parts.lods.values()[n])
				var pierced := worn.filter(func(i: int) -> bool: return far[i] in [HOLE, ZONE_COAT]).size()
				_check(pierced <= worn.size() * PIERCED[n], "%s, forme lointaine %d : peau ou trou sur %.1f %% du harnais" % [
						model, n + 1, 100.0 * pierced / worn.size()])


## La zone que rencontre chaque regard posé sur un tronc, d'un côté puis de l'autre, ou NOTHING, ou HOLE.
func _seen(arrays: Array, shape: PackedInt32Array) -> PackedInt32Array:
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var box := AABB(at[0], Vector3.ZERO)
	for p in at:
		box = box.expand(p)
	var faces := PackedVector3Array()
	for i in shape:
		faces.append(CENTIMETRES * at[i])
	var solid := TriangleMesh.new()
	solid.create_from_faces(faces)
	var out := PackedInt32Array()
	for side: float in [-1.0, 1.0]:
		for row in LOOKS_AT:
			for column in LOOKS_AT:
				var spot := box.position + box.size * Vector3(0.5, (row + 0.5) / LOOKS_AT, (column + 0.5) / LOOKS_AT)
				var eye := CENTIMETRES * (spot + Vector3(side * box.size.x, 0, 0))
				var zone := NOTHING
				while zone < 0:
					var hit := solid.intersect_ray(eye, Vector3(-side, 0, 0))
					if hit.is_empty():
						break
					var first := int(hit.face_index) * 3
					var facing := (faces[first + 2] - faces[first]).cross(faces[first + 1] - faces[first]).x * side
					zone = _zone(arrays[Mesh.ARRAY_COLOR][shape[first]]) if facing > 0.0 else HOLE
					eye = hit.position + Vector3(-side * 0.01, 0, 0)
				out.append(zone)
	return out


## Attachée devant une écurie, une monture broute sans passer la tête dans la barre.
func _test_hitched() -> void:
	for kind: String in StableCatalog.BACK:
		for breed in Breeds.of(kind).size():
			var view := _view(kind, breed)
			var points: PackedVector3Array = view._mesh("tete").mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
			view.lead(0.0, 0.0)
			var reach := 0.0 # du milieu de la bête au point le plus avancé, à hauteur de barre
			var low := INF
			for act: String in ["rest", "graze", "rest"]: # elle s'arrête, sa tête descend jusqu'au sol, puis remonte
				view._motion._act = act
				view._motion._act_time = 0.0
				for frame in 60:
					view._motion._act_long = INF # jusqu'à l'arrêt, elle choisirait elle-même la suite
					view._animate(1.0 / 30.0)
					for i in range(frame % 20, points.size(), 20):
						var at: Vector3 = view._rig.transform * (view._head.transform * view._flex.neck_point(points[i]))
						low = minf(low, at.y)
						if at.y > BAR.x and at.y < BAR.y:
							reach = maxf(reach, -at.z)
			var model: String = Breeds.entry(kind, breed).model
			_check(low < 0.15, "%s : le museau s'arrête à %.2f m du sol" % [model, low])
			_check(reach + BAR.z < StableCatalog.BACK[kind], "%s : attachée, sa tête avance de %.2f m à hauteur de barre" % [model, reach])
			view.free()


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


## Une maille tassée puis dépliée : mêmes triangles, à moins d'un demi-millimètre. L'ordre des triangles peut
## changer, et le sommet par lequel chacun commence ; jamais le côté qu'il montre.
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
	var away := PackedVector2Array() # de 0 à un cran de trop, comme le rend parfois la compression du moteur
	for i in colors.size():
		away.append(Vector2(i % 257 / 255.0, 0.0))
	arrays[Mesh.ARRAY_TEX_UV2] = away
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {0.25: index.slice(0, 90)}, Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	mesh.surface_set_name(0, "essai")
	var file := PackedMesh.pack(mesh)
	var again := PackedMesh.unpack(file)
	var out := again.surface_get_arrays(0)
	_check(again.surface_get_name(0) == "essai" and _faces(out[Mesh.ARRAY_INDEX]) == _faces(index), "maille tassée : triangles et nom")
	var worst := [0.0, 0.0, 0.0, 0.0]
	for i in colors.size():
		worst[0] = maxf(worst[0], out[Mesh.ARRAY_VERTEX][i].distance_to(arrays[Mesh.ARRAY_VERTEX][i]))
		worst[1] = maxf(worst[1], out[Mesh.ARRAY_NORMAL][i].angle_to(arrays[Mesh.ARRAY_NORMAL][i]))
		worst[2] = maxf(worst[2], out[Mesh.ARRAY_TEX_UV][i].distance_to(arrays[Mesh.ARRAY_TEX_UV][i]))
		worst[3] = maxf(worst[3], out[Mesh.ARRAY_TEX_UV2][i].distance_to(away[i]))
	_check(worst[0] < 0.0005 and worst[1] < deg_to_rad(2.0) and worst[2] < 0.001 and worst[3] < 0.001,
			"maille tassée : écarts %s" % [worst])
	_check(out[Mesh.ARRAY_COLOR] == mesh.surface_get_arrays(0)[Mesh.ARRAY_COLOR], "maille tassée : couleurs")
	var far: Array = (again.get("_surfaces") as Array)[0].get("lods", [])
	_check(far.size() == 2 and is_equal_approx(far[0], 0.25), "maille tassée : formes lointaines")
	var parts := PackedMesh.spread(file)
	_check(_faces(parts.lods[0.25]) == _faces(index.slice(0, 90)), "maille tassée : triangles de la forme lointaine")
	# Une seule couleur change : le reste, au point près, est le même.
	colors.fill(Color8(1, 2, 3, 4))
	PackedMesh.recolor(file, colors)
	var painted := PackedMesh.spread(file)
	_check(painted.arrays[Mesh.ARRAY_COLOR] == colors, "maille tassée : couleurs changées")
	for kind: int in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TEX_UV]:
		_check(painted.arrays[kind] == parts.arrays[kind], "maille tassée : la mesure %d change avec la couleur" % kind)
	_test_old_packing(parts)


## Une maille rangée comme avant le 29 décembre 2026 se lit encore, et se range au nouveau format sans que rien ne change.
func _test_old_packing(parts: Dictionary) -> void:
	var count: int = parts.arrays[Mesh.ARRAY_VERTEX].size()
	var old := {"count": count, "box": AABB(Vector3(1, 2, 3), Vector3(0.5, 0.25, 0.125)), "frame": Rect2(0, 0, 0.001, 0.001),
			"name": "essai", "index": _old_bytes(parts.arrays[Mesh.ARRAY_INDEX]), "far": {0.25: _old_bytes(parts.lods[0.25])}}
	for k in PackedMesh.WHERE.size() + PackedMesh.KEYS.size():
		var values := PackedInt32Array()
		for i in count:
			values.append((i * (k + 3)) % 97 + (300 if i % 5 == 0 and k < 7 else 0))
		old[(PackedMesh.WHERE + PackedMesh.KEYS)[k]] = _old_bytes(values) if k < 9 else 60 + k
	var file := Resource.new()
	file.set_meta(PackedMesh.DATA, old)
	var before := PackedMesh.spread(file)
	var other := Resource.new()
	other.set_meta(PackedMesh.DATA, old)
	var blue := before.arrays[Mesh.ARRAY_COLOR].duplicate() as PackedColorArray
	blue.fill(Color8(10, 20, 230, 40))
	PackedMesh.recolor(other, blue)
	var painted := PackedMesh.spread(other)
	_check(painted.arrays[Mesh.ARRAY_COLOR] == blue and painted.arrays[Mesh.ARRAY_VERTEX] == before.arrays[Mesh.ARRAY_VERTEX],
			"à l'ancienne : couleurs changées, positions intactes")
	var worst := 0.0
	for i in count:
		var at := Vector3((i * 3) % 97, (i * 4) % 97, (i * 5) % 97) + Vector3.ONE * (300.0 if i % 5 == 0 else 0.0)
		worst = maxf(worst, before.arrays[Mesh.ARRAY_VERTEX][i].distance_to(Vector3(1, 2, 3) + at * Vector3(0.5, 0.25, 0.125)))
	_check(worst < 0.001 and before.arrays[Mesh.ARRAY_INDEX] == parts.arrays[Mesh.ARRAY_INDEX], "à l'ancienne : positions et triangles")
	_check(before.arrays[Mesh.ARRAY_COLOR][3].a8 == 70, "à l'ancienne : une mesure toujours pareille")
	_check(PackedMesh.repack(file) and not file.get_meta(PackedMesh.DATA).has("index"), "à l'ancienne : rangée au nouveau format")
	var after := PackedMesh.spread(file)
	for kind: int in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_COLOR]:
		_check(after.arrays[kind] == before.arrays[kind], "à l'ancienne : la mesure %d change en la rangeant" % kind)
	_check(_faces(after.arrays[Mesh.ARRAY_INDEX]) == _faces(before.arrays[Mesh.ARRAY_INDEX])
			and _faces(after.lods[0.25]) == _faces(before.lods[0.25]), "à l'ancienne : mêmes triangles")
	_check(not PackedMesh.repack(file), "déjà rangée : pas touchée")


## Les écarts avec le nombre d'avant, signe replié, octets faibles puis octets forts, comprimés d'un coup.
func _old_bytes(values: PackedInt32Array) -> PackedByteArray:
	var planes: Array[PackedByteArray] = [PackedByteArray(), PackedByteArray()]
	var last := 0
	for value in values:
		var gap := value - last
		gap = gap * 2 if gap >= 0 else -gap * 2 - 1
		planes[0].append(gap & 0xff)
		planes[1].append(gap >> 8)
		last = value
	var out := PackedInt32Array([values.size(), 2]).to_byte_array()
	return out + (planes[0] + planes[1]).compress(FileAccess.COMPRESSION_ZSTD)


## Les triangles, dans un ordre à eux et chacun à partir de son plus petit sommet, sans le retourner.
func _faces(index: PackedInt32Array) -> Array[Vector3i]:
	var out: Array[Vector3i] = []
	for t in range(0, index.size(), 3):
		var face := Vector3i(index[t], index[t + 1], index[t + 2])
		while face.x > mini(face.y, face.z):
			face = Vector3i(face.y, face.z, face.x)
		out.append(face)
	out.sort()
	return out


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


## Alexandre : une seule sorte de brebis par élevage, celle de son lieu ; les trois sur l'île.
func _test_herds(number: int, data: RefCounted, beasts: Array[Creature]) -> void:
	var sheep := beasts.filter(func(c: Creature) -> bool: return c.kind == "sheep")
	var herds := {}
	for c: Creature in sheep:
		_check(herds.get_or_add(c.group, c.breed) == c.breed, "île %d, élevage %d : deux sortes de brebis" % [number, c.group])
		for o: Creature in sheep:
			_check(o.breed == c.breed or o.home.distance_to(c.home) >= Breeds.MIX * float(c.stats.leash), "île %d : brebis de deux sortes ensemble" % number)
	_check(range(3).all(func(breed: int) -> bool: return herds.values().has(breed)), "île %d : brebis %s" % [number, herds.values()])
	var spots := PackedVector2Array(sheep.map(func(c: Creature) -> Vector2: return c.home))
	var placed := IslandStyles.of_beasts(data, spots.slice(0, 2)) # trop peu pour un partage : le lieu seul décide
	for k in placed.size():
		var here := IslandStyles.at(data, spots[k].x, spots[k].y)
		_check(placed[k] == (IslandStyles.GUILD if here == IslandStyles.CASTLE else here), "le lieu donne la variante")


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
	_test_herds(number, data, beasts)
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
