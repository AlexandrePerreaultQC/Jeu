extends Node
## Cherche les trous d'une forme lointaine : la dessine par-dessus celle de près, sous huit angles, à la taille qu'elle a
## à l'écran quand elle la remplace, et compte les points qu'elle ne couvre plus. Il faut un affichage (xvfb-run).
## Interface : await holes(arrays, index, detail, both) rend la part perdue (%), au pire angle ; missing(…) rend ensuite
## les triangles d'une autre forme qui boucheraient ces trous. both : une toile, qui se voit des deux côtés.

const LEAST := 160     ## côté de l'image (points)
const MOST := 1024
const TURNS := [0.3, 1.87, 3.44, 5.01]
const RISES := [0.12, 0.6]
## Un point ne compte que loin du bord de la silhouette, qui bouge un peu sans que cela se voie.
const RIM := 2
const PROBES := 4000        ## rayons lancés au plus dans les trous d'un angle
const LAYERS := 12          ## faces vues de dos, donc pas dessinées, qu'un rayon traverse au plus
const CENTIMETRES := 100.0  ## Godot ne voit pas les triangles trop petits
const SOLID := "shader_type spatial; render_mode unshaded, blend_add, depth_test_disabled, %s; uniform vec3 tint; void fragment() { ALBEDO = tint; ALPHA = 1.0; }"
const COMPARE := "shader_type canvas_item; uniform sampler2D both : filter_nearest; uniform int rim; void fragment() {
	ivec2 at = ivec2(FRAGCOORD.xy);
	float inside = 1.0;
	for (int y = -1; y <= 1; y++) { for (int x = -1; x <= 1; x++) { inside = min(inside, texelFetch(both, at + ivec2(x, y) * rim, 0).r); } }
	float here = texelFetch(both, at, 0).g;
	COLOR = vec4(vec3(inside < 0.5 ? 0.0 : here > 0.5 ? 0.5 : 1.0), 1.0); }"

var _stage := SubViewport.new()
var _sheet := SubViewport.new()
var _camera := Camera3D.new()
var _near := MeshInstance3D.new()
var _far := MeshInstance3D.new()
var _rect := ColorRect.new()
var _paints: Array[Array] = [] ## d'un côté, puis des deux : [celle de près, la lointaine]
var _both := false
var _rays: Array[PackedVector3Array] = [] ## du dernier holes() : départs, puis directions


func _ready() -> void:
	_stage.own_world_3d = true
	for view: SubViewport in [_stage, _sheet]:
		view.render_target_update_mode = SubViewport.UPDATE_DISABLED
		add_child(view)
	var air := Environment.new()
	air.background_mode = Environment.BG_COLOR
	air.background_color = Color.BLACK
	_camera.environment = air
	_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	_stage.add_child(_camera)
	for sides: String in ["cull_back", "cull_disabled"]:
		_paints.append([Vector3(1, 0, 0), Vector3(0, 1, 0)].map(func(tint: Vector3) -> Material: return _paint(SOLID % sides, {"tint": tint})))
	_stage.add_child(_near)
	_stage.add_child(_far)
	_rect.material = _paint(COMPARE, {"both": _stage.get_texture(), "rim": RIM})
	_sheet.add_child(_rect)


static func _paint(code: String, values: Dictionary) -> ShaderMaterial:
	var paint := ShaderMaterial.new()
	paint.shader = Shader.new()
	paint.shader.code = code
	for key: String in values:
		paint.set_shader_parameter(key, values[key])
	return paint


## arrays : la maille de près ; index : les triangles de la forme lointaine ; detail : sa taille d'un point (m).
func holes(arrays: Array, index: PackedInt32Array, detail: float, both := false) -> float:
	_both = both
	_near.material_override = _paints[int(both)][0]
	_far.material_override = _paints[int(both)][1]
	_near.mesh = _bare(arrays, arrays[Mesh.ARRAY_INDEX])
	_far.mesh = _bare(arrays, index)
	var box := _near.mesh.get_aabb()
	var wide := box.size.length() * 1.05
	var side := clampi(ceili(wide / detail), LEAST, MOST)
	_stage.size = Vector2i(side, side)
	_sheet.size = _stage.size
	_rect.size = _stage.size
	_camera.size = wide
	_camera.far = wide * 4.0
	var worst := 0.0
	_rays = [PackedVector3Array(), PackedVector3Array()]
	for turn: float in TURNS:
		for rise: float in RISES:
			var way := Vector3(sin(turn) * cos(rise), sin(rise), cos(turn) * cos(rise))
			_camera.look_at_from_position(box.get_center() + way * wide * 1.5, box.get_center())
			for view: SubViewport in [_stage, _sheet]:
				view.render_target_update_mode = SubViewport.UPDATE_ONCE
				await RenderingServer.frame_post_draw
			var picture := _sheet.get_texture().get_image()
			picture.convert(Image.FORMAT_L8)
			var dots := picture.get_data()
			var bad := dots.count(255)
			worst = maxf(worst, 100.0 * bad / maxi(dots.size() - dots.count(0), 1))
			_aim(dots, bad, side)
	return worst


## Garde un rayon par trou de cette image.
func _aim(dots: PackedByteArray, bad: int, side: int) -> void:
	var step := ceili(float(bad) / PROBES)
	var from := dots.find(255)
	var rank := 0
	while from >= 0:
		if rank % step == 0:
			@warning_ignore("integer_division")
			_rays[0].append(_camera.project_ray_origin(Vector2(from % side + 0.5, from / side + 0.5)))
			_rays[1].append(-_camera.global_basis.z)
		rank += 1
		from = dots.find(255, from + 1)


## Les triangles de cette forme, la première rencontrée au fond de chaque trou.
func missing(arrays: Array, index: PackedInt32Array) -> PackedInt32Array:
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var faces := PackedVector3Array()
	for i in index:
		faces.append(at[i] * CENTIMETRES)
	var solid := TriangleMesh.new()
	solid.create_from_faces(faces)
	var met := {}
	var out := PackedInt32Array()
	for k in _rays[0].size():
		var way: Vector3 = _rays[1][k]
		var from: Vector3 = _rays[0][k] * CENTIMETRES
		for layer in LAYERS:
			var hit := solid.intersect_ray(from, way)
			if hit.is_empty():
				break
			var f: int = hit.face_index * 3
			if _both or (faces[f + 1] - faces[f]).cross(faces[f + 2] - faces[f]).dot(way) > 0.0:
				if not met.has(f):
					met[f] = true
					out.append_array(index.slice(f, f + 3))
				break
			from = hit.position + way * 0.01
	return out


static func _bare(arrays: Array, index: PackedInt32Array) -> ArrayMesh:
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	out[Mesh.ARRAY_VERTEX] = arrays[Mesh.ARRAY_VERTEX]
	out[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, out)
	return mesh
