extends Node3D
## Dessine les arbres, les rochers, les pierres, les buissons, les hautes herbes et les cultures de l'île (nature_looks.gd dit lesquels, où).
## Autour de la caméra, chaque plante prend sa forme de près, puis celle à mi-distance, puis celle de loin, et un arbre finit en
## silhouette ; les formes se relaient dans le shader, d'après la vraie distance de chacune. Une « couche » réunit les plantes d'une
## forme qui sont devant la caméra, un seul appel de dessin par modèle ; elle est refaite à temps quand la caméra avance ou tourne.
## Les ombres ont leurs propres couches, tout autour : l'arbre qu'on ne voit pas porte la sienne dans l'image.
##
## Interface : plant(plants, display) pose tout d'un coup, follow(eye, corners) suit la caméra (à chaque image, tout seul), cover() dit
## ce qui cache un joueur, pour les tests. record, part et fill servent aussi aux petites choses du sol (ground_details.gd) ; sample()
## montre une fois chaque matière (warmup.gd).

const Looks := preload("res://src/view/nature_looks.gd")
const Model := preload("res://src/view/nature_model.gd")

const FLOATS := 20            ## par plante dans MultiMesh.buffer : placement (12), blanc (4), teinte et marque (4)
## « form » : ce qu'elle dessine ; « side » : le côté (m) des cases où elle prend les plantes ; « step », « turn » : elle est refaite avant que
## la caméra ait avancé d'autant (m) ou tourné d'autant (radians) ; « ends » : elle a les modèles dont cette forme s'arrête entre ces
## distances (m) ; « shadow » : elle ne sert qu'aux ombres.
const LAYERS := [
	{"form": 0, "side": 12.0, "step": 4.0, "turn": 0.26},
	{"form": 1, "side": 24.0, "step": 8.0, "turn": 0.35},
	{"form": 2, "side": 48.0, "step": 14.0, "turn": 0.5, "ends": [0.0, 250.0]},
	{"form": 2, "side": 96.0, "step": 24.0, "turn": 0.6, "ends": [250.0, INF]},
	{"form": 1, "side": 12.0, "step": 4.0, "shadow": true},
	{"form": 2, "side": 48.0, "step": 14.0, "shadow": true},
]
const SOON := 0.6             ## une couche par image est refaite dès cette part de son pas : elles ne tombent pas toutes dans la même
const SPREAD := 6.0           ## m : une plante dépasse de son pied d'autant, au plus
const ROOM := 32              ## une couche grandit de tant de places à la fois
const HORIZON_CHUNK := 256.0  ## m : côté des morceaux de silhouettes, qui ne bougent pas

var _cells := {}              ## côté des cases -> {case: {modèle: ses plantes, FLOATS nombres chacune}}
var _count := {}              ## modèle -> combien l'île en a
var _layers: Array[Dictionary] = [] ## celles de LAYERS : {look, at, ahead, wide, models: {modèle: {radius, multi, node}}}
var _low := INF               ## m : la plante la plus basse
var _high := -INF


func _enter_tree() -> void:
	RenderingServer.frame_pre_draw.connect(_look)


func _exit_tree() -> void:
	RenderingServer.frame_pre_draw.disconnect(_look)


## plants : ce que rend nature_looks.gd, tout ensemble. display : display_settings.gd.
func plant(plants: Array[Dictionary], display: Dictionary) -> void:
	Model.set_near("tree", display.tree_near)
	var skyline := {} # morceau -> {at, buffer, box}
	for p in plants:
		_count[p.model] = _count.get(p.model, 0) + 1
	Model.prepare(_count.keys())
	for look in LAYERS:
		_cells[look.side] = {}
	for p in plants:
		var one := record(p)
		for side: float in _cells:
			var key := _cell(p.at.origin, side)
			var here: Dictionary = _cells[side].get_or_add(key, {})
			if not here.has(p.model):
				here[p.model] = PackedFloat32Array()
			here[p.model].append_array(one)
		_low = minf(_low, p.at.origin.y)
		_high = maxf(_high, p.at.origin.y)
		if Looks.has_skyline(p.model):
			_add_skyline(skyline, p)
	for look in LAYERS:
		var layer := {"look": look, "at": Vector2.INF, "ahead": Vector2.RIGHT, "wide": PI, "models": {}}
		_layers.append(layer)
		for model: String in _count:
			var sort: Dictionary = Looks.SORTS[Looks.MODELS[model]]
			var end := _end(model, look.form, display)
			if look.get("shadow", false):
				if sort.get("shadow", false):
					_add(layer, model, minf(end, minf(Looks.SHADOW_FINE if look.form == 1 else Looks.SHADOW_FAR, display.shadow_range)))
			elif not look.has("ends") or (end >= look.ends[0] and (end < look.ends[1] or look.ends[1] == INF)):
				_add(layer, model, end)
	for key: Vector2i in skyline:
		_still(skyline[key])


