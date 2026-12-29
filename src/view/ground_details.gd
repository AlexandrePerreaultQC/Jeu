extends Node3D
## Petites choses du sol (bruyère, champignons, ardoises ; à la plage, coquillages, galets, bois flotté) et herbe rase autour du
## joueur, pour donner de l'échelle. Affichage seul : faites au fil de la marche, sans collision. Le même morceau d'île donne
## toujours les mêmes. Chaque morceau est calculé sur un autre cœur (_compute) : il prendrait à lui seul presque toute une image ;
## ensuite, un seul appel de dessin par modèle, tous morceaux réunis. Réglages : ground_style.gd ; modèles : nature_looks.gd.

const IslandData := preload("res://src/world/island_data.gd")
const Style := preload("res://src/world/ground_style.gd")
const Styles := preload("res://src/world/island_styles.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const Decor := preload("res://src/view/decor.gd")
const NatureLooks := preload("res://src/view/nature_looks.gd")
const NatureModel := preload("res://src/view/nature_model.gd")
const NatureView := preload("res://src/view/nature_view.gd")

const MOVE_STEP := 6.0 ## mètres marchés avant de chercher les morceaux à faire
const FLOOR_EDGE := 0.15 ## herbe tenue à cette distance des murs (m)
const BARE_EDGE := [0.88, 0.26] ## bord d'un rond nu : part du rayon, puis ce qu'il en varie d'un brin à l'autre
const NO_TASK := -1
const FLOATS := 16      ## par touffe d'herbe rase dans MultiMesh.buffer : placement (12) et couleur (4)
const DRY := 0.15       ## m : rien plus bas, la mer y monte
const EARTHY := [0.5, 1.7] ## la teinte du sol ne change celle d'une touffe qu'entre ces deux parts

var bare: Array[Vector3] = []  ## ronds où rien ne pousse : (x, z, rayon) ; à donner avant update()

var _data: IslandData
var _extras := true           ## entrées « extra » de Style.DETAILS
var _ground_at: Callable     ## case de la grille -> couleur du sol, sa sorte dans l'alpha (Style.KIND_*)
var _lawn: ArrayMesh         ## une touffe d'herbe rase, ou null
var _chunks := {}            ## Vector2i -> {lawn: MultiMeshInstance3D ou null, things: {modèle: PackedFloat32Array}}
var _parts := {}             ## modèle -> ce qui les dessine tous (NatureView.part)
var _trees := {}             ## morceau -> les arbres au pied desquels il se trouve des choses
var _floors: Array[Dictionary] = [] ## bâtiments autour du morceau en calcul
var _rounds: Array[Vector3] = [] ## de même, les ronds nus
var _wanted: Array[Vector2i] = []
var _last := Vector3.INF
var _task := NO_TASK
var _key := Vector2i.ZERO    ## le morceau en calcul
var _made := {}              ## son résultat : {origin, lawn, things}


## lawn : matière de l'herbe rase ; null, il n'y en a pas.
func setup(data: IslandData, ground_at: Callable, extras := true, lawn: Material = null) -> void:
	_extras = extras
	_data = data
	_ground_at = ground_at
	_lawn = Decor.model("herbe", {"herbe": lawn}) if lawn != null else null
	var wanted := {}
	var hosts := {}
	for entry: Dictionary in Style.DETAILS:
		if extras or not entry.get("extra", false):
			for model: String in entry.things:
				wanted[model] = true
			for kind: String in entry.get("under", []):
				hosts[kind] = true
	NatureModel.prepare(wanted.keys())
	for model: String in wanted:
		_parts[model] = NatureView.part(NatureModel.form(model, 0))
		add_child(_parts[model].node)
	for tree in data.trees:
		if hosts.has(tree.kind):
			_trees.get_or_add(Vector2i((Vector2(tree.pos.x, tree.pos.z) / Style.DETAIL_CHUNK).floor()), []).append(tree)


func _exit_tree() -> void:
	_settle()


## Reste-t-il des morceaux à faire ou à montrer ?
func pending() -> bool:
	return _task != NO_TASK or not _wanted.is_empty()


## À chaque image ; un seul morceau est fait à la fois.
func update(viewer: Vector3) -> void:
	if viewer.distance_squared_to(_last) > MOVE_STEP * MOVE_STEP:
		_last = viewer
		_plan(Vector2(viewer.x, viewer.z))
	if _task != NO_TASK:
		if not WorkerThreadPool.is_task_completed(_task):
			return
		_settle()
		_chunks[_key] = {"lawn": _lawn_node(_made.lawn, _made.origin), "things": _made.things}
		_draw_things()
	if not _wanted.is_empty():
		_key = _wanted.pop_back()
		_task = WorkerThreadPool.add_task(_compute.bind(_key), false, "sol")


func _settle() -> void:
	if _task != NO_TASK:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = NO_TASK


## Les morceaux à portée, les plus proches en fin de liste ; les lointains sont retirés.
func _plan(at: Vector2) -> void:
	var half := Style.DETAIL_CHUNK * 0.5
	var reach := Style.DETAIL_RANGE + Style.DETAIL_CHUNK
	_wanted.clear()
	var centre := Vector2i((at / Style.DETAIL_CHUNK).floor())
	var span := ceili(reach / Style.DETAIL_CHUNK)
	for dz in range(-span, span + 1):
		for dx in range(-span, span + 1):
			var key := centre + Vector2i(dx, dz)
			if not _chunks.has(key) and not (_task != NO_TASK and key == _key) \
					and _centre(key).distance_to(at) < Style.DETAIL_RANGE + half:
				_wanted.append(key)
	_wanted.sort_custom(func(a: Vector2i, b: Vector2i) -> bool:
			return _centre(a).distance_squared_to(at) > _centre(b).distance_squared_to(at))
	for key: Vector2i in _chunks.keys():
		if _centre(key).distance_to(at) > reach + half:
			if _chunks[key].lawn != null:
				_chunks[key].lawn.queue_free()
			_chunks.erase(key)


static func _centre(key: Vector2i) -> Vector2:
	return (Vector2(key) + Vector2(0.5, 0.5)) * Style.DETAIL_CHUNK


## Exécuté dans le fil de calcul : ne lit que l'île, ne touche pas à la scène.
func _compute(key: Vector2i) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(Vector3i(_data.seed_value, key.x, key.y))
	var side := Style.DETAIL_CHUNK
	var corner := Vector2(key) * side
	var middle := _centre(key)
	var origin := Vector3(middle.x, _data.surface_at(middle.x, middle.y), middle.y)
	_floors = _floors_near(middle, side)
	_rounds = bare.filter(func(c: Vector3) -> bool:
			return middle.distance_to(Vector2(c.x, c.y)) < side * 0.71 + c.z * (BARE_EDGE[0] + BARE_EDGE[1]))
	var things := {}
	for entry: Dictionary in Style.DETAILS:
		if _extras or not entry.get("extra", false):
			for p in _spots(entry, key, rng):
				_place(things, entry, p, rng)
	_made = {"origin": origin, "things": things, "lawn": _sow(corner, origin, rng) if _lawn != null else PackedFloat32Array()}


## Où essayer cette entrée de Style.DETAILS dans un morceau.
func _spots(entry: Dictionary, key: Vector2i, rng: RandomNumberGenerator) -> PackedVector2Array:
	var out := PackedVector2Array()
	if entry.has("under"):
		for tree: Dictionary in _trees.get(key, []):
			if tree.kind in entry.under:
				for n in int(float(entry.each) + rng.randf()):
					out.append(Vector2(tree.pos.x, tree.pos.z) + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(entry.within[0], entry.within[1]))
		return out
	var side := Style.DETAIL_CHUNK
	for n in int(side * side / float(entry.every)):
		var heart := (Vector2(key) + Vector2(rng.randf(), rng.randf())) * side
		for k in int(entry.get("cluster", 1)):
			out.append(heart + Vector2.from_angle(rng.randf() * TAU) * sqrt(rng.randf()) * float(entry.get("spread", 0.0)))
	return out


## Une chose en p, si le sol s'y prête.
func _place(things: Dictionary, entry: Dictionary, p: Vector2, rng: RandomNumberGenerator) -> void:
	var model: String = entry.things[rng.randi() % entry.things.size()]
	var plant := {"rot": rng.randf() * TAU, "scale": rng.randf_range(entry.size[0], entry.size[1])}
	if maxf(absf(p.x), absf(p.y)) > IslandData.HALF - 4.0:
		return
	var i: int = _data.index_at(p.x, p.y)
	var ground: Color = _ground_at.call(i)
	if _data.blocked[i] != 0 or ground.a != float(entry.on) or _covered(p):
		return
	if _data.slope_at(p.x, p.y) > (Style.LAWN_SLOPE if entry.on == Style.KIND_GRASS else NatureLooks.STEEP):
		return
	if entry.has("shore") and (Styles.at(_data, p.x, p.y) == Styles.SEA) != entry.shore:
		return
	plant.pos = Vector3(p.x, _data.surface_at(p.x, p.y), p.y)
	if plant.pos.y < DRY:
		return
	var tint: Color = entry.get("tint", Color.WHITE)
	if entry.get("earthy", false):
		tint = (ground / Style.GRASS).clamp(Color.WHITE * EARTHY[0], Color.WHITE * EARTHY[1])
	var one := NatureLooks.planted(_data, model, plant, tint)
	if not things.has(model):
		things[model] = PackedFloat32Array()
	things[model].append_array(NatureView.record(one))


## Toutes les choses des morceaux présents, un appel de dessin par modèle.
func _draw_things() -> void:
	var reach := Style.DETAIL_RANGE + Style.DETAIL_CHUNK * 3.0
	var box := AABB(_last - Vector3.ONE * reach, Vector3.ONE * reach * 2.0)
	for model: String in _parts:
		var buffer := PackedFloat32Array()
		for chunk: Dictionary in _chunks.values():
			if chunk.things.has(model):
				buffer.append_array(chunk.things[model])
		NatureView.fill(_parts[model], buffer, box)


## Les bâtiments qui touchent un morceau : rien ne pousse à travers leur plancher.
func _floors_near(middle: Vector2, side: float) -> Array[Dictionary]:
	return _data.buildings.filter(func(b: Dictionary) -> bool:
			return b.kind != "field" and Vector2(b.pos.x, b.pos.z).distance_to(middle) \
					< side * 0.71 + Vector2(b.size.x, b.size.z).length() * 0.5)


## Sous un plancher, dans un rond nu ou sur la montagne du dragon, que son modèle habille ?
func _covered(p: Vector2) -> bool:
	if _data.peak_box.has_point(p) and DragonPlan.covers(_data, p):
		return true
	for c in _rounds:
		if p.distance_to(Vector2(c.x, c.y)) < c.z * (BARE_EDGE[0] + BARE_EDGE[1] * fposmod(p.x * 7.13 + p.y * 3.71, 1.0)):
			return true
	for b in _floors:
		var local := (p - Vector2(b.pos.x, b.pos.z)).rotated(b.rot).abs()
		if local.x < b.size.x * 0.5 + FLOOR_EDGE and local.y < b.size.z * 0.5 + FLOOR_EDGE:
			return true
	return false


## L'herbe rase d'un morceau, au format de MultiMesh.buffer.
func _sow(corner: Vector2, origin: Vector3, rng: RandomNumberGenerator) -> PackedFloat32Array:
	var side := Style.DETAIL_CHUNK
	var out := PackedFloat32Array()
	var grounds := {} # case -> couleur : une vingtaine de touffes par case
	var step := sqrt(float(Style.LAWN.every))
	var count := int(side / step)
	for iz in count:
		for ix in count:
			var p := corner + Vector2(ix + rng.randf(), iz + rng.randf()) * step
			var turn := rng.randf() * TAU
			var size := rng.randf_range(Style.LAWN.size[0], Style.LAWN.size[1])
			if maxf(absf(p.x), absf(p.y)) > IslandData.HALF - 4.0:
				continue
			var i := _data.index_at(p.x, p.y)
			if not grounds.has(i):
				grounds[i] = _ground_at.call(i) if _data.blocked[i] == 0 and _data.road_dist[i] > Style.ROAD_HALF + 1.5 \
						else Color(0, 0, 0, 0)
			var ground: Color = grounds[i]
			if ground.a != Style.KIND_GRASS or _covered(p) or _data.slope_at(p.x, p.y) > Style.LAWN_SLOPE:
				continue
			var b := Basis(Vector3.UP, turn).scaled(Vector3.ONE * size)
			var at := Vector3(p.x, _data.surface_at(p.x, p.y), p.y) - origin
			out.append_array([b.x.x, b.y.x, b.z.x, at.x, b.x.y, b.y.y, b.z.y, at.y,
					b.x.z, b.y.z, b.z.z, at.z, ground.r, ground.g, ground.b, 1.0])
	return out


func _lawn_node(tufts: PackedFloat32Array, origin: Vector3) -> MultiMeshInstance3D:
	if tufts.is_empty():
		return null
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_colors = true
	multi.mesh = _lawn
	@warning_ignore("integer_division")
	multi.instance_count = tufts.size() / FLOATS
	multi.buffer = tufts
	var node := MultiMeshInstance3D.new()
	node.multimesh = multi
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_end = float(Style.LAWN.range) + Style.DETAIL_CHUNK * 0.75
	node.position = origin
	add_child(node)
	return node
