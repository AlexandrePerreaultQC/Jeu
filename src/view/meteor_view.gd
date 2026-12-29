extends Node3D
## La météorite chez le joueur : la boule de feu qui descend du ciel, sa cible qui rougit au
## sol, l'impact, puis le cratère. Apparence seule : lit MatchClient.meteor.

const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const LootView := preload("res://src/view/loot_view.gd")
const FlameCard := preload("res://src/view/flame_card.gd")

# --- Réglages (mètres et secondes) ---
const COME_FROM := Vector3(-400.0, 800.0, -260.0) ## d'où elle arrive, depuis le point visé
const CATCH_UP := 0.15        ## part de l'écart avec le serveur rattrapée à chacune de ses nouvelles
const RESYNC := 0.5           ## écart (s) au-delà duquel on suit le serveur d'un coup
const SIZE := 10.0            ## rayon de la roche
const TRAIL := 18             ## flammes de la traînée
const TRAIL_STEP := 15.0     ## traînée longue : elle va vite
const TRAIL_WIDE := 30.0      ## largeur d'une flamme près de la roche, et à la queue
const TRAIL_THIN := 8.0
const TRAIL_LONG := 46.0      ## longueur d'une flamme, dans le sens de la traînée
const BEAM_HEIGHT := 260.0    ## colonne de lueur au point visé, vue de très loin
const FLASH_SECONDS := 1.6
const WAVE_REACH := 32.0      ## l'onde de poussière s'étend jusque-là
const SCORCH := 1.7           ## le sol brûlé déborde le point d'impact de ce facteur
const STONES := 34
const CRACKS := 11
const ROCK := Color(0.17, 0.11, 0.10)
const EMBER := Color(1.0, 0.45, 0.06)
const HOT := Color(1.0, 0.82, 0.30)
const SOOT := Color(0.09, 0.07, 0.06, 0.88)
const AIM := Color(1.0, 0.18, 0.05, 0.30)

var _data: IslandData
var _client: MatchClient
var _spot := Vector3.INF
var _radius := 1.0
var _ball: Node3D
var _flames: Array[MeshInstance3D] = []
var _aim: MeshInstance3D
var _beam: MeshInstance3D
var _crater: Node3D
var _burst: Node3D
var _light: OmniLight3D
var _since_impact := 0.0
var _left := 0.0             ## secondes de chute affichées : comptées à chaque image
var _heard := 0.0            ## dernier compte reçu du serveur
var _clock := 0.0


func setup(data: IslandData, client: MatchClient) -> void:
	_data = data
	_client = client


## Vrai tant que la roche est dans le ciel (tests et images).
func falling() -> bool:
	return _ball != null


func cratered() -> bool:
	return _crater != null


func _process(delta: float) -> void:
	_clock += delta
	var mark: Dictionary = _client.meteor if _client != null else {}
	if mark.is_empty():
		if _spot != Vector3.INF:
			_reset()
		return
	if _spot != mark.pos:
		_reset()
		_spot = mark.pos
		_radius = mark.radius
	var left: float = mark.left
	if left > 0.0:
		_show_fall(_glide(left, delta) / float(mark.fall), delta)
	elif _crater == null:
		# Vue tomber : éclat et onde ; arrivé après coup : le cratère seul.
		var seen := _ball != null
		_clear_fall()
		_build_crater()
		if seen:
			_build_burst()
	if _burst != null:
		_animate_burst(delta)


## Le serveur ne donne le compte que quelques fois par seconde : entre deux nouvelles, on
## le fait courir à chaque image, et l'écart se rattrape en douceur.
func _glide(left: float, delta: float) -> float:
	if _ball == null or absf(left - _left) > RESYNC:
		_left = left
	else:
		_left -= delta
		if left != _heard:
			_left = lerpf(_left, left, CATCH_UP)
	_heard = left
	_left = maxf(_left, 0.0)
	return _left


func _reset() -> void:
	_clear_fall()
	for node: Node in [_crater, _burst]:
		if node != null:
			node.queue_free()
	_crater = null
	_burst = null
	_spot = Vector3.INF


