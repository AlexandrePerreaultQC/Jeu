extends Node3D
## Les silhouettes de lumière qu'un Dash laisse derrière lui (« ghosts » dans power_looks.gd),
## et le voile qui fait briller tout un corps. Une silhouette est une seule maille : un corps
## dans la pose du Dash, assemblé une fois, donc un seul dessin chacune.

const Parts := preload("res://src/view/powers/power_parts.gd")
const Looks := preload("res://src/powers/power_looks.gd")
const BodyRig := preload("res://src/view/body_rig.gd")
const BodyPose := preload("res://src/view/body_pose.gd")
const BodyMotion := preload("res://src/view/body_motion.gd")
const PowerGestures := preload("res://src/view/powers/power_gestures.gd")
const PackedMesh := preload("res://src/view/packed_mesh.gd")
const SoftJoints := preload("res://src/view/soft_joints.gd")

const KEPT := 12          ## silhouettes en même temps, au plus
const COARSE := 0.03      ## la forme la plus simple dont les détails restent plus petits que cela (m)
## Sous la ceinture, l'étoffe suit la cuisse qui est devant elle : de combien au plus, et à quelle longueur de tissu (m) ; wide : elle
## passe d'une jambe à l'autre sur cette demi-largeur (m).
const CLOTH := {"with": 0.7, "from": 0.35, "wide": 0.12}
const GLAZE := {"shine": 0.62, "inside": 0.22, "edge": 1.4, "open_near": Vector2(0.4, 1.6)} ## le voile : power_ghost.gdshader

static var _body: ArrayMesh

var _ghosts: Array[Dictionary] = [] ## {node, paint, left, life}
var _glazes: Array[Dictionary] = [] ## {parts, paint, left, life}
var _clock := 0.0


## at : les pieds ; dir : le sens de la course, à plat.
func drop(at: Vector3, dir: Vector3, key: String) -> void:
	var look: Dictionary = Looks.LOOKS[key].ghosts
	var ghost: Dictionary
	if _ghosts.size() < KEPT:
		var paint := Parts.paint("ghost", key, {}, 0)
		ghost = {"node": Parts.show(self, silhouette(), paint), "paint": paint}
	else:
		ghost = _ghosts.pop_front()
	ghost.left = look.life
	ghost.life = look.life
	ghost.node.global_transform = Transform3D(Basis.looking_at(dir, Vector3.UP), at)
	ghost.node.visible = true
	ghost.paint.set_shader_parameter("behind", -dir * float(look.sweep))
	_ghosts.append(ghost)


## Tout le corps brille, puis reprend ses couleurs. Un autre voile déjà posé (un coup reçu) reste.
func glaze(rig: Node3D, key: String, seconds: float) -> void:
	var paint := Parts.paint("ghost", key, GLAZE, 1)
	var parts: Array[MeshInstance3D] = []
	for part: MeshInstance3D in rig.meshes:
		if part.material_overlay == null and part.mesh != null:
			part.material_overlay = paint
			parts.append(part)
	_glazes.append({"parts": parts, "paint": paint, "left": seconds, "life": seconds})


func advance(delta: float) -> void:
	_clock += delta
	for ghost in _ghosts:
		if ghost.left <= 0.0:
			continue
		ghost.left -= delta
		ghost.node.visible = ghost.left > 0.0
		ghost.paint.set_shader_parameter("gone", 1.0 - maxf(ghost.left / ghost.life, 0.0))
		ghost.paint.set_shader_parameter("clock", _clock)
	var kept: Array[Dictionary] = []
	for one in _glazes:
		one.left -= delta
		var k := maxf(float(one.left) / float(one.life), 0.0)
		one.paint.set_shader_parameter("power", k * k)
		if k > 0.0:
			kept.append(one)
			continue
		for part: Variant in one.parts:
			if is_instance_valid(part) and part.material_overlay == one.paint:
				part.material_overlay = null
	_glazes = kept


## Le corps du Dash en une maille, tourné vers -Z. Ses articulations plient : chaque sommet va là où l'emmènent ses os, selon ses
## parts (soft_joints.gd).
static func silhouette() -> ArrayMesh:
	if _body != null:
		return _body
	var rig := BodyRig.new()
	rig.build()
	var before := _places(rig)
	var pose := BodyPose.new()
	var motion := BodyMotion.new()
	motion.start(0.0)
	motion.fill(pose)
	PowerGestures.lunge(pose, Vector3.FORWARD)
	rig.pose(pose)
	var after := _places(rig)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for part in rig.meshes:
		if part.mesh != null:
			_add(st, part, rig, before, after)
	st.generate_normals()
	st.index()
	rig.free()
	_body = st.commit()
	return _body


## La place de chaque nœud d'un corps, vue du corps.
static func _places(rig: BodyRig) -> Dictionary:
	var out := {rig: Transform3D.IDENTITY}
	for node: Node3D in rig.find_children("*", "Node3D", true, false):
		out[node] = out[node.get_parent()] * node.transform
	return out


## Ajoute une maille, chaque sommet emmené par ses os.
static func _add(st: SurfaceTool, part: MeshInstance3D, rig: BodyRig, before: Dictionary, after: Dictionary) -> void:
	var arrays := part.mesh.surface_get_arrays(0)
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	for shape: Array in PackedMesh.shapes(part.mesh):
		if shape[0] <= COARSE:
			index = shape[1]
	var moves: Array[Array] = [] # au-dessus de la ceinture, puis dessous
	for hangs: bool in [false, true]:
		moves.append(rig.bones_of(part, hangs).map(func(bone: Node3D) -> Transform3D: return after[bone] * before[bone].affine_inverse()))
	var trunk: bool = part in rig.layers()[0] or part in rig.layers()[1]
	var chest: Transform3D = after[rig.chest] * before[rig.chest].affine_inverse()
	var out := PackedVector3Array()
	for i in arrays[Mesh.ARRAY_VERTEX].size():
		var p: Vector3 = before[part] * arrays[Mesh.ARRAY_VERTEX][i]
		var parts: Color = arrays[Mesh.ARRAY_COLOR][i]
		if trunk and p.y < SoftJoints.WAIST.y:
			var held := 1.0 - smoothstep(SoftJoints.WAIST.x, SoftJoints.WAIST.y, p.y)
			var leg := float(CLOTH["with"]) * smoothstep(0.0, CLOTH.from, float(SoftJoints.SKIRT.top) - p.y)
			var right := smoothstep(-CLOTH.wide, CLOTH.wide, p.x)
			var below: Vector3 = (moves[1][0] * p).lerp((moves[1][2] * p).lerp(moves[1][1] * p, right), leg)
			out.append((chest * p).lerp(below, held))
		else:
			out.append((moves[0][0] * p) * (parts.a - parts.b) + (moves[0][1] * p) * parts.b + (moves[0][2] * p) * (1.0 - parts.a))
	for i in index:
		st.add_vertex(out[i])