static func _cell(at: Vector3, side: float) -> Vector2i:
	return Vector2i(floori(at.x / side), floori(at.z / side))


## La pente (montée par mètre vers x et vers z) en un seul nombre, que nature_vertex.gdshaderinc relit.
static func _slope_mark(slope: Vector2) -> float:
	var part := (slope / Looks.STEEP).clampf(-1.0, 1.0)
	return roundf(part.x * 22.0 + 22.0) * 45.0 + roundf(part.y * 22.0 + 22.0)


## Range une plante comme MultiMesh.buffer la veut : les trois lignes du placement, puis la teinte. Entre les deux, un blanc : sans
## couleurs d'instance, ce rendu lit n'importe quoi à leur place et en multiplie celles des sommets.
static func _row(at: Transform3D, tint: Color, mark: float) -> PackedFloat32Array:
	var b := at.basis
	return PackedFloat32Array([b.x.x, b.y.x, b.z.x, at.origin.x, b.x.y, b.y.y, b.z.y, at.origin.y,
			b.x.z, b.y.z, b.z.z, at.origin.z, 1, 1, 1, 1, tint.r, tint.g, tint.b, mark])


## Une plante de nature_looks.gd, telle que fill() la veut : FLOATS nombres.
static func record(p: Dictionary) -> PackedFloat32Array:
	return _row(p.at, p.tint, _slope_mark(p.slope))


## De quoi dessiner d'un coup toutes les plantes d'une forme, sans ombre ou rien que leur ombre.
static func part(mesh: Mesh, shadow := false) -> Dictionary:
	var node := MultiMeshInstance3D.new()
	node.multimesh = _multi(mesh)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visible = false
	return {"node": node, "multi": node.multimesh}


## Y met ces plantes, à la place des précédentes. box : la boîte qui les contient toutes.
static func fill(into: Dictionary, buffer: PackedFloat32Array, box: AABB) -> void:
	var count := buffer.size() / FLOATS
	into.node.visible = count > 0
	if count == 0:
		return
	var multi: MultiMesh = into.multi
	if multi.instance_count < count:
		multi.instance_count = ceili(float(count) / ROOM) * ROOM
	buffer.resize(multi.instance_count * FLOATS)
	multi.buffer = buffer
	multi.visible_instance_count = count
	multi.custom_aabb = box


## Montre une fois chaque matière, seule et en ombre : la carte graphique les prépare derrière l'écran de chargement.
static func sample(parent: Node3D, at: Vector3) -> void:
	for mesh in Model.samples():
		var small := Basis.from_scale(Vector3.ONE * 0.2 / maxf(mesh.get_aabb().size.length(), 0.2))
		for shadow: bool in [false, true]:
			var one := part(mesh, shadow)
			parent.add_child(one.node)
			one.node.global_position = at
			fill(one, _row(Transform3D(small, Vector3.ZERO), Color.WHITE, 0.0), AABB(-Vector3.ONE, Vector3.ONE * 2.0))


static func _multi(mesh: Mesh) -> MultiMesh:
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_colors = true
	multi.use_custom_data = true
	multi.mesh = mesh
	return multi


# --- Autour de la caméra ------------------------------------------------------

## Jusqu'où (m) se dessine cette forme.
static func _end(model: String, form: int, display: Dictionary) -> float:
	var reach := Model.reach(Looks.MODELS[model])
	if form < reach.size():
		return reach[form] * (1.0 + Looks.BLEND)
	var sort: Dictionary = Looks.SORTS[Looks.MODELS[model]]
	return display[sort.end] if sort.has("end") else INF


func _add(layer: Dictionary, model: String, radius: float) -> void:
	layer.models[model] = part(Model.form(model, layer.look.form), layer.look.get("shadow", false))
	layer.models[model].radius = radius
	add_child(layer.models[model].node)


func _look() -> void:
	var viewport := get_viewport()
	var camera := viewport.get_camera_3d() if viewport != null else null
	if camera == null:
		return
	var box := viewport.get_visible_rect()
	var corners := PackedVector3Array()
	for corner: Vector2 in [Vector2.ZERO, Vector2.RIGHT, Vector2.ONE, Vector2.DOWN]:
		corners.append(camera.project_ray_normal(box.position + box.size * corner))
	follow(camera.global_position, corners)


## Refait les couches que la caméra quitte, et une de celles qu'elle quittera bientôt. corners : les directions des quatre coins de
## l'image ; sans elles, tout autour.
func follow(eye: Vector3, corners := PackedVector3Array()) -> void:
	var here := Vector2(eye.x, eye.z)
	var ahead := Vector2.ZERO
	for corner in corners:
		ahead += Vector2(corner.x, corner.z)
	var half := 0.0 if ahead.length() > 0.01 else PI
	for corner in corners:
		half = maxf(half, absf(ahead.angle_to(Vector2(corner.x, corner.z))))
	if half > PI * 0.45: # la caméra regarde presque droit en bas ou en haut
		half = PI
	var next := {}
	var most := SOON
	for layer in _layers:
		var used := _used(layer, here, ahead, half)
		if used >= 1.0:
			_fill(layer, here, ahead, half)
		elif used > most:
			most = used
			next = layer
	if not next.is_empty():
		_fill(next, here, ahead, half)


