extends Node3D
## Un lieu au modèle d'un seul tenant, à l'écran : ses pièces (site_model.gd), ses feux, ses fumées, ses vraies
## lumières et les reflets de ses lanternes dans l'eau. Ses halos et ses lueurs au sol sont ceux de
## lights_view.gd (light_plan.gd les y met). Affichage seul : ni collision ni effet sur le jeu.
##
## Interface : setup(name, xf, display), puis update(night, eye) à chaque image. sample() montre un peu de tout
## derrière l'écran de chargement (warmup.gd), pour que rien ne s'arrête au premier regard.

const PropModel := preload("res://src/view/prop_model.gd")
const SiteModel := preload("res://src/view/site_model.gd")
const Settings := preload("res://src/view/site_settings.gd")
const FireShader := preload("res://shaders/site_fire.gdshader")
const SmokeShader := preload("res://shaders/site_smoke.gdshader")
const MirrorShader := preload("res://shaders/site_mirror.gdshader")

var _smokes: Array[ShaderMaterial] = []
var _mirrors: Array[Node3D] = []
var _mirror_paints: Array[ShaderMaterial] = []
var _spots: Array = []            ## les lanternes du modèle : [x, y, z, couleur, portée, force]
var _lamps: Array[OmniLight3D] = []
var _wait := 0.0
var _night := -1.0


## xf : du repère du lieu à l'île. display : un profil de display_settings.gd.
func setup(name_: String, xf: Transform3D, display: Dictionary) -> void:
	name = "Lieu_" + name_
	transform = xf
	SiteModel.build(self, name_)
	var fires := SiteModel.fires(name_)
	for f: Array in fires.flames:
		var paint := _paint(FireShader, f, 2)
		paint.set_shader_parameter("size", float(f[3]))
		paint.set_shader_parameter("cold", float(f[4]) if f.size() > 4 else 0.0)
		_banner(paint, f, float(Settings.FLAME.high) * float(f[3]), Settings.FLAME.reach)
	for k in mini(fires.smokes.size(), display.smoke_max):
		var f: Array = fires.smokes[k]
		var paint := _paint(SmokeShader, f, 1)
		paint.set_shader_parameter("base", float(f[3]))
		paint.set_shader_parameter("high", float(f[4]))
		_banner(paint, f, float(f[4]), display.smoke_range)
		_smokes.append(paint)
	if display.water_detail:
		_build_mirrors(fires.mirrors)
	_spots = fires.lights
	for k in int(display.site_lamps):
		var lamp := OmniLight3D.new()
		lamp.omni_attenuation = Settings.LAMP.fall
		lamp.light_specular = Settings.LAMP.specular
		lamp.visible = false
		add_child(lamp)
		_lamps.append(lamp)


## night : 0 le jour, 1 la nuit (weather.gd) ; eye : la caméra.
func update(night: float, eye: Vector3, delta: float) -> void:
	var lit := smoothstep(Settings.DUSK[0], Settings.DUSK[1], night)
	_wait -= delta
	if _wait <= 0.0:
		_wait = Settings.LAMPS_EVERY
		_choose(lit, global_transform.affine_inverse() * eye)
	if absf(night - _night) < 0.004:
		return
	_night = night
	for paint in _smokes:
		paint.set_shader_parameter("night", night)
	for node in _mirrors:
		node.visible = lit > 0.02
	for paint in _mirror_paints:
		paint.set_shader_parameter("force", lit * float(paint.get_meta("force")))
	for lamp in _lamps:
		lamp.light_energy = lit * float(lamp.get_meta("force", 0.0))


static func sample(parent: Node3D, at: Vector3) -> void:
	var paints: Array[Material] = []
	for shader: Shader in [FireShader, SmokeShader, MirrorShader]:
		paints.append(_paint(shader, [0.0, 0.0, 0.0], 1))
	var pieces := SiteModel.samples() + PropModel.samples()
	for k in paints.size() + pieces.size():
		var node := MeshInstance3D.new()
		var made := k >= paints.size()
		node.mesh = pieces[k - paints.size()].mesh if made else QuadMesh.new()
		node.material_override = pieces[k - paints.size()].paint if made else paints[k]
		parent.add_child(node)
		node.global_position = at + Vector3.RIGHT * (k - 3.0) * 0.4
		var box := node.mesh.get_aabb()
		if made: # une case entière, ramenée à la taille d'une main
			node.scale = Vector3.ONE * 0.2 / maxf(box.size.length(), 0.2)
			node.global_position -= node.basis * box.get_center()


## Les vraies lumières vont aux lanternes les plus proches.
func _choose(lit: float, eye: Vector3) -> void:
	var near: Array[Vector2] = [] # (distance, numéro)
	if lit > 0.02:
		for k in _spots.size():
			var away := eye.distance_to(Vector3(_spots[k][0], _spots[k][1], _spots[k][2]))
			if away < float(Settings.LAMP.reach):
				near.append(Vector2(away, k))
		near.sort()
	for k in _lamps.size():
		_lamps[k].visible = k < near.size()
		if not _lamps[k].visible:
			continue
		var spot: Array = _spots[int(near[k].y)]
		_lamps[k].position = Vector3(spot[0], spot[1], spot[2])
		_lamps[k].light_color = Color(String(spot[3]))
		_lamps[k].omni_range = spot[4]
		_lamps[k].set_meta("force", float(spot[5]) * float(Settings.LAMP.energy))
		_lamps[k].light_energy = lit * float(_lamps[k].get_meta("force"))


func _build_mirrors(list: Array) -> void:
	var strip := PlaneMesh.new()
	strip.size = Vector2.ONE
	strip.subdivide_depth = Settings.MIRROR.steps
	for l: Array in list:
		var paint := _paint(MirrorShader, l, 2) # après l'eau, elle-même transparente
		paint.set_shader_parameter("tone", Color(String(l[3])))
		paint.set_shader_parameter("force", 0.0)
		paint.set_meta("force", float(l[4]))
		var node := _node(strip, paint, l, Settings.MIRROR.reach)
		node.custom_aabb = AABB(Vector3.ONE * -float(Settings.MIRROR.reach), Vector3.ONE * 2.0 * float(Settings.MIRROR.reach))
		_mirrors.append(node)
		_mirror_paints.append(paint)


static func _paint(shader: Shader, at: Array, rank: int) -> ShaderMaterial:
	var paint := ShaderMaterial.new()
	paint.shader = shader
	paint.render_priority = rank
	paint.set_shader_parameter("seed", fposmod(float(at[0]) * 1.7 + float(at[2]) * 2.3, 40.0)) # aucun ne bouge comme son voisin
	return paint


## Pan de feu ou de fumée : son shader le tourne vers la caméra et lui donne sa taille (high au plus).
func _banner(paint: ShaderMaterial, at: Array, high: float, reach: float) -> void:
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	_node(quad, paint, at, reach).custom_aabb = AABB(Vector3(-1, -0.1, -1) * high, Vector3(2, 1.2, 2) * high)


func _node(mesh: Mesh, paint: ShaderMaterial, at: Array, reach: float) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = paint
	node.position = Vector3(at[0], at[1], at[2])
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_end = reach
	add_child(node)
	return node
