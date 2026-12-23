extends Node3D
## Marques au sol : un MultiMesh par sorte, posé sur le relief, qui pâlit avec l'âge.
## Ne lit que MatchClient. Une sorte de Tracks.KINDS = une entrée dans LOOKS.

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
const LIFT := 0.04           ## au-dessus du sol, pour ne pas scintiller
const REFRESH := 0.2         ## secondes entre deux mises à jour
const LIMIT := 400           ## marques affichées par sorte, au plus
const OLD_ALPHA := 0.35      ## opacité d'une trace près de disparaître
const FADE_END := 0.1        ## dernière part de vie : elle s'efface tout à fait
const SEGMENTS := 10

var _data: IslandData
var _client: MatchClient
var _layers := {}            ## sorte -> MultiMesh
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
	for kind: String in LOOKS:
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.use_colors = true
		multi.mesh = mark_mesh(LOOKS[kind], material)
		multi.instance_count = LIMIT
		multi.visible_instance_count = 0
		var node := MultiMeshInstance3D.new()
		node.multimesh = multi
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# Les instances sont partout sur l'île : la boîte ne doit pas les écarter.
		node.custom_aabb = AABB(Vector3(-IslandData.HALF, -20, -IslandData.HALF),
				Vector3(IslandData.HALF * 2.0, 250, IslandData.HALF * 2.0))
		add_child(node)
		_layers[kind] = multi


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
	for kind: String in _layers:
		_layers[kind].visible_instance_count = used.get(kind, 0)


## Nombre de marques affichées de cette sorte.
func shown(kind: String) -> int:
	return _layers[kind].visible_instance_count
