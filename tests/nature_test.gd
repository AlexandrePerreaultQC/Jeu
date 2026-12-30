extends SceneTree
## Les plantes, les rochers et les petites choses du sol (nature_looks.gd) : une forme lointaine cache un homme autant que celle de
## près, les petites choses ne cachent personne, et chaque modèle choisi se voit quelque part. Mêmes plantes dans tous les
## affichages : view_test.gd ; rien ne flotte : grounded_test.gd.
## godot --headless --path . -s tests/nature_test.gd

const ErrorCounter := preload("res://tests/error_counter.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const Style := preload("res://src/world/ground_style.gd")
const Looks := preload("res://src/view/nature_looks.gd")
const Model := preload("res://src/view/nature_model.gd")

const MAN := Vector2(0.4, 1.8) ## m : entre ces hauteurs, ce qui cache un homme debout ou accroupi (plus bas : la mousse et les fougères d'un pied d'arbre, qui s'effacent de loin)
const CELL := 0.04           ## m : côté des points où l'on regarde ce que cache une forme
const SIDES := 3             ## côtés d'où on la regarde
const CARDS := 9             ## les planches découpées, avant les matières pleines (nature_common.gdshaderinc)
const CUT := 0.42            ## opacité sous laquelle un point d'une carte ne se dessine pas
## Une forme cache au moins cette part de ce que cache celle de près. La moyenne arrive plus tôt sur un PC modeste
## (« tree_near », display_settings.gd) : elle doit cacher autant. La lointaine arrive partout à la même distance.
const HIDES: Array[float] = [1.0, 0.97, 0.85]
const LOW := 0.25            ## m : une petite chose du sol ne cache personne, même couché
const ISLANDS := [1, 2]
## Une seule des deux sortes de blé, d'orge… peut manquer à une île : ses champs sont tous près du rivage, ou tous loin.
const SOMEWHERE := "crop"

var _errors := ErrorCounter.new()
var _checks := 0
var _failures := 0
var _pages: Array[PackedByteArray] = []
var _side := 0               ## côté d'une planche (points)


func _initialize() -> void:
	OS.add_logger(_errors)
	_test_forms()
	_test_small()
	_test_everywhere()
	print("RÉSUMÉ : %d vérification(s), %d échec(s), %d erreur(s) de script" % [_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


## Ce que chaque forme cache d'un homme, vue de plusieurs côtés.
func _test_forms() -> void:
	for page: PackedByteArray in load(Model.FOLDER % Model.PICTURES).get_meta("feuilles").slice(0, CARDS):
		var image := Image.new()
		image.load_webp_from_buffer(page)
		image.convert(Image.FORMAT_RGBA8)
		_side = image.get_width()
		_pages.append(image.get_data())
	var jobs := [] # [modèle, forme, ses surfaces]
	for model: String in Looks.MODELS:
		if Looks.SORTS[Looks.MODELS[model]].reach.size() > 1: # les petites choses du sol n'ont qu'une forme
			for k in 3:
				var mesh := Model.form(model, k)
				jobs.append([model, k, range(mesh.get_surface_count()).map(func(s: int) -> Array:
					return [mesh.surface_get_name(s) == Model.WOOD, mesh.surface_get_arrays(s)]), 0.0])
	var task := WorkerThreadPool.add_group_task(func(j: int) -> void: jobs[j][3] = _hidden(jobs[j][2]), jobs.size())
	WorkerThreadPool.wait_for_group_task_completion(task)
	var near := {}
	for job: Array in jobs:
		if job[1] == 0:
			near[job[0]] = job[3]
		else:
			_check(job[3] >= near[job[0]] * HIDES[mini(job[1], HIDES.size() - 1)], "%s, forme %d : ne cache que %.0f %% de ce que cache celle de près" % [job[0], job[1], 100.0 * job[3] / near[job[0]]])


## Les mètres carrés que cachent ces surfaces ([toute pleine ?, ses tableaux]) à hauteur d'homme, en moyenne de plusieurs côtés.
func _hidden(surfaces: Array) -> float:
	var total := 0
	for side in SIDES:
		var look := Vector2.from_angle(PI * side / SIDES)
		var seen := {}
		for surface: Array in surfaces:
			var arrays: Array = surface[1]
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
			var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
			var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			for t in range(0, index.size(), 3):
				var a := index[t]
				var b := index[t + 1]
				var c := index[t + 2]
				var low := minf(points[a].y, minf(points[b].y, points[c].y))
				var high := maxf(points[a].y, maxf(points[b].y, points[c].y))
				if high < MAN.x or low > MAN.y:
					continue
				var p := Vector2(look.dot(Vector2(points[a].x, points[a].z)), points[a].y) / CELL
				var q := Vector2(look.dot(Vector2(points[b].x, points[b].z)), points[b].y) / CELL
				var r := Vector2(look.dot(Vector2(points[c].x, points[c].z)), points[c].y) / CELL
				var area := (q - p).cross(r - p)
				if absf(area) < 0.0001:
					continue
				var page := CARDS if surface[0] else int(colors[a].a * 255.0 + 0.5)
				for y in range(ceili(maxf(low, MAN.x) / CELL - 0.5), floori(minf(high, MAN.y) / CELL - 0.5) + 1):
					for x in range(ceili(minf(p.x, minf(q.x, r.x)) - 0.5), floori(maxf(p.x, maxf(q.x, r.x)) - 0.5) + 1):
						var key := x * 4096 + y
						if seen.has(key):
							continue
						var at := Vector2(x + 0.5, y + 0.5)
						var v := (at - p).cross(r - p) / area
						var w := (q - p).cross(at - p) / area
						if v < 0.0 or w < 0.0 or v + w > 1.0:
							continue
						if page < CARDS:
							var uv := uvs[a] * (1.0 - v - w) + uvs[b] * v + uvs[c] * w
							var texel := Vector2i((uv * _side).clamp(Vector2.ZERO, Vector2.ONE * (_side - 1)))
							if _pages[page][(texel.y * _side + texel.x) * 4 + 3] < CUT * 255.0:
								continue
						seen[key] = true
		total += seen.size()
	return total * CELL * CELL / SIDES


## Ce que sème ground_details.gd reste assez bas pour ne cacher personne.
func _test_small() -> void:
	for entry: Dictionary in Style.DETAILS:
		for model: String in entry.things:
			var high: float = Model.form(model, 0).get_aabb().end.y * float(entry.size[1])
			_check(high <= LOW, "%s : %.2f m de haut, on s'y cacherait" % [model, high])


## Chaque modèle de nature_looks.gd pousse quelque part sur chaque île, ou au sol près du joueur ; un champ n'a qu'une sorte de tiges.
func _test_everywhere() -> void:
	var small := {}
	for entry: Dictionary in Style.DETAILS:
		for model: String in entry.things:
			small[model] = true
	var crops := {}
	for seed_value: int in ISLANDS:
		var data := IslandGenerator.generate(seed_value)
		var seen := {}
		for plant in Looks.of_trees(data, data.trees) + Looks.of_bushes(data) + Looks.of_grass(data):
			seen[plant.model] = true
		var of_field := {} # champ -> ses modèles
		var plants := Looks.of_crops(data).filter(func(plant: Dictionary) -> bool: return not (plant.model as String).begins_with(Looks.CROP_EDGE))
		_check(plants.size() == data.crops.size(), "île %d : %d touffes dessinées pour %d" % [seed_value, plants.size(), data.crops.size()])
		for k in mini(plants.size(), data.crops.size()):
			of_field.get_or_add(data.crops[k].field, {})[plants[k].model] = true
		for field: int in of_field:
			crops.merge(of_field[field])
			_check(of_field[field].size() == 1, "île %d, champ %d : %s mêlés" % [seed_value, field, of_field[field].keys()])
		for model: String in Looks.MODELS:
			_check(seen.has(model) or small.has(model) or Looks.MODELS[model] == SOMEWHERE, "île %d : %s ne pousse nulle part" % [seed_value, model])
	for model: String in Looks.MODELS:
		_check(Looks.MODELS[model] != SOMEWHERE or crops.has(model) or model.begins_with(Looks.CROP_EDGE), "%s ne pousse nulle part" % model)


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : " + message)
