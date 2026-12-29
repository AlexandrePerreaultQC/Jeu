extends Node3D
## Marques au sol : un MultiMesh par sorte, posé sur le relief, qui pâlit avec l'âge.
## Ne lit que MatchClient. Une sorte de Tracks.KINDS = une entrée dans LOOKS. Dans les hautes
## herbes, un pas ou un sabot couche en plus les brins (CRUSHED).

const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Tracks := preload("res://src/game/tracks.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")

## « shapes » : ellipses [x, z, rayon x, rayon z] ou fers [x, z, rayon, épaisseur, « u »].
## x : gauche-droite, z : -1 vers l'avant, en mètres.
const LOOKS := {
	"foot": {"color": Color(0.16, 0.10, 0.05, 0.85), "shapes": [
			[-0.17, -0.55, 0.11, 0.17], [-0.17, -0.27, 0.085, 0.09],
			[0.17, 0.27, 0.11, 0.17], [0.17, 0.55, 0.085, 0.09]]},
	"hoof": {"color": Color(0.13, 0.08, 0.04, 0.9), "shapes": [
			[-0.27, -0.6, 0.19, 0.085, "u"], [0.27, -0.15, 0.19, 0.085, "u"],
			[-0.27, 0.35, 0.19, 0.085, "u"], [0.27, 0.8, 0.19, 0.085, "u"]]},
	"blood": {"color": Color(0.55, 0.0, 0.01, 0.95), "shapes": [
			# Les éclaboussures partent vers l'avant : elles disent le sens.
			[0.0, 0.12, 0.19, 0.17], [0.03, -0.2, 0.09, 0.11], [-0.02, -0.42, 0.06, 0.08],
			[0.01, -0.6, 0.035, 0.05], [0.24, 0.06, 0.045, 0.05]]},
}
## Herbe couchée par les pas, dans les hautes herbes : quelques brins pâles à plat.
const CRUSHED := {"kinds": ["foot", "hoof"], "color": Color(0.66, 0.70, 0.30, 0.9), "blades": 9,
		"length": 0.5, "width": 0.07, "lift": 0.06}
const GRASS_CELL := 8.0      ## côté des cases où l'on cherche les touffes
const LIFT := 0.04           ## au-dessus du sol, pour ne pas scintiller
const SOLE := 0.15           ## demi-longueur d'une semelle (m)
const REFRESH := 0.2         ## secondes entre deux mises à jour
const LIMIT := 400           ## marques affichées par sorte, au plus
const OLD_ALPHA := 0.35      ## opacité d'une trace près de disparaître
const FADE_END := 0.1        ## dernière part de vie : elle s'efface tout à fait
const SEGMENTS := 10

var _data: IslandData
var _client: MatchClient
var _layers := {}            ## sorte -> MultiMesh
var _grass := {}             ## case -> Array des touffes (x, z, rayon)
var _crushed: MultiMesh
var _wait := 0.0
var _viewer := Vector3.ZERO


func setup(data: IslandData, client: MatchClient) -> void:
	_data = data
	_client = client
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.vertex_color_is_srgb = true
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.roughness = 1.0
	material.metallic_specular = 0.0
	material.render_priority = -1 # avant les autres transparences (pluie, brume)
	for tuft: Dictionary in data.grass:
		var p: Vector3 = tuft.pos
		_grass.get_or_add(_cell(p.x, p.z), []).append(Vector3(p.x, p.z, IslandData.GRASS_RADIUS * float(tuft.scale)))
	for kind: String in LOOKS.keys() + ["grass"]:
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.use_colors = true
		multi.mesh = crushed_mesh(material) if kind == "grass" else mark_mesh(LOOKS[kind], material)
		multi.instance_count = LIMIT
		multi.visible_instance_count = 0
		var node := MultiMeshInstance3D.new()
		node.multimesh = multi
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# Les instances sont partout sur l'île : la boîte ne doit pas les écarter.
		node.custom_aabb = AABB(Vector3(-IslandData.HALF, -20, -IslandData.HALF),
				Vector3(IslandData.HALF * 2.0, 250, IslandData.HALF * 2.0))
		add_child(node)
		if kind == "grass":
			_crushed = multi
		else:
			_layers[kind] = multi


static func _cell(x: float, z: float) -> Vector2i:
	return Vector2i(floori(x / GRASS_CELL), floori(z / GRASS_CELL))


func in_grass(pos: Vector3) -> bool:
	var key := _cell(pos.x, pos.z)
	for dx in range(-1, 2):
		for dz in range(-1, 2):
			for tuft: Vector3 in _grass.get(key + Vector2i(dx, dz), []):
				if Vector2(tuft.x - pos.x, tuft.y - pos.z).length_squared() < tuft.z * tuft.z:
					return true
	return false


## Des brins couchés vers l'avant du pas, en éventail.
static func crushed_mesh(material: Material) -> ArrayMesh:
	var mb := MeshBuilder.new()
	var color: Color = CRUSHED.color
	for k in int(CRUSHED.blades):
		var turn := Basis(Vector3.UP, (k % 5 - 2) * 0.22)
		var root := Vector3((k % 3 - 1) * 0.16, CRUSHED.lift, 0.45 - 0.11 * k)
		var side := turn * Vector3(float(CRUSHED.width) * 0.5, 0, 0)
		var tip := root + turn * Vector3(0, 0, -float(CRUSHED.length))
		mb.tri(root - side, root + side, tip, color if k % 2 == 0 else color.darkened(0.15))
	return mb.mesh(material)


