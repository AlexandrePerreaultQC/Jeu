extends Node3D
## La colonne de lumière blanche qui monte d'un rituel de résurrection.

const HEIGHT := 160.0
const RADIUS := 0.7
const FOOT := 3.0 ## la colonne part au-dessus des têtes : on continue d'y voir
const TINT := Color(1.0, 1.0, 1.0, 0.4)
const GLOW := Color(0.95, 0.97, 1.0, 0.16) ## halo autour du cœur

var beams: Array[Node3D] = []


## rituals : {pos, left} (instantané du serveur).
func sync(rituals: Array) -> void:
	while beams.size() < rituals.size():
		beams.append(_beam())
		add_child(beams[-1])
	for k in beams.size():
		beams[k].visible = k < rituals.size()
		if beams[k].visible:
			beams[k].position = rituals[k].pos


func _beam() -> Node3D:
	var root := Node3D.new()
	for line: Array in [[RADIUS * 0.45, TINT], [RADIUS, GLOW], [RADIUS * 2.2, Color(GLOW, 0.06)]]:
		var mesh := CylinderMesh.new()
		mesh.top_radius = line[0]
		mesh.bottom_radius = line[0]
		mesh.height = HEIGHT
		mesh.cap_top = false
		mesh.cap_bottom = false
		var material := StandardMaterial3D.new()
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		material.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		material.cull_mode = BaseMaterial3D.CULL_DISABLED
		material.disable_fog = true # visible de loin, même par temps couvert
		material.albedo_color = line[1]
		var node := MeshInstance3D.new()
		node.mesh = mesh
		node.material_override = material
		node.position.y = FOOT + HEIGHT * 0.5
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(node)
	var light := OmniLight3D.new()
	light.light_color = Color(0.95, 0.97, 1.0)
	light.light_energy = 2.5
	light.omni_range = 14.0
	light.position.y = 2.5
	root.add_child(light)
	return root