func _clear_fall() -> void:
	for node: Node in [_ball, _aim, _beam]:
		if node != null:
			node.queue_free()
	_ball = null
	_aim = null
	_beam = null
	_flames.clear()


static func _glowing(color: Color) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.disable_fog = true # elle se voit de toute l'île, brouillard compris
	mat.albedo_color = color
	if color.a < 1.0:
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mat


static func _blob(size: Vector3, color: Color, material: Material) -> MeshInstance3D:
	var mb := MeshBuilder.new()
	mb.blob(Vector3.ZERO, size, color)
	var node := MeshInstance3D.new()
	node.mesh = mb.mesh(material)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node


func _show_fall(share: float, delta: float) -> void:
	if _ball == null:
		_build_fall()
	_ball.position = _spot + COME_FROM * clampf(share, 0.0, 1.0)
	_ball.get_child(0).rotate_y(delta * 1.4)
	_ball.get_child(0).rotate_x(delta * 0.9)
	var back := COME_FROM.normalized()
	for k in _flames.size():
		var flame := _flames[k]
		var far := float(k) / TRAIL
		var wave := Vector3(sin(_clock * 9.0 + k * 1.7), cos(_clock * 7.0 + k * 2.3), sin(_clock * 8.0 + k)) \
				* (0.4 + k * 0.17)
		# Son pied vers la roche, sa pointe vers le ciel d'où elle vient.
		var wide := lerpf(TRAIL_WIDE, TRAIL_THIN, far) * (1.0 + 0.14 * sin(_clock * 13.0 + k))
		var side := back.cross(Vector3.FORWARD).normalized()
		flame.transform = Transform3D(
				Basis(side * wide, back * TRAIL_LONG, side.cross(back) * wide),
				back * (SIZE * 0.2 + k * TRAIL_STEP) + wave)
	# La cible bat de plus en plus vite.
	var mat: StandardMaterial3D = _aim.mesh.surface_get_material(0)
	mat.albedo_color.a = AIM.a * (0.7 + 0.5 * absf(sin(_clock * lerpf(9.0, 3.0, share))))


func _build_fall() -> void:
	_ball = Node3D.new()
	var rock := Node3D.new()
	_ball.add_child(rock)
	var dark := _glowing(Color.WHITE)
	dark.vertex_color_use_as_albedo = true
	rock.add_child(_blob(Vector3.ONE * SIZE, ROCK, dark))
	var glow := _glowing(Color.WHITE)
	glow.vertex_color_use_as_albedo = true
	for k in 9: # des plaies de lave sur la roche
		var dir := Vector3(sin(k * 2.4), cos(k * 1.9), sin(k * 4.1 + 1.0)).normalized()
		var patch := _blob(Vector3.ONE * SIZE * 0.34, EMBER if k % 3 else HOT, glow)
		patch.position = dir * SIZE * 0.78
		rock.add_child(patch)
	_ball.add_child(_blob(Vector3.ONE * SIZE * 2.1, Color.WHITE, _glowing(Color(1.0, 0.45, 0.08, 0.22))))
	for k in TRAIL:
		var far := float(k) / TRAIL
		var flame := MeshInstance3D.new()
		flame.mesh = FlameCard.mesh(FlameCard.paint(HOT.lerp(EMBER, far), EMBER.lerp(Color(0.55, 0.12, 0.05), far),
				{"seed": k * 0.37, "cover": lerpf(1.0, 0.45, far), "smoke": 1.0 if far > 0.4 else 0.0}))
		flame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		flame.extra_cull_margin = TRAIL_LONG
		_flames.append(flame)
		_ball.add_child(flame)
	add_child(_ball)
	_ball.position = _spot + COME_FROM
	_aim = _ground_disk(_radius, _radius, 0.16, _glowing(AIM))
	add_child(_aim)
	var column := CylinderMesh.new()
	column.top_radius = 0.4
	column.bottom_radius = 2.2
	column.height = BEAM_HEIGHT
	column.cap_top = false
	column.cap_bottom = false
	column.material = _glowing(Color(1.0, 0.4, 0.08, 0.13))
	_beam = MeshInstance3D.new()
	_beam.mesh = column
	_beam.position = _spot + Vector3.UP * BEAM_HEIGHT * 0.5
	_beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_beam)


