extends "res://tools/concepts/ia/village/photo.gd"
## Les photos du convoi, de la météorite, de la couronne et du rituel : celles du village (../village/photo.gd), avec en plus :
##   - les pièces d'un modèle gardent la place et le pivot de leur nœud dans le .glb ; « ouvre » les tourne autour de ce pivot, et un
##     nœud peut reprendre la maille d'un autre (les éclats semés autour du cratère) ;
##   - des matières de lumière : une image et la couleur des sommets, ajoutées au fond (« blend » et « glow » ensemble) ;
##   - "decor" et "avec" : « convoi », « couronne », « meteore », « cratere », « rituel », tels que le jeu les montre aujourd'hui ;
##   - "joueurs": [{"x", "y", "z", "cap", "qui", "arme", "armure", "bouclier", "couronne": chemin.json ou "jeu", "taille",
##     "plus": {…} ce que le serveur dirait de plus de lui}] ;
##   - "chute": {"modele": chemin.json ou "", "part": part de la chute qui reste, "feu": [pied, pointe], "tourne": [x, y, z], "sans": [], "fixe": [pièces qui ne
##     tournent pas avec la roche], "flammes": 0 : sans celles du jeu, "halo": 0 : sans sa boule de lueur} : la météorite du jeu en plein ciel, la nôtre à la place de sa roche ;
##   - "jour": force des halos en plein jour (0 : seulement la nuit) ; "ombres": 0, sans ombre portée ; "voir": distance des ombres (m).