## La part de sa marge que la caméra a prise à cette couche ; dès 1, il y manquerait des plantes.
static func _used(layer: Dictionary, here: Vector2, ahead: Vector2, half: float) -> float:
	var moved: float = here.distance_to(layer.at) / layer.look.step
	if layer.wide >= PI:
		return moved
	return INF if half >= PI else maxf(moved, 1.0 - (layer.wide - half - absf(layer.ahead.angle_to(ahead))) / layer.look.turn)


func _fill(layer: Dictionary, here: Vector2, ahead: Vector2, half: float) -> void:
	layer.at = here
	layer.ahead = ahead
	layer.wide = minf(half + layer.look.get("turn", INF), PI)
	var side: float = layer.look.side
	var cells: Dictionary = _cells[side]
	var reach := side * 0.7072 + SPREAD ## m : du milieu d'une case à ce qui en dépasse
	var more: float = side * 0.7072 + layer.look.step
	var far := 0.0
	var buffers := {}
	for model: String in layer.models:
		far = maxf(far, layer.models[model].radius)
		buffers[model] = PackedFloat32Array()
	for key: Vector2i in _around(cells, here, side, far + layer.look.step):
		if not cells.has(key):
			continue
		var middle: Vector2 = (Vector2(key) + Vector2(0.5, 0.5)) * side - here
		var away := middle.length()
		if away - more > far or (away > reach and layer.wide < PI and absf(ahead.angle_to(middle)) > layer.wide + asin(reach / away)):
			continue
		var plants: Dictionary = cells[key]
		for model: String in plants:
			if layer.models.has(model) and away - more <= layer.models[model].radius:
				buffers[model].append_array(plants[model])
	var wide := minf(far, 4000.0) + more + side
	var box := AABB(Vector3(here.x - wide, _low - SPREAD, here.y - wide), Vector3(wide * 2.0, _high - _low + SPREAD * 8.0, wide * 2.0))
	for model: String in layer.models:
		fill(layer.models[model], buffers[model], box)


## Les cases à moins de far mètres : celles d'un carré, ou toutes s'il en compte plus que l'île.
static func _around(cells: Dictionary, at: Vector2, side: float, far: float) -> Array:
	var span := ceili(minf(far, 1.0e5) / side)
	if (2 * span + 1) * (2 * span + 1) >= cells.size():
		return cells.keys()
	var middle := Vector2i((at / side).floor())
	var out: Array[Vector2i] = []
	for x in range(middle.x - span, middle.x + span + 1):
		for z in range(middle.y - span, middle.y + span + 1):
			out.append(Vector2i(x, z))
	return out


# --- À l'horizon ----------------------------------------------------------------

func _add_skyline(skyline: Dictionary, p: Dictionary) -> void:
	var key := _cell(p.at.origin, HORIZON_CHUNK)
	if not skyline.has(key):
		skyline[key] = {"at": Vector3((key.x + 0.5) * HORIZON_CHUNK, p.at.origin.y, (key.y + 0.5) * HORIZON_CHUNK), "buffer": PackedFloat32Array(), "box": AABB()}
	var chunk: Dictionary = skyline[key]
	var size: float = Model.frame_side(p.model) * p.at.basis.y.length()
	var at: Vector3 = p.at.origin - chunk.at
	var index := float(Model.horizon_index(p.model))
	var mark := index if fposmod(p.at.origin.x * 3.7, 1.0) < 0.5 else -index - 1.0
	chunk.buffer.append_array(_row(Transform3D(Basis.from_scale(Vector3.ONE * size), at), p.tint, mark))
	var box := AABB(at - Vector3(size, 0, size) * 0.5, Vector3(size, size, size))
	chunk.box = box if chunk.box.size == Vector3.ZERO else chunk.box.merge(box)


func _still(chunk: Dictionary) -> void:
	var node := MultiMeshInstance3D.new()
	node.multimesh = _multi(Model.horizon_card())
	node.multimesh.instance_count = chunk.buffer.size() / FLOATS
	node.multimesh.buffer = chunk.buffer
	node.multimesh.custom_aabb = chunk.box
	node.position = chunk.at
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)


## Ce qui cache un joueur : pour chaque modèle, combien il y en a et jusqu'où (m) chaque forme se voit ; la dernière sans fin si rien ne la remplace.
func cover() -> Dictionary:
	var out := {}
	for model: String in _count:
		var ends := []
		for layer in _layers:
			if not layer.look.get("shadow", false) and layer.models.has(model):
				ends.append(layer.models[model].radius)
		if Looks.has_skyline(model):
			ends.append(INF)
		out[model] = [_count[model], ends]
	return out