## Un disque qui épouse le sol, au bord irrégulier entre « low » et « high » mètres.
func _ground_disk(low: float, high: float, lift: float, material: Material) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_material(material)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(Vector2(_spot.x, _spot.z)) + int(high * 100.0)
	var segments := 40
	var rings := 8
	var edge: Array[float] = []
	var phase := rng.randf() * TAU
	for k in segments:
		# Des lobes larges et un peu de grain : ni rond net, ni étoile.
		var a := k * TAU / segments
		var wave := 0.5 + 0.3 * sin(a * 3.0 + phase) + 0.2 * sin(a * 5.0 - phase * 2.0)
		edge.append(lerpf(low, high, clampf(wave + rng.randf_range(-0.12, 0.12), 0.0, 1.0)))
	var point := func(k: int, r: int) -> Vector3:
		var p := Vector2.from_angle(k * TAU / segments) * edge[k % segments] * float(r) / rings
		var x := _spot.x + p.x
		var z := _spot.z + p.y
		return Vector3(x, _data.height_at(x, z) + lift, z)
	for k in segments:
		for r in rings:
			for p: Vector3 in [point.call(k, r), point.call(k, r + 1), point.call(k + 1, r + 1),
					point.call(k, r), point.call(k + 1, r + 1), point.call(k + 1, r)]:
				st.add_vertex(p)
	var node := MeshInstance3D.new()
	node.mesh = st.commit()
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node


## Le cratère : terre brûlée aux bords déchiquetés, fêlures qui luisent, éclats de roche et
## fumée. Pas de rond net : ce qui s'éloigne du centre se raréfie.
func _build_crater() -> void:
	_crater = Node3D.new()
	add_child(_crater)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(Vector2(_spot.x, _spot.z))
	var far := _radius * SCORCH
	_crater.add_child(_ground_disk(_radius * 0.8, far, 0.07, _glowing(Color(SOOT, SOOT.a * 0.55))))
	_crater.add_child(_ground_disk(_radius * 0.45, _radius * 0.9, 0.11, _glowing(SOOT)))
	var mb := MeshBuilder.new()
	for k in STONES:
		var p := Vector2.from_angle(rng.randf() * TAU) * lerpf(_radius * 0.55, far * 1.25, pow(rng.randf(), 1.6))
		var size := rng.randf_range(0.18, 0.75) * (1.0 - 0.55 * p.length() / (far * 1.25))
		var x := _spot.x + p.x
		var z := _spot.z + p.y
		mb.blob(Vector3(x, _data.height_at(x, z) + size * 0.3, z),
				Vector3(size, size * rng.randf_range(0.5, 1.1), size), ROCK.lightened(rng.randf() * 0.12))
	var rocks := MeshInstance3D.new()
	rocks.mesh = mb.mesh(LootView.material())
	_crater.add_child(rocks)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_material(_glowing(Color(1.0, 0.42, 0.05)))
	for k in CRACKS:
		var angle := k * TAU / CRACKS + rng.randf_range(-0.25, 0.25)
		var at := Vector2(_spot.x, _spot.z) + Vector2.from_angle(angle) * 1.2
		var width := rng.randf_range(0.14, 0.30)
		var steps := rng.randi_range(3, 6)
		for s in steps:
			var next := at + Vector2.from_angle(angle + rng.randf_range(-0.6, 0.6)) * rng.randf_range(0.7, 1.4)
			var side := (next - at).normalized().orthogonal()
			var a := width * (1.0 - float(s) / steps)
			var b := width * (1.0 - float(s + 1) / steps)
			var corner := func(p: Vector2) -> Vector3:
				return Vector3(p.x, _data.height_at(p.x, p.y) + 0.15, p.y)
			for p: Vector2 in [at + side * a, next + side * b, next - side * b,
					at + side * a, next - side * b, at - side * a]:
				st.add_vertex(corner.call(p))
			at = next
	var cracks := MeshInstance3D.new()
	cracks.mesh = st.commit()
	cracks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_crater.add_child(cracks)
	for k in 3:
		_crater.add_child(_smoke(Vector3(rng.randf_range(-3.0, 3.0), 0.0, rng.randf_range(-3.0, 3.0))))


