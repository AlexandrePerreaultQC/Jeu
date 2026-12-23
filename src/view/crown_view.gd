extends MeshInstance3D
## Couronne dorée au-dessus d'une tête. Grossit un peu avec la distance pour rester
## lisible de loin.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")

const HEIGHT := 2.08     ## base, au-dessus des pieds (par-dessus casques et chapeaux)
const OWN_HEIGHT := 1.82 ## la mienne, posée sur la capuche : elle ne cache pas le viseur
const OWN_SIZE := 0.8
const RADIUS := 0.22
const BAND := 0.09
const SPIKE := 0.14
const SPIKES := 6
const GOLD := Color(1.0, 0.76, 0.12)
const JEWEL := Color(0.85, 0.06, 0.10)
const SEE := 260.0       ## au-delà, seul le repère de la boussole reste
const NEAR := 14.0       ## plus loin, elle grossit...
const MOST := 4.0        ## ... jusqu'à tant de fois

static var _mesh: ArrayMesh

var size := 1.0          ## facteur de taille


func _init() -> void:
	mesh = crown_mesh()
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	visibility_range_end = SEE
	position.y = HEIGHT


static func crown_mesh() -> ArrayMesh:
	if _mesh != null:
		return _mesh
	var mb := MeshBuilder.new()
	var steps := SPIKES * 2
	for k in steps:
		var u := Vector3(cos(k * TAU / steps), 0, sin(k * TAU / steps)) * RADIUS
		var v := Vector3(cos((k + 1) * TAU / steps), 0, sin((k + 1) * TAU / steps)) * RADIUS
		var tone := GOLD if k % 2 == 0 else GOLD.darkened(0.18)
		mb.quad(u, v, v + Vector3.UP * BAND, u + Vector3.UP * BAND, tone)
		# Une pointe sur deux facettes.
		var tip := (u if k % 2 == 1 else v) * 1.12 + Vector3.UP * (BAND + SPIKE)
		mb.tri(u + Vector3.UP * BAND, v + Vector3.UP * BAND, tip, tone)
		if k % 4 == 1:
			var mid := (u + v) * 0.53
			var side := (v - u) * 0.3
			mb.quad(mid - side + Vector3.UP * 0.02, mid + side + Vector3.UP * 0.02,
					mid + side + Vector3.UP * 0.07, mid - side + Vector3.UP * 0.07, JEWEL)
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED # dorée même la nuit
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	material.vertex_color_use_as_albedo = true
	material.vertex_color_is_srgb = true
	_mesh = mb.mesh(material)
	return _mesh


func _process(_delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera != null:
		scale = Vector3.ONE * size * clampf(camera.global_position.distance_to(global_position) / NEAR, 1.0, MOST)
