extends Node3D
## Heure et météo à l'écran : soleil, lune, ciel, brouillard, pluie, feux des maisons,
## feuillage percé autour du joueur caché. Les données viennent de weather.gd.

const BodyLights := preload("res://src/view/body_lights.gd")
const IslandData := preload("res://src/world/island_data.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Weather := preload("res://src/world/weather.gd")
const Homes := preload("res://src/world/homes.gd")
const SkyShader := preload("res://shaders/sky.gdshader")
const RainShader := preload("res://shaders/rain.gdshader")
const Massif := preload("res://src/world/massif.gd")
const Cave := preload("res://src/view/cave_settings.gd")
const LairRoom := preload("res://src/view/lair_room.gd")
const Sky3D := preload("res://src/view/sky_settings.gd")
const BreedLooks := preload("res://src/view/breed_looks.gd")
const Surface := preload("res://src/view/surface_settings.gd")
const WindView := preload("res://src/view/wind_view.gd")

const DROPS := 1500
const SHELTERS := 12 ## boîtes à l'abri de la pluie (voir shaders/rain.gdshader)
const SHELTER_HOMES := 4     ## maisons proches, sous les toits desquelles il ne pleut pas
const HALL_HEIGHT := 2.3   ## lanternes de scène, au-dessus de l'estrade
const LAMP_REACH := 70.0
const SKY_EVERY := 0.1       ## secondes entre deux mises à jour du ciel
const WETTING := 12.0        ## secondes d'averse pour que le sol soit trempé
const DRYING := 50.0         ## et pour sécher ensuite
const NEAR_EVERY := 0.25     ## et entre deux recherches des maisons proches

var haze := 1.0 ## part de la brume de l'air qu'on garde : moins, vu de très haut
var sky_now := {}            ## dernier état appliqué (Weather.at)
var clock := 0.0             ## heure de la partie, au dernier appel de update()
var wetness := 0.0           ## sol : 0 sec, 1 trempé

var _frozen := {}
var _view: IslandView
var _weather: Weather
var _homes := Homes.new()
var _sky: ShaderMaterial
var _fill: DirectionalLight3D ## appoint sans ombre ; null en affichage léger
var _rain: MeshInstance3D
var _rain_material: ShaderMaterial
var _gusts: WindView    ## sur la montée du dragon
var _lamps: Array[OmniLight3D] = []
var _data: IslandData
var _ambient := 0.0     ## lumière ambiante du moment, à ciel ouvert
var _ambient_color := Color.WHITE
var _fill_energy := 0.0
var _fog_color := Color.WHITE
var _scatter := 0.0
var _inside := -1.0     ## 0 à ciel ouvert, 1 au fond d'une caverne ; -1 : pas encore mesuré
var _hall: OmniLight3D  ## seconde lumière chaude, sur l'estrade de la taverne la plus proche (ou null)
var _sky_wait := 0.0
var _near_wait := 0.0
var _flicker := 0.0


func setup(data: IslandData, view: IslandView, weather: Weather) -> void:
	_view = view
	_data = data
	_weather = weather
	_homes.setup(data)
	_sky = ShaderMaterial.new()
	_sky.shader = SkyShader
	view.environment.sky.sky_material = _sky
	view.environment.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	# Le ciel ne sert qu'au fond de l'image : inutile de le recopier en grand.
	view.environment.sky.radiance_size = Sky.RADIANCE_SIZE_32
	view.sun.shadow_opacity = Sky3D.SHADOW_OPACITY
	if view.display.fill_light:
		_fill = DirectionalLight3D.new()
		_fill.name = "Appoint"
		_fill.light_specular = 0.0
		_fill.shadow_enabled = false
		_fill.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
		add_child(_fill)
	_rain_material = ShaderMaterial.new()
	_rain_material.shader = RainShader
	_rain = MeshInstance3D.new()
	_rain.mesh = _drops(_rain_material)
	_rain.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# Le maillage suit la caméra dans le shader : ne jamais l'écarter de l'image.
	_rain.custom_aabb = AABB(Vector3.ONE * -20000.0, Vector3.ONE * 40000.0)
	_rain.visible = false
	add_child(_rain)
	_gusts = WindView.new()
	add_child(_gusts)
	_gusts.setup(data)
	for k in int(view.display.house_lamps): # feux des maisons les plus proches
		var lamp := OmniLight3D.new()
		lamp.light_color = Color(1.0, 0.62, 0.28)
		lamp.omni_range = 11.0
		lamp.omni_attenuation = 1.2
		lamp.light_specular = 0.0
		lamp.visible = false
		add_child(lamp)
		_lamps.append(lamp)
	if int(view.display.hall_lamps) <= 0:
		return
	_hall = OmniLight3D.new()
	_hall.light_color = Color(1.0, 0.70, 0.36)
	_hall.omni_range = 9.0
	_hall.omni_attenuation = 1.1
	_hall.light_specular = 0.0
	_hall.visible = false
	add_child(_hall)


## Impose un temps (Weather.at), pour les images d'essai.
func freeze(state: Dictionary) -> void:
	_frozen = state
	_sky_wait = 0.0


## À chaque image. viewer : pieds du joueur ; eye : caméra.
func update(time: float, delta: float, viewer: Vector3, eye: Vector3) -> void:
	_sky_wait -= delta
	if _sky_wait <= 0.0:
		_sky_wait = SKY_EVERY
		_apply(_weather.at(time) if _frozen.is_empty() else _frozen, time)
	_near_wait -= delta
	if _near_wait <= 0.0:
		_near_wait = NEAR_EVERY
		_find_homes(eye)
	_shade(delta, eye)
	_flicker += delta
	var night: float = sky_now.night
	# Les lumières portées par les bêtes et par les boss.
	BreedLooks.dark = maxf(night, _inside) if _view.display.carried_lights else 0.0
	BodyLights.allowed = _view.display.carried_lights
	for k in _lamps.size():
		_lamps[k].light_energy = lerpf(0.9, 2.2, night) \
				* (1.0 + 0.10 * sin(_flicker * 9.0 + k * 2.1) + 0.06 * sin(_flicker * 23.0 + k))
	if _hall != null:
		_hall.light_energy = lerpf(0.45, 1.6, night)
	_view.set_viewer(viewer)
	_view.light_sites(night, eye, delta)
	clock = time
	_gusts.update(time, night)


func _apply(state: Dictionary, time: float) -> void:
	sky_now = state
	var hour: float = state.hour
	var night: float = state.night
	var grey: float = maxf(state.rain, state.cloud * Sky3D.CLOUD_GREY)
	var open := 1.0 - grey * Sky3D.GREY_HIDES
	# Heure dorée près de l'aube et du soir, puis lueur au milieu du passage jour-nuit.
	var from_edge := minf(absf(hour - Weather.DAWN), absf(hour - Weather.DUSK))
	var golden := (1.0 - smoothstep(Sky3D.GOLDEN_FULL, Sky3D.GOLDEN_NONE, from_edge)) * open
	var glow := 4.0 * night * (1.0 - night)
	var now := Sky3D.blend(Sky3D.MOMENTS.day, Sky3D.MOMENTS.rain, grey)
	now = Sky3D.blend(now, Sky3D.MOMENTS.golden, golden)
	now = Sky3D.blend(now, Sky3D.MOMENTS.dusk, glow * open)
	now = Sky3D.blend(now, Sky3D.MOMENTS.night, smoothstep(0.4, 1.0, night))
	var low: Color = now.low

	# Une seule lumière à ombres : le soleil, puis la lune, échangés quand elle est éteinte.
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
	var clear: float = 1.0 - Sky3D.SUN_LOST * grey
	_view.sun.light_energy = float(now.sun_energy) * smoothstep(0.0, 0.8, strength) * clear
	_view.sun.light_color = now.sun
	var shadows: bool = _view.display.shadows
	# Ombres gardées même quand il s'éteint, entre soleil et lune : les couper fait préparer tout le décor une
	# seconde fois, d'un coup (1,7 s figée à la première tombée de la nuit).
	_view.sun.shadow_enabled = shadows

	_sky.set_shader_parameter("top", now.top)
	_sky.set_shader_parameter("horizon", low)
	_sky.set_shader_parameter("glow_color", now.glow)
	_sky.set_shader_parameter("glow", now.glow_strength)
	_sky.set_shader_parameter("stars", smoothstep(0.6, 1.0, night) * (1.0 - grey))
	_sky.set_shader_parameter("cloud", state.cloud)
	_sky.set_shader_parameter("cloud_color", now.cloud)
	_sky.set_shader_parameter("cloud_shade", now.cloud_shade)
	_sky.set_shader_parameter("drift", time * 0.006)
	_sky.set_shader_parameter("moon", 1.0 if is_moon else 0.0)
	_sky.set_shader_parameter("disc_dir", _view.sun.basis.z)
	_sky.set_shader_parameter("disc_size", Sky3D.DISC.moon if is_moon else Sky3D.DISC.sun)
	var disc := (Color(0.88, 0.92, 1.0) if is_moon else (now.sun as Color).lightened(0.45)) \
			.lerp(low, 1.0 - smoothstep(0.0, 0.4, strength))
	_sky.set_shader_parameter("disc_color", disc)
	# L'eau reflète ce ciel-là, et l'astre tant que les nuages ne le cachent pas.
	_view.water.set_sky({"horizon": low, "top": now.top, "dir": _view.sun.basis.z, "color": disc,
			"glint": smoothstep(0.0, 0.8, strength) * (1.0 - grey) * (Sky3D.MOON_GLINT if is_moon else 1.0),
			"rain": state.rain, "night": night})

	var env := _view.environment
	var ambient: Color = now.ambient
	var energy: float = float(now.ambient_energy) * (1.0 - Sky3D.FOG_DIMS * state.fog)
	var fill: float = float(now.fill_energy) * (1.0 - state.fog)
	if _fill != null:
		# L'appoint tourne avec l'heure sans saut : à l'opposé du soleil le jour, et de son
		# côté au crépuscule, pour garder les dernières lueurs sur ce qui lui fait face.
		_fill.rotation = Vector3(-deg_to_rad(Sky3D.FILL_HEIGHT), _azimuth(hour) + PI * (1.0 - glow), 0.0)
		_fill.light_color = now.fill
		_fill_energy = fill
	else:
		ambient = ambient.lerp(now.fill, fill)
		energy += fill * Sky3D.FILL_TO_AMBIENT
	# Sans ombres, ce rendu additionne les lumières autrement : on rétablit la clarté.
	if not shadows:
		_view.sun.light_energy *= float(now.flat_sun)
		energy *= float(now.flat_ambient)
	_ambient_color = ambient
	_ambient = energy
	_fog_color = now.fog
	_scatter = now.scatter
	env.fog_density = Sky3D.fog_density(state.fog, state.rain, night, golden) * haze
	if _view.effects != null:
		_view.effects.set_sun(_view.sun.basis.z, now.sun, golden, 0.0 if is_moon else smoothstep(0.0, 0.8, strength) * (1.0 - grey))
	env.fog_sky_affect = clampf(maxf(state.fog * 0.9 + state.rain * 0.3, Sky3D.SKY_HAZE * (1.0 - night)), 0.0, 0.95)
	_view.glow_material.albedo_color = Color.WHITE
	_view.set_night(night)
	BodyLights.night = night
	_view.set_wind(Surface.wind_strength(state))
	var rain: float = state.rain
	var goal := clampf(rain * 1.6, 0.0, 1.0)
	wetness = move_toward(wetness, goal, SKY_EVERY / (WETTING if goal > wetness else DRYING))
	if not _frozen.is_empty():
		wetness = goal
	_view.set_wet(wetness)

	_rain.visible = state.rain > 0.01
	_rain_material.set_shader_parameter("strength", state.rain)
	_rain_material.set_shader_parameter("tone", low.lightened(0.25))


## Sous la roche, le ciel n'entre plus : l'ambiance tombe, les torches prennent le relais.
## La même au fond quels que soient l'heure et le niveau d'affichage.
func _shade(delta: float, eye: Vector3) -> void:
	var target := 0.0 if _data == null else Massif.under_rock(_data, eye)
	_inside = target if _inside < 0.0 else move_toward(_inside, target, delta / float(Cave.AMBIENT.fade))
	var env := _view.environment
	var deep: Dictionary = Cave.AMBIENT
	if _inside > 0.0:
		var room := LairRoom.ambience_at(_data, eye, {})
		if not room.is_empty(): # salle à thème (lair_room_settings.gd) : plus noire
			deep = {"color": room.color, "energy": room.ambient, "haze": room.haze}
	env.ambient_light_color = _ambient_color.lerp(deep.color, _inside)
	env.ambient_light_energy = lerpf(_ambient, deep.energy, _inside)
	# La brume garde sa densité (on ne voit pas mieux dehors depuis l'ombre), pas sa clarté.
	env.fog_light_color = _fog_color.lerp(deep.haze, _inside)
	env.fog_sun_scatter = maxf(_scatter * (1.0 - _inside), Sky3D.LEAST_SCATTER)
	if _fill != null:
		_fill.light_energy = _fill_energy * (1.0 - _inside)


## Cap du soleil sur le tour complet, sans saut au fil des heures.
static func _azimuth(hour: float) -> float:
	var day := Weather.DUSK - Weather.DAWN
	var since := fposmod(hour - Weather.DAWN, 24.0)
	var turn := lerpf(-1.9, 1.9, since / day) if since < day \
			else lerpf(1.9, TAU - 1.9, (since - day) / (24.0 - day))
	return turn + 0.66


## Allume les feux des maisons proches et met la pluie à l'abri sous leur toit.
func _find_homes(eye: Vector3) -> void:
	var near: Array[Vector2] = [] # (distance, indice)
	for k in _homes.list.size():
		var d := _view.fires[k].distance_to(eye)
		if d < LAMP_REACH:
			near.append(Vector2(d, k))
	near.sort()
	if _hall != null:
		_hall.visible = false
	for spot in (near if _hall != null else ([] as Array[Vector2])):
		var tavern := _homes.list[int(spot.y)]
		if tavern.plan.has("stage") and _view.lit[int(spot.y)]:
			var stage: AABB = tavern.plan.stage
			_hall.position = (tavern.xf as Transform3D) * (stage.get_center() + Vector3.UP * HALL_HEIGHT)
			_hall.visible = true
			break
	var shelters: Array[Projection] = []
	var nowhere := Projection(Transform3D(Basis.IDENTITY, Vector3.ONE * 1.0e6))
	for k in _lamps.size():
		_lamps[k].visible = k < near.size() and _view.lit[int(near[k].y)]
		if k < near.size():
			_lamps[k].position = _view.fires[int(near[k].y)]
	for k in mini(SHELTER_HOMES, near.size()):
		var home := _homes.list[int(near[k].y)]
		# Une boîte par aile : il pleut dans la cour, et dans les lieux à ciel ouvert.
		for wing: Dictionary in ([] if home.plan.get("open", false) else home.plan.wings):
			var room: Rect2 = wing.rect
			var size := Vector3(room.size.x * 0.5 + 0.3, float(wing.eave) + home.plan.rise * 0.5, room.size.y * 0.5 + 0.3)
			var centre := room.get_center()
			if shelters.size() < SHELTERS:
				shelters.append(Projection(Transform3D(Basis.from_scale(Vector3.ONE / size), Vector3.ZERO)
						* Transform3D(Basis.IDENTITY, -Vector3(centre.x, 0, centre.y)) * (home.inv as Transform3D)))
	for box: Projection in Massif.shelters(_data, eye):
		shelters.push_front(box)
	shelters.resize(mini(shelters.size(), SHELTERS))
	while shelters.size() < SHELTERS:
		shelters.append(nowhere)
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