const CartView := preload("res://src/view/cart_view.gd")
const CrownView := preload("res://src/view/crown_view.gd")
const RitualView := preload("res://src/view/ritual_view.gd")
const MeteorView := preload("res://src/view/meteor_view.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const FlameCard := preload("res://src/view/flame_card.gd")
const Fighter := preload("res://src/view/fighter_view.gd")
const Body := preload("res://src/view/body_parts.gd")
## Une image et la couleur des sommets, qui s'ajoutent au fond : le matériau « lumière » de n'importe quel moteur.
const LIGHT := """
shader_type spatial;
render_mode unshaded, %s, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
uniform sampler2D image : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float glow = 1.0;
void fragment() {
	vec4 c = texture(image, UV) * COLOR;
	ALBEDO = c.rgb * glow;
	ALPHA = c.a;
}
"""
## Une matière pleine qui luit un peu (or, nacre, lave) : l'éclairage ordinaire, plus son image multipliée par « glow ».
const WARM := """
shader_type spatial;
render_mode %s;
uniform sampler2D image : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D bumps : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float glow = 1.0;
uniform float body = 1.0;
uniform float rough = 0.4;
uniform float spec = 0.5;
uniform float metal = 0.0;
uniform float bump = 0.0;
uniform float rim = 0.0;
uniform float cold = 0.0;
void fragment() {
	vec4 c = texture(image, UV) * COLOR;
	ALBEDO = c.rgb * body;
	float edge = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 2.5);
	EMISSION = c.rgb * (glow + rim * edge);
	METALLIC = metal;
	ROUGHNESS = rough;
	SPECULAR = spec;
	NORMAL_MAP = texture(bumps, UV).xyz;
	NORMAL_MAP_DEPTH = bump;
}
"""


## Une île plate : la météorite ne lit que la hauteur du sol.
class Plat extends "res://src/world/island_data.gd":
	func height_at(_x: float, _z: float) -> float:
		return 0.0

	func surface_at(_x: float, _z: float) -> float:
		return 0.0


func _aim(shot: Dictionary, shown: Array, turned: Basis) -> void:
	if shot.has("chute"):
		shown = [_falling(shot.chute)]
	for p: Dictionary in shot.get("joueurs", []):
		await _player(p)
	if shot.get("jour", 0.0) > 0.0:
		for node in _night:
			node.visible = true
	_sun.shadow_enabled = shot.get("ombres", 1) > 0
	for node in _vp.get_children():                                 # les étincelles : de petits carrés tournés vers la caméra
		if node.has_meta("piece") and node.get_meta("piece") == "etincelle":
			node.basis = turned.scaled(node.basis.get_scale())
	await super._aim(shot, shown, turned)


## « creux » : [r] : un rond dans le pré, au bord irrégulier (un cratère) ; sinon le rectangle de photo.gd.
func _mow(hollow: Array) -> void:
	if hollow.size() != 1:
		super._mow(hollow)
		return
	super._mow([])
	for node in _meadow:
		if not node.has_meta("semis"):
			continue
		var whole: Mesh = node.mesh
		var a := whole.surface_get_arrays(0)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var f: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		var kept := PackedInt32Array()
		for i in range(0, f.size(), 3):
			var p := v[f[i]]
			var w := atan2(p.x, p.z)
			if Vector2(p.x, p.z).length() > float(hollow[0]) * (1.0 + 0.10 * sin(w * 3.0 + 1.0) + 0.08 * sin(w * 7.0) + 0.10 * sin(w * 23.0 + p.x)):
				kept.append_array([f[i], f[i + 1], f[i + 2]])
		a[Mesh.ARRAY_INDEX] = kept
		var mown := ArrayMesh.new()
		mown.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		mown.surface_set_material(0, whole.surface_get_material(0))
		node.mesh = mown
		node.set_meta("creux", hollow)


# --- Nos modèles -------------------------------------------------------------------------------------------------

func _model(path: String, place: Transform3D, without: Array, opened: Dictionary, shadow: bool) -> Array[MeshInstance3D]:
	if not _shared.has(path):
		var card: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
		_plan = card
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		doc.append_from_file(card.glb, state)
		var read := doc.generate_scene(state)
		var parts := []
		for node: MeshInstance3D in read.find_children("*", "MeshInstance3D", true, false):
			var light := true
			for s in node.mesh.get_surface_count():
				var name: String = node.mesh.surface_get_material(s).resource_name
				node.mesh.surface_set_material(s, _matter(name))
				light = light and card.paints.get(name, {}).get("blend", false)
			parts.append([String(node.name), node.mesh, node.transform, light])
		read.free()
		_shared[path] = {"card": card, "parts": parts}
	var card: Dictionary = _shared[path].card
	var out: Array[MeshInstance3D] = []
	var gone: Array[Vector3] = []                                    # des flammes éteintes : leur lueur aussi
	for part: Array in _shared[path].parts:
		var family: String = part[0].get_slice("__", 0)              # « eclat_1__07 » : le septième posé de l'éclat 1
		if part[0] in without or family in without:
			if "__" in part[0] and not family in without:
				gone.append(part[2].origin)
			continue
		var node := MeshInstance3D.new()
		node.mesh = part[1]
		node.set_meta("piece", family)
		var rest: Transform3D = part[2]
		if opened.has(family):
			var o: Array = opened[family]
			rest = Transform3D(Basis.from_euler(Vector3(deg_to_rad(o[3]), deg_to_rad(o[4]), deg_to_rad(o[5]))) * rest.basis, rest.origin + Vector3(o[0], o[1], o[2]))
		node.transform = place * rest
		if part[3]:
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_vp.add_child(node)
		out.append(node)
	if shadow and card.has("ombre") and not _view.has("sans_ombre"):
		_ground_shadow(card.ombre, place)
	_plan = card
	if "cratere" in without:                                         # la météorite dans le ciel : ni les fumées ni les lueurs de son cratère
		_plan = card.duplicate()
		for key: String in ["halos", "lights", "smokes"]:
			_plan[key] = []
	if not gone.is_empty():
		_plan = card.duplicate()
		for key: String in ["halos", "lights"]:
			_plan[key] = card.get(key, []).filter(func(l: Array) -> bool:
				return gone.all(func(p: Vector3) -> bool: return p.distance_to(Vector3(l[0], l[1], l[2])) > 0.55))
	_frame = place
	_lights()
	_frame = Transform3D.IDENTITY
	return out


func _paint(name: String) -> Material:
	var set_up: Dictionary = _plan.paints.get(name, {})
	if set_up.has("glow") and not set_up.get("blend", false) and not set_up.has("cold") and not name in ["verre", "cristal", "lueur", "vitrail", "glace", "givre", "voile"]:
		return _warm(name, set_up)
	if not (set_up.has("glow") and set_up.get("blend", false)):
		return super._paint(name)
	var m := ShaderMaterial.new()
	m.resource_name = name
	var kind: String = "blend_add" if set_up.get("add", true) else "blend_mix"
	if not _shared.has("lumiere:" + kind):
		var shader := Shader.new()
		shader.code = LIGHT % kind
		_shared["lumiere:" + kind] = shader
	m.shader = _shared["lumiere:" + kind]
	m.render_priority = int(set_up.get("rang", 1))
	m.set_shader_parameter("image", _image(name, "a"))
	m.set_meta("glow", set_up.glow)
	m.set_meta("cold", 0.0)
	_airy[name] = true
	return m


func _warm(name: String, set_up: Dictionary) -> Material:
	var m := ShaderMaterial.new()
	m.resource_name = name
	m.shader = Shader.new()
	m.shader.code = WARM % ("cull_disabled" if set_up.get("two", false) else "cull_back")
	m.set_shader_parameter("image", _image(name, "a"))
	var bumps := _image(name, "n", true)
	if bumps != null:
		m.set_shader_parameter("bumps", bumps)
		m.set_shader_parameter("bump", float(set_up.get("bump", 1.0)))
	for key: String in ["rough", "spec", "metal", "rim"]:
		m.set_shader_parameter(key, float(set_up.get(key, {"rough": 0.9, "spec": 0.35, "metal": 0.0, "rim": 0.0}[key])))
	m.set_shader_parameter("body", clampf(1.0 - 0.45 * float(set_up.glow[0]), 0.5, 1.0))
	m.set_meta("glow", set_up.glow)
	m.set_meta("cold", 0.0)
	return m


# --- Les joueurs -----------------------------------------------------------------------------------------------------

func _player(p: Dictionary) -> void:
	var who := Fighter.new()
	_vp.add_child(who)
	var info := {"id": int(p.get("qui", 3)), "kind": "", "pos": Vector3(p.get("x", 0.0), p.get("y", 0.0), p.get("z", 0.0)),
			"heading": deg_to_rad(float(p.get("cap", 0.0))) + PI, "speed": 0.0, "health": 1.0, "armor": int(p.get("armure", 1)),
			"shield": int(p.get("bouclier", 0)), "weapon": p.get("arme", "fists")}
	info.merge(p.get("plus", {}), true)
	if p.get("couronne", "") == "jeu":
		info["crown"] = true
	who.setup(info)
	if p.has("couronne") and p.couronne != "jeu":
		var holder := Node3D.new()
		holder.position = Vector3.UP * CrownView.HEIGHT - Body.NECK
		holder.scale = Vector3.ONE * float(p.get("taille", 1.0))
		who._rig.neck.add_child(holder)
		for node in _model(p.couronne, Transform3D.IDENTITY, [], {}, false):
			node.reparent(holder, false)
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for k in int(p.get("images", 40)):
		who.apply(info)
		await process_frame
	for label: Node in who.find_children("*", "Label3D", true, false):
		label.visible = false
	if p.has("couronne") and p.couronne == "jeu" and who._crown != null:
		who._crown.set_process(false)                               # sa taille selon la distance : celle que dit la photo
		who._crown.scale = Vector3.ONE * float(p.get("taille", 1.0))


# --- Ce que le jeu montre aujourd'hui -------------------------------------------------------------------------------

func _today(key: String, place: Transform3D, tint: float) -> Node3D:
	match key:
		"convoi":
			var cart := CartView.new()
			_vp.add_child(cart)
			cart.setup({"id": 1, "pos": place.origin, "heading": place.basis.get_euler().y})
			for label: Node in cart.find_children("*", "Label3D", true, false):
				label.visible = false
			return cart
		"couronne":
			var crown := CrownView.new()
			crown.set_process(false) # sa taille selon la distance
			crown.transform = place
			_vp.add_child(crown)
			return crown
		"rituel":
			var rite := RitualView.new()
			_vp.add_child(rite)
			rite.set_process(false)
			rite.sync([{"pos": place.origin, "left": 6.0}])
			rite.advance(3.0)
			return rite
		"meteore":
			var ball := _sky_stone(0.0001)
			ball._ball.position = place.origin
			for k in range(1, ball._ball.get_child_count()):       # la roche seule, sans son halo ni ses flammes
				ball._ball.get_child(k).visible = false
			ball._aim.visible = false
			ball._beam.visible = false
			return ball._ball.get_child(0)
		"cratere":
			return _sky_stone(0.0)._crater
	return super._today(key, place, tint)


## La météorite du jeu : « share », la part de sa chute qui reste ; 0 : son cratère.
func _sky_stone(share: float) -> MeteorView:
	var client := MatchClient.new()
	var view := MeteorView.new()
	_vp.add_child(view)
	view.set_process(false)
	view.setup(Plat.new(), client)
	client.meteor = {"pos": Vector3.ZERO, "left": 6.0 * share, "fall": 6.0, "radius": 7.0}
	view._process(0.02)
	return view


func _falling(how: Dictionary) -> Node3D:
	var view := _sky_stone(float(how.get("part", 0.12)))
	var ball: Node3D = view._ball
	var rock: Node3D = ball.get_child(0)
	rock.rotation = Vector3.ZERO
	if how.get("modele", "") != "":
		for old in rock.get_children():
			old.free()
		var t: Array = how.get("tourne", [0, 0, 0])
		rock.rotation = Vector3(deg_to_rad(t[0]), deg_to_rad(t[1]), deg_to_rad(t[2]))
		for node in _model(how.modele, Transform3D.IDENTITY, how.get("sans", []), {}, false):
			node.reparent(ball if node.get_meta("piece") in how.get("fixe", []) else rock, false)
	if how.get("flammes", 1) < 1:
		for k in range(1, ball.get_child_count()):
			if ball.get_child(k) in view._flames or k == 1:
				ball.get_child(k).visible = false
	if how.get("halo", 1) < 1:
		ball.get_child(1).visible = false
	if how.has("feu"):
		var core := Color(how.feu[0][0], how.feu[0][1], how.feu[0][2])
		var tip := Color(how.feu[1][0], how.feu[1][1], how.feu[1][2])
		for k in view._flames.size():
			var far := float(k) / view._flames.size()
			view._flames[k].mesh = FlameCard.mesh(FlameCard.paint(core.lerp(tip, far), tip.lerp(tip.darkened(0.6), far),
					{"seed": k * 0.37, "cover": lerpf(1.0, 0.45, far), "smoke": 0.0}))
		var halo: MeshInstance3D = ball.get_child(1)
		halo.mesh.surface_get_material(0).albedo_color = Color(tip, 0.16)
	return ball