func _smoke(off: Vector3) -> CPUParticles3D:
	var smoke := CPUParticles3D.new()
	smoke.position = _spot + off
	smoke.amount = 36
	smoke.lifetime = 4.5
	smoke.preprocess = 4.0
	smoke.direction = Vector3.UP
	smoke.spread = 12.0
	smoke.gravity = Vector3(0.25, 0.3, 0.1)
	smoke.initial_velocity_min = 0.7
	smoke.initial_velocity_max = 1.4
	smoke.scale_amount_min = 0.3
	smoke.scale_amount_max = 1.0
	var grow := Curve.new()
	grow.add_point(Vector2(0.0, 0.3))
	grow.add_point(Vector2(0.6, 1.0))
	grow.add_point(Vector2(1.0, 0.1))
	smoke.scale_amount_curve = grow
	smoke.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	smoke.emission_sphere_radius = 0.9
	var mb := MeshBuilder.new()
	mb.blob(Vector3.ZERO, Vector3.ONE * 0.5, Color.WHITE)
	smoke.mesh = mb.mesh(_glowing(Color(0.14, 0.12, 0.12, 0.17)))
	smoke.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return smoke


func _build_burst() -> void:
	_since_impact = 0.0
	_burst = Node3D.new()
	_burst.position = _spot
	add_child(_burst)
	_burst.add_child(_blob(Vector3.ONE, Color.WHITE, _glowing(Color(1.0, 0.78, 0.35, 0.8))))
	var wave := Node3D.new()
	_burst.add_child(wave)
	var dust := _glowing(Color(0.45, 0.37, 0.30, 0.6))
	for k in 44:
		var puff := _blob(Vector3(1.2, 0.8, 1.2) * (1.0 + 0.6 * absf(sin(k * 2.7))), Color.WHITE, dust)
		puff.position = Vector3(cos(k * TAU / 44.0), 0.0, sin(k * TAU / 44.0))
		wave.add_child(puff)
	_light = OmniLight3D.new()
	_light.light_color = Color(1.0, 0.6, 0.25)
	_light.omni_range = 60.0
	_light.position.y = 6.0
	_burst.add_child(_light)


func _animate_burst(delta: float) -> void:
	_since_impact += delta
	var k := _since_impact / FLASH_SECONDS
	if k >= 1.0:
		_burst.queue_free()
		_burst = null
		return
	var out := 1.0 - (1.0 - k) * (1.0 - k)
	var flash: MeshInstance3D = _burst.get_child(0)
	flash.scale = Vector3.ONE * lerpf(2.0, _radius * 1.7, out)
	var flash_mat: StandardMaterial3D = flash.mesh.surface_get_material(0)
	flash_mat.albedo_color.a = 0.8 * maxf(1.0 - k * 2.2, 0.0)
	var wave: Node3D = _burst.get_child(1)
	var reach := lerpf(3.0, WAVE_REACH, out)
	for i in wave.get_child_count():
		var puff: MeshInstance3D = wave.get_child(i)
		var p := Vector2.from_angle(i * TAU / wave.get_child_count()) * reach * (1.0 + 0.3 * sin(i * 4.3))
		puff.position = Vector3(p.x, _data.height_at(_spot.x + p.x, _spot.z + p.y) - _spot.y + 0.8, p.y)
		puff.scale = Vector3.ONE * lerpf(0.8, 2.2, out) * (1.0 - k)
	_light.light_energy = 8.0 * (1.0 - k)
