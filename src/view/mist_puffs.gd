extends MultiMeshInstance3D
## Bouffées de brume : des taches douces, pâles, qui grossissent et s'effacent. Sert au souffle
## du Dragon de brume (dragon_view.gd) et à la tourmente de son sommet (dragon_site_view.gd).
##
## Interface : setup(réglages), puis « emitting » ; les bouffées déjà parties finissent seules.
## Réglages : amount (bouffées en vie au plus), seconds (vie d'une bouffée), size (m), color,
## speed [min, max] (m/s), spread (écart à la direction, de 0 à 1), direction (dans le repère
## du nœud), grow (taille au départ, part de la taille finale), spin (tour sur place, rad/s),
## et au choix ring {radius, inner, height} : elles naissent dans cet anneau.

const DOT := 64 ## côté de l'image d'une bouffée, en points

## Part des bouffées montrées, selon l'affichage (display_settings.gd, « puff_share »). Moins
## nombreuses, elles sont plus opaques : la brume cache autant et coûte moins à dessiner.
static var share := 1.0
static var _dot: ImageTexture

var emitting := false

var _look := {}
var _puffs: Array[Dictionary] = [] ## {pos, vel, age} dans le monde
var _owed := 0.0
var _rng := RandomNumberGenerator.new() ## affichage seul : rien du jeu n'en dépend


## Une tache ronde aux bords fondus, dessinée une fois.
static func dot() -> ImageTexture:
	if _dot == null:
		var image := Image.create(DOT, DOT, false, Image.FORMAT_RGBA8)
		for y in DOT:
			for x in DOT:
				var d := Vector2(x + 0.5 - DOT * 0.5, y + 0.5 - DOT * 0.5).length() / (DOT * 0.5)
				image.set_pixel(x, y, Color(1, 1, 1, pow(clampf(1.0 - d, 0.0, 1.0), 1.5)))
		_dot = ImageTexture.create_from_image(image)
	return _dot


func setup(look: Dictionary) -> void:
	_look = look.duplicate()
	_look.amount = maxi(ceili(float(look.amount) * share), 1)
	_look.color = Color(look.color, denser(look.color.a, share))
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	mat.billboard_keep_scale = true
	mat.vertex_color_use_as_albedo = true
	mat.albedo_texture = dot()
	mat.disable_fog = true # sinon la brume du lointain la noircit
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	quad.material = mat
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.use_colors = true
	multimesh.mesh = quad
	multimesh.instance_count = _look.amount
	multimesh.visible_instance_count = 0
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	top_level = true # les bouffées restent où elles sont nées
	var reach: float = (float(look.ring.radius) if look.has("ring") else float(look.speed[1]) * float(look.seconds)) \
			+ float(look.size) + float(look.speed[1]) * float(look.seconds)
	custom_aabb = AABB(-Vector3.ONE * reach, Vector3.ONE * reach * 2.0)


## Opacité d'une bouffée quand il n'en reste que cette part, pour un même voile d'ensemble.
static func denser(alpha: float, part: float) -> float:
	return 1.0 - pow(1.0 - alpha, 1.0 / maxf(part, 0.01))


func _process(delta: float) -> void:
	if _look.is_empty():
		return
	var from: Node3D = get_parent()
	global_transform = Transform3D(Basis.IDENTITY, from.global_position)
	var life: float = _look.seconds
	if emitting:
		_owed += delta * float(_look.amount) / life
		while _owed >= 1.0 and _puffs.size() < int(_look.amount):
			_owed -= 1.0
			_puffs.append(_born(from.global_transform))
		_owed = minf(_owed, 1.0)
	var size: float = _look.size
	var color: Color = _look.color
	var grow: float = _look.get("grow", 1.0)
	var k := 0
	for puff: Dictionary in _puffs.duplicate():
		puff.age += delta
		if puff.age >= life:
			_puffs.erase(puff)
			continue
		puff.pos += puff.vel * delta
		var t: float = puff.age / life
		var scale := size * lerpf(grow, 1.0, t)
		multimesh.set_instance_transform(k, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * scale), puff.pos - global_position))
		# Paraît, tient, s'efface.
		multimesh.set_instance_color(k, Color(color, color.a * minf(t / 0.2, 1.0) * (1.0 - t)))
		k += 1
	multimesh.visible_instance_count = k


func _born(from: Transform3D) -> Dictionary:
	var at := Vector3.ZERO
	if _look.has("ring"):
		var ring: Dictionary = _look.ring
		var a := _rng.randf() * TAU
		var r := sqrt(_rng.randf_range(pow(float(ring.inner), 2.0), pow(float(ring.radius), 2.0)))
		at = Vector3(cos(a) * r, _rng.randf() * float(ring.height), sin(a) * r)
	var spread: float = _look.get("spread", 0.2)
	var dir: Vector3 = (_look.get("direction", Vector3.UP) as Vector3) \
			+ Vector3(_rng.randf_range(-spread, spread), _rng.randf_range(-spread, spread), _rng.randf_range(-spread, spread))
	var vel := from.basis.orthonormalized() * dir.normalized() * _rng.randf_range(_look.speed[0], _look.speed[1])
	if _look.has("spin"): # tourne autour de l'axe du nœud
		vel += Vector3(-at.z, 0, at.x) * float(_look.spin)
	return {"pos": from * at, "vel": vel, "age": 0.0}
