extends Node3D
## Les flammes et les lumières vacillantes des torches d'une caverne, sur ses parois
## (places : cave_net_mesh.gd et cave_mesh.gd « wall_torches »). Réglages : cave_settings.gd.

const Settings := preload("res://src/view/cave_settings.gd")
const LightsView := preload("res://src/view/lights_view.gd")
const FlameShader := preload("res://shaders/flame.gdshader")

var _lights: Array[OmniLight3D] = []
var _clock := 0.0


## torches : [{flame: Vector3, out: Vector3 (hors du mur), entrance: bool}].
func setup(torches: Array) -> void:
	var set_up := Settings.TORCH
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = LightsView.flame_mesh()
	mm.instance_count = torches.size()
	for k in torches.size():
		var torch: Dictionary = torches[k]
		mm.set_instance_transform(k, Transform3D(Basis.from_scale(Vector3.ONE * float(set_up.flame)), torch.flame))
		mm.set_instance_color(k, Color.WHITE)
		mm.set_instance_custom_data(k, Color(-100.0, 100.0, k * 2.4, 0.0)) # allumée à toute heure
		var light := OmniLight3D.new()
		light.light_color = set_up.light
		light.omni_range = set_up.range
		light.light_energy = set_up.energy
		light.light_specular = 0.0
		# Un peu au-devant de la flamme : la paroi autour s'éclaire sans saturer.
		light.position = (torch.flame as Vector3) + (torch.out as Vector3) * 0.35 + Vector3.UP * 0.2
		light.distance_fade_enabled = true
		light.distance_fade_begin = set_up.mouth_seen if torch.entrance else set_up.seen
		add_child(light)
		_lights.append(light)
	var material := ShaderMaterial.new()
	material.shader = FlameShader
	var flames := MultiMeshInstance3D.new()
	flames.multimesh = mm
	flames.material_override = material
	flames.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(flames)


func _process(delta: float) -> void:
	_clock += delta
	var set_up := Settings.TORCH
	for k in _lights.size():
		var phase := k * 2.4
		var wave := 0.6 * sin(_clock * 9.0 + phase) + 0.4 * sin(_clock * 23.0 + phase * 2.3)
		_lights[k].light_energy = float(set_up.energy) * (1.0 + float(set_up.flicker) * wave)
