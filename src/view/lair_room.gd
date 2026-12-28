extends Node3D
## La salle à thème d'un repaire (lair_room_settings.gd) : ses lumières, l'eau et les planches
## des épaves, les bougies et le vitrail des clochers. Aspect seulement, aucune collision.

const Settings := preload("res://src/view/lair_room_settings.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const Massif := preload("res://src/world/massif.gd")

const WAX := Color(0.75, 0.66, 0.50)
const PLANK := Color(0.20, 0.13, 0.08)
const FLAME := Color(1.0, 0.72, 0.30)
const WINDOW := Vector2(4.4, 5.6)   ## m
const PIXELS := Vector2i(176, 224)  ## image du vitrail, peinte à la construction

var _lights: Array = [] ## [lumière, force, phase]
var _clock := 0.0


## L'ambiance de la salle où se trouve « eye », ou « usual » ailleurs.
static func ambience_at(data: RefCounted, eye: Vector3, usual: Dictionary) -> Dictionary:
	for lair: Dictionary in data.mountains:
		var room: Dictionary = Settings.ROOMS.get(lair.get("boss", ""), {})
		if not room.is_empty() and Vector2(eye.x, eye.z).distance_to(lair.pos) < float(lair.spec.massif.mouth):
			return room
	return usual


## Ce qui ne bouge pas va dans le maillage du repaire : mb, et glow pour les flammes.
func setup(lair: Dictionary, room: Dictionary, mb: MeshBuilder, glow: MeshBuilder) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(float(lair.rot) * 1000000.0) + 11
	for spot: Array in room.lights:
		var light := OmniLight3D.new()
		light.position = _place(lair, spot[0])
		light.light_color = spot[1]
		light.light_energy = spot[2]
		light.omni_range = spot[3]
		_add(light, spot[4])
	var moon := SpotLight3D.new()
	moon.light_color = room.moon[0]
	moon.light_energy = room.moon[1]
	moon.spot_range = Settings.MOON.range
	moon.spot_angle = Settings.MOON.angle
	moon.position = _place(lair, [0.0, Settings.MOON.height, 0.0])
	moon.rotation.x = -PI * 0.5
	_add(moon, false)
	if room.has("water"):
		_water(lair, room.water)
	for k in int(room.get("planks", 0)):
		var a := rng.randf() * TAU
		var r := rng.randf_range(12.0, 17.0)
		var at := _place(lair, [cos(a) * r, 0.03, sin(a) * r])
		mb.box(Transform3D(Basis(Vector3.UP, rng.randf() * TAU), at), Vector3(-rng.randf_range(0.6, 1.3), 0.0, -0.11),
				Vector3(rng.randf_range(0.6, 1.3), 0.09, 0.11), PLANK.darkened(rng.randf() * 0.3))
	for group: Array in room.get("candles", []):
		for k in 11:
			var at := _place(lair, [group[0] + rng.randf_range(-0.9, 0.9), 0.0, group[1] + rng.randf_range(-0.9, 0.9)])
			var tall := rng.randf_range(0.2, 0.7)
			mb.cone(Transform3D.IDENTITY, at, 0.08, 0.06, tall, 5, WAX.darkened(rng.randf() * 0.2))
			glow.cone(Transform3D.IDENTITY, at + Vector3.UP * tall, 0.05, 0.0, 0.16, 4, FLAME)
	if room.has("window"):
		_window(lair, float(room.window))


static func _place(lair: Dictionary, spot: Array) -> Vector3:
	var p := Massif.point(lair, Vector2(spot[0], spot[2]))
	return Vector3(p.x, float(lair.y) + float(spot[1]), p.y)


func _add(light: Light3D, flickers: bool) -> void:
	light.distance_fade_enabled = true
	light.distance_fade_begin = Settings.SEEN
	add_child(light)
	if flickers:
		_lights.append([light, light.light_energy, _lights.size() * 2.4])


func _process(delta: float) -> void:
	_clock += delta
	for entry: Array in _lights:
		var phase: float = entry[2]
		var wave := 0.6 * sin(_clock * 7.0 + phase) + 0.4 * sin(_clock * 17.0 + phase * 2.3)
		(entry[0] as Light3D).light_energy = float(entry[1]) * (1.0 + Settings.FLICKER * wave)


## Une lame d'eau sur le sol, qui accroche les lumières.
func _water(lair: Dictionary, set_up: Dictionary) -> void:
	var disc := CylinderMesh.new()
	disc.top_radius = set_up.radius
	disc.bottom_radius = set_up.radius
	disc.height = 0.002
	disc.radial_segments = 48
	disc.rings = 0
	disc.cap_bottom = false
	var ripples := FastNoiseLite.new()
	ripples.frequency = 0.025
	var bumps := ripples.get_seamless_image(128, 128)
	bumps.bump_map_to_normal_map(5.0)
	bumps.generate_mipmaps()
	var material := StandardMaterial3D.new()
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.albedo_color = set_up.color
	material.metallic = 0.3
	material.roughness = 0.08
	material.normal_enabled = true
	material.normal_texture = ImageTexture.create_from_image(bumps)
	material.normal_scale = 0.25
	material.uv1_triplanar = true
	material.uv1_scale = Vector3.ONE * 0.2
	material.render_priority = -1 # sous les zones annoncées au sol
	var pool := MeshInstance3D.new()
	pool.mesh = disc
	pool.material_override = material
	pool.position = _place(lair, [0.0, 0.015, 0.0])
	pool.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(pool)


## Une lancette à losanges et sa rosace, au fond de la salle, face à l'entrée.
func _window(lair: Dictionary, away: float) -> void:
	var image := Image.create_empty(PIXELS.x, PIXELS.y, false, Image.FORMAT_RGBA8)
	var tones: Array[Color] = [Color(0.10, 0.16, 0.60), Color(0.14, 0.30, 0.75), Color(0.40, 0.10, 0.52),
			Color(0.07, 0.38, 0.45), Color(0.62, 0.07, 0.05)]
	var half := WINDOW.x * 0.5
	var spring := WINDOW.y - half * 1.6 ## où commence l'ogive
	var rose := Vector2(0.0, spring + 0.5)
	for py in PIXELS.y:
		for px in PIXELS.x:
			var p := Vector2((float(px) / PIXELS.x - 0.5) * WINDOW.x, (1.0 - float(py) / PIXELS.y) * WINDOW.y)
			var inside := minf(half - absf(p.x), p.y)
			if p.y > spring:
				inside = minf(inside, WINDOW.x - maxf(p.distance_to(Vector2(-half, spring)), p.distance_to(Vector2(half, spring))))
			if inside <= 0.0:
				continue
			var color: Color
			var lead := inside < 0.07
			var off := p.distance_to(rose)
			if off < 1.2:
				var petal := fposmod((p - rose).angle() / TAU * 12.0, 1.0)
				lead = lead or off > 1.14 or absf(off - 0.75) < 0.035 or absf(off - 0.3) < 0.035 \
						or (off > 0.3 and minf(petal, 1.0 - petal) * off < 0.02)
				color = Color(1.0, 0.72, 0.18) if off < 0.3 else (Color(0.80, 0.12, 0.08) if off < 0.75 else Color(0.95, 0.46, 0.08))
			else:
				var a := p.x * 2.2 + p.y * 1.3 + 50.0
				var b := p.x * -2.2 + p.y * 1.3 + 50.0
				lead = lead or minf(fposmod(a, 1.0), 1.0 - fposmod(a, 1.0)) < 0.06 \
						or minf(fposmod(b, 1.0), 1.0 - fposmod(b, 1.0)) < 0.06
				color = tones[absi(hash(Vector2i(int(a), int(b)))) % tones.size()]
			image.set_pixel(px, py, Color(0.015, 0.012, 0.014) if lead else color)
	image.generate_mipmaps()
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.albedo_texture = ImageTexture.create_from_image(image)
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	var quad := QuadMesh.new()
	quad.size = WINDOW
	var node := MeshInstance3D.new()
	node.mesh = quad
	node.material_override = material
	node.position = _place(lair, [-away, 1.4 + WINDOW.y * 0.5, 0.0])
	node.rotation.y = atan2(cos(lair.rot), sin(lair.rot)) # face à l'entrée
	add_child(node)