static func mark_mesh(look: Dictionary, material: Material) -> ArrayMesh:
	var mb := MeshBuilder.new()
	var color: Color = look.color
	for shape: Array in look.shapes:
		var centre := Vector3(shape[0], 0, shape[1])
		if shape.size() > 4: # fer à cheval, ouvert vers l'arrière
			var r: float = shape[2]
			for k in SEGMENTS:
				var a := lerpf(-0.75 * PI, 0.75 * PI, float(k) / SEGMENTS)
				var b := lerpf(-0.75 * PI, 0.75 * PI, float(k + 1) / SEGMENTS)
				var u := Vector3(sin(a), 0, -cos(a))
				var v := Vector3(sin(b), 0, -cos(b))
				mb.quad(centre + u * (r - float(shape[3])), centre + v * (r - float(shape[3])),
						centre + v * r, centre + u * r, color)
		else:
			for k in SEGMENTS:
				var a := k * TAU / SEGMENTS
				var b := (k + 1) * TAU / SEGMENTS
				mb.tri(centre, centre + Vector3(cos(b) * shape[2], 0, sin(b) * shape[3]),
						centre + Vector3(cos(a) * shape[2], 0, sin(a) * shape[3]), color)
	return mb.mesh(material)


func set_viewer(pos: Vector3) -> void:
	_viewer = pos


## Posée sur le triangle du relief qui est à l'écran (même découpe qu'island_view), et
## non sur la hauteur lissée : sinon la marque flotte ou s'enfonce dans les pentes.
static func ground_transform(data: IslandData, pos: Vector3, way: float) -> Transform3D:
	var fx := clampf((pos.x + IslandData.HALF) / IslandData.CELL, 0.0, IslandData.N - 1.001)
	var fz := clampf((pos.z + IslandData.HALF) / IslandData.CELL, 0.0, IslandData.N - 1.001)
	var i := int(fz) * IslandData.N + int(fx)
	var tx := fx - int(fx)
	var tz := fz - int(fz)
	var h := data.heights
	var dx: float
	var dz: float
	var y: float
	if tx + tz <= 1.0:
		dx = h[i + 1] - h[i]
		dz = h[i + IslandData.N] - h[i]
		y = h[i] + tx * dx + tz * dz
	else:
		dx = h[i + IslandData.N + 1] - h[i + IslandData.N]
		dz = h[i + IslandData.N + 1] - h[i + 1]
		y = h[i + IslandData.N + 1] - (1.0 - tx) * dx - (1.0 - tz) * dz
	if data.peak_box.has_point(Vector2(pos.x, pos.z)): # le sol exact de la montagne, plus fin que la grille
		y = data.surface_at(pos.x, pos.z)
		dx = data.surface_at(pos.x + SOLE, pos.z) - data.surface_at(pos.x - SOLE, pos.z)
		dz = data.surface_at(pos.x, pos.z + SOLE) - data.surface_at(pos.x, pos.z - SOLE)
		dx *= IslandData.CELL / (2.0 * SOLE)
		dz *= IslandData.CELL / (2.0 * SOLE)
	var up := Vector3(-dx, IslandData.CELL, -dz).normalized()
	var ahead := Vector3(-sin(way), 0, -cos(way))
	ahead = (ahead - up * ahead.dot(up)).normalized()
	var basis := Basis(ahead.cross(up), up, -ahead)
	return Transform3D(basis, Vector3(pos.x, y, pos.z) + up * LIFT)


static func alpha(age: float, life: float) -> float:
	var share := clampf(age / life, 0.0, 1.0)
	return lerpf(1.0, OLD_ALPHA, share) * clampf((1.0 - share) / FADE_END, 0.0, 1.0)


func _process(delta: float) -> void:
	_wait -= delta
	if _client == null or _wait > 0.0:
		return
	_wait = REFRESH
	refresh()


func refresh() -> void:
	var used := {}
	var flattened := 0
	# Les plus récentes d'abord : ce sont elles qu'on garde quand il y en a trop.
	for k in range(_client.tracks.size() - 1, -1, -1):
		var t: Dictionary = _client.tracks[k]
		var n: int = used.get(t.kind, 0)
		var spec: Dictionary = Tracks.KINDS[t.kind]
		var pos: Vector3 = t.pos
		if n >= LIMIT or not _layers.has(t.kind) \
				or Vector2(pos.x - _viewer.x, pos.z - _viewer.z).length() > float(spec.see):
			continue
		var multi: MultiMesh = _layers[t.kind]
		multi.set_instance_transform(n, ground_transform(_data, pos, t.way))
		multi.set_instance_color(n, Color(1, 1, 1, alpha(_client.wear - t.born, spec.life)))
		used[t.kind] = n + 1
		if t.kind in CRUSHED.kinds and flattened < LIMIT and in_grass(pos):
			_crushed.set_instance_transform(flattened, ground_transform(_data, pos, t.way))
			_crushed.set_instance_color(flattened, Color(1, 1, 1, alpha(_client.wear - t.born, spec.life)))
			flattened += 1
	_crushed.visible_instance_count = flattened
	for kind: String in _layers:
		_layers[kind].visible_instance_count = used.get(kind, 0)


## Nombre de marques affichées de cette sorte.
func shown(kind: String) -> int:
	return _layers[kind].visible_instance_count
