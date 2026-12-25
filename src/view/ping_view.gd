extends Node3D
## Dans le monde : une colonne fine et un losange au-dessus de chaque repère d'équipe.

const PingRules := preload("res://src/game/ping_rules.gd")

const HEIGHT := 12.0
const WIDTH := 0.12

var marks: Array[Node3D] = []


## pings : {by, pos, at} (instantané du serveur).
func sync(pings: Array) -> void:
	while marks.size() < pings.size():
		marks.append(_mark())
		add_child(marks[-1])
	for k in marks.size():
		marks[k].visible = k < pings.size()
		if marks[k].visible:
			marks[k].position = pings[k].pos


func _mark() -> Node3D:
	var root := Node3D.new()
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.albedo_color = Color(PingRules.COLOR, 0.8)
	material.no_depth_test = true # se voit à travers les murs : c'est un repère
	material.disable_fog = true
	var beam := CylinderMesh.new()
	beam.top_radius = WIDTH
	beam.bottom_radius = WIDTH * 0.3
	beam.height = HEIGHT
	var gem := SphereMesh.new()
	gem.radius = 0.55
	gem.height = 1.4
	gem.radial_segments = 4
	gem.rings = 1
	for part: Array in [[beam, HEIGHT * 0.5], [gem, HEIGHT + 0.7]]:
		var node := MeshInstance3D.new()
		node.mesh = part[0]
		node.material_override = material
		node.position.y = part[1]
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(node)
	return root
