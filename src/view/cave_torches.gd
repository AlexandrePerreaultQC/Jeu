extends Node3D
## Les flammes et les lumières vacillantes des torches d'une caverne, sur ses parois
## (places : cave_net_mesh.gd et cave_mesh.gd « wall_torches »). Réglages : cave_settings.gd.

const Settings := preload("res://src/view/cave_settings.gd")
const Flames := preload("res://src/view/flames.gd")

var _lights: Array[OmniLight3D] = []
var _clock := 0.0


## torches : [{flame: Vector3, out: Vector3 (hors du mur), entrance: bool}].
func setup(torches: Array) -> void:
	var set_up := Settings.TORCH
	var places: Array[Transform3D] = []
	for torch: Dictionary in torches:
		places.append(Flames.place(torch.flame, set_up.flame))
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
	add_child(Flames.always(places)) # allumées à toute heure


func _process(delta: float) -> void:
	_clock += delta
	var set_up := Settings.TORCH
	for k in _lights.size():
		var phase := k * 2.4
		var wave := 0.6 * sin(_clock * 9.0 + phase) + 0.4 * sin(_clock * 23.0 + phase * 2.3)
		_lights[k].light_energy = float(set_up.energy) * (1.0 + float(set_up.flicker) * wave)
