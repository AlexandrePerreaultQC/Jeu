extends Node3D
## Heure et météo à l'écran : soleil, lune, ciel, brouillard, pluie, feux des maisons,
## feuillage percé autour du joueur caché. Les données viennent de weather.gd.

const IslandData := preload("res://src/world/island_data.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Weather := preload("res://src/world/weather.gd")
const Homes := preload("res://src/world/homes.gd")
const SkyShader := preload("res://shaders/sky.gdshader")
const RainShader := preload("res://shaders/rain.gdshader")

const DROPS := 1500
const LAMPS := 4             ## feux éclairants : ceux des maisons les plus proches
const LAMP_REACH := 70.0
const SKY_EVERY := 0.1       ## secondes entre deux mises à jour du ciel
const NEAR_EVERY := 0.25     ## et entre deux recherches des maisons proches

const DAY_TOP := Color(0.30, 0.55, 0.86)
const DAY_LOW := Color(0.74, 0.84, 0.91)
const DUSK_TOP := Color(0.27, 0.30, 0.52)
const DUSK_LOW := Color(0.93, 0.60, 0.40)
const NIGHT_TOP := Color(0.035, 0.055, 0.13)
const NIGHT_LOW := Color(0.10, 0.14, 0.24)
const RAIN_TOP := Color(0.44, 0.48, 0.54)
const RAIN_LOW := Color(0.62, 0.66, 0.70)
const SUN := Color(1.0, 0.94, 0.82)
const SUN_LOW := Color(1.0, 0.66, 0.40)
const MOON := Color(0.62, 0.74, 1.0)
const AMBIENT_DAY := Color(0.68, 0.74, 0.86)
const AMBIENT_NIGHT := Color(0.34, 0.44, 0.72)

var sky_now := {}            ## dernier état appliqué (Weather.at)

var _frozen := {}
var _view: IslandView
var _weather: Weather
var _homes := Homes.new()
var _sky: ShaderMaterial
var _rain: MeshInstance3D
var _rain_material: ShaderMaterial
var _lamps: Array[OmniLight3D] = []
var _label: Label
var _sky_wait := 0.0
var _near_wait := 0.0
var _flicker := 0.0


func setup(data: IslandData, view: IslandView, weather: Weather) -> void:
	_view = view
	_weather = weather
	_homes.setup(data)
	_sky = ShaderMaterial.new()
	_sky.shader = SkyShader
	var sky := Sky.new()
	sky.sky_material = _sky
	sky.radiance_size = Sky.RADIANCE_SIZE_32
	sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL
	view.environment.sky = sky
	view.environment.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	_rain_material = ShaderMaterial.new()
	_rain_material.shader = RainShader
	_rain = MeshInstance3D.new()
	_rain.mesh = _drops(_rain_material)
	_rain.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# Le maillage suit la caméra dans le shader : ne jamais l'écarter de l'image.
	_rain.custom_aabb = AABB(Vector3.ONE * -20000.0, Vector3.ONE * 40000.0)
	_rain.visible = false
	add_child(_rain)
	for k in LAMPS:
		var lamp := OmniLight3D.new()
		lamp.light_color = Color(1.0, 0.62, 0.28)
		lamp.omni_range = 9.0
		lamp.omni_attenuation = 1.2
		lamp.light_specular = 0.0
		lamp.visible = false
		add_child(lamp)
		_lamps.append(lamp)
	_build_label()


## Impose un temps (Weather.at), pour les images d'essai.
func freeze(state: Dictionary) -> void:
	_frozen = state
	_sky_wait = 0.0


## À chaque image. viewer : pieds du joueur ; eye : caméra ; hidden : le serveur le dit caché.
func update(time: float, delta: float, viewer: Vector3, eye: Vector3, hidden := false) -> void:
	_sky_wait -= delta
	if _sky_wait <= 0.0:
		_sky_wait = SKY_EVERY
		_apply(_weather.at(time) if _frozen.is_empty() else _frozen, time)
	_near_wait -= delta
	if _near_wait <= 0.0:
		_near_wait = NEAR_EVERY
		_find_homes(eye)
	_flicker += delta
	var night: float = sky_now.night
	for k in _lamps.size():
		_lamps[k].light_energy = lerpf(0.9, 1.7, night) \
				* (1.0 + 0.10 * sin(_flicker * 9.0 + k * 2.1) + 0.06 * sin(_flicker * 23.0 + k))
	_view.bush_material.set_shader_parameter("viewer", viewer)
	_label.visible = hidden


func _apply(state: Dictionary, time: float) -> void:
	sky_now = state
	var hour: float = state.hour
	var night: float = state.night
	var grey: float = maxf(state.rain, state.cloud * 0.6)
	# Lueur de l'aube et du crépuscule : au milieu du passage du jour à la nuit.
	var glow := 4.0 * night * (1.0 - night) * (1.0 - grey * 0.8)
	var top := DAY_TOP.lerp(RAIN_TOP, grey).lerp(DUSK_TOP, glow).lerp(NIGHT_TOP, smoothstep(0.35, 1.0, night))
	var low := DAY_LOW.lerp(RAIN_LOW, grey).lerp(DUSK_LOW, glow * 0.9).lerp(NIGHT_LOW, smoothstep(0.45, 1.0, night))
	_sky.set_shader_parameter("top", top)
	_sky.set_shader_parameter("horizon", low)
	_sky.set_shader_parameter("stars", smoothstep(0.6, 1.0, night))
	_sky.set_shader_parameter("cloud", state.cloud)
	_sky.set_shader_parameter("cloud_color", Color(0.97, 0.97, 0.98).lerp(RAIN_TOP.darkened(0.1), grey)
			.lerp(low, 0.25 + 0.5 * glow).lerp(Color(0.09, 0.11, 0.18), smoothstep(0.4, 1.0, night)))
	_sky.set_shader_parameter("drift", time * 0.006)

	# Une seule lumière : le soleil, puis la lune, échangés quand elle est éteinte.
	var is_moon := night > 0.5
	var turn: float
	if is_moon:
		turn = fposmod(hour - Weather.DUSK, 24.0) / (24.0 - Weather.DUSK + Weather.DAWN)
	else:
		turn = (hour - Weather.DAWN) / (Weather.DUSK - Weather.DAWN)
	turn = clampf(turn, 0.0, 1.0)
	# Jamais plus bas que 14 degrés : les ombres resteraient trop longues pour la carte d'ombres.
	var height := deg_to_rad(lerpf(14.0, 56.0 if is_moon else 62.0, sin(turn * PI)))
	var side := lerpf(-1.9, 1.9, turn) + 0.66
	_view.sun.rotation = Vector3(-height, side, 0.0)
	var strength := absf(night - 0.5) * 2.0
	var clear: float = 1.0 - 0.75 * grey
	_view.sun.light_energy = (0.30 if is_moon else 0.78) * smoothstep(0.0, 0.8, strength) * clear
	_view.sun.light_color = MOON if is_moon else SUN.lerp(SUN_LOW, 1.0 - smoothstep(0.0, 0.35, sin(turn * PI)))
	_view.sun.shadow_enabled = _view.sun.light_energy > 0.03
	_sky.set_shader_parameter("disc_dir", _view.sun.basis.z)
	_sky.set_shader_parameter("disc_size", 0.05 if is_moon else 0.035)
	_sky.set_shader_parameter("disc_color", (Color(0.90, 0.93, 1.0) if is_moon else _view.sun.light_color.lightened(0.3))
			.lerp(low, 1.0 - smoothstep(0.0, 0.4, strength)))

	var env := _view.environment
	env.ambient_light_color = AMBIENT_DAY.lerp(AMBIENT_NIGHT, night)
	env.ambient_light_energy = lerpf(0.64 + 0.12 * grey, 0.34, night)
	env.fog_light_color = low
	env.fog_density = 0.0001 + 0.012 * pow(state.fog, 1.6) + 0.0012 * state.rain + 0.0012 * night
	env.fog_sky_affect = clampf(state.fog * 0.9 + state.rain * 0.3, 0.0, 0.95)
	_view.glow_material.albedo_color = Color.WHITE

	_rain.visible = state.rain > 0.01
	_rain_material.set_shader_parameter("strength", state.rain)
	_rain_material.set_shader_parameter("tone", low.lightened(0.25))


## Allume les feux des maisons proches et met la pluie à l'abri sous leur toit.
func _find_homes(eye: Vector3) -> void:
	var near: Array[Vector2] = [] # (distance, indice)
	for k in _homes.list.size():
		var d := _view.fires[k].distance_to(eye)
		if d < LAMP_REACH:
			near.append(Vector2(d, k))
	near.sort()
	var shelters: Array[Projection] = []
	for k in LAMPS:
		_lamps[k].visible = k < near.size()
		if k >= near.size():
			shelters.append(Projection(Transform3D(Basis.IDENTITY, Vector3.ONE * 1.0e6)))
			continue
		var index := int(near[k].y)
		var home := _homes.list[index]
		_lamps[k].position = _view.fires[index]
		var size := Vector3(home.half.x + 0.3, home.size.y + home.plan.rise * 0.5, home.half.y + 0.3)
		shelters.append(Projection(Transform3D(Basis.from_scale(Vector3.ONE / size), Vector3.ZERO)
				* (home.inv as Transform3D)))
	_rain_material.set_shader_parameter("shelter", shelters)


static func _drops(material: Material) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var verts := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	for k in DROPS:
		var at := Vector3(rng.randf(), rng.randf(), rng.randf())
		for corner: Vector2 in [Vector2(-1, 0), Vector2(1, 0), Vector2(1, 1), Vector2(-1, 0),
				Vector2(1, 1), Vector2(-1, 1)]:
			verts.append(at)
			uv.append(corner)
			uv2.append(Vector2((k + 0.5) / DROPS, 0))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_TEX_UV2] = uv2
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.surface_set_material(0, material)
	return mesh


func _build_label() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 1
	add_child(layer)
	_label = Label.new()
	_label.text = "Caché"
	_label.visible = false
	_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_label.add_theme_font_size_override("font_size", 26)
	_label.add_theme_color_override("font_color", Color(0.72, 0.92, 0.55))
	_label.add_theme_color_override("font_outline_color", Color.BLACK)
	_label.add_theme_constant_override("outline_size", 6)
	_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_label.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_label.offset_left = -100.0
	_label.offset_right = 100.0
	_label.offset_top = 70.0
	_label.offset_bottom = 110.0
	layer.add_child(_label)
