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

const KEPT := 12          ## silhouettes en même temps, au plus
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


## Le corps du Dash en une maille, tourné vers -Z.
static func silhouette() -> ArrayMesh:
	if _body != null:
		return _body
	var rig := BodyRig.new()
	rig.build()
	var pose := BodyPose.new()
	var motion := BodyMotion.new()
	motion.start(0.0)
	motion.fill(pose)
	PowerGestures.lunge(pose, Vector3.FORWARD)
	rig.pose(pose)
	var st := SurfaceTool.new()
	for part in rig.meshes:
		if part.mesh == null:
			continue
		var at := part.transform
		var up := part.get_parent()
		while up != rig:
			at = (up as Node3D).transform * at
			up = up.get_parent()
		for k in part.mesh.get_surface_count():
			st.append_from(part.mesh, k, at)
	rig.free()
	_body = st.commit()
	return _body
