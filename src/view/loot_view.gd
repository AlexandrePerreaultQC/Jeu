extends Node3D
## Un objet au sol : forme selon le type, halo selon la valeur.
## Fournit aussi les maillages d'armes, partagés avec les combattants.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const Rules := preload("res://src/game/rules.gd")

const SEE := 130.0 ## au-delà, l'objet n'est plus dessiné

const WOOD := Color(0.47, 0.30, 0.16)
const LEATHER := Color(0.30, 0.19, 0.11)
const IRON := Color(0.55, 0.57, 0.62)
const STEEL := Color(0.84, 0.87, 0.92)
const GOLD := Color(0.95, 0.74, 0.22)
const WHITE := Color(0.95, 0.94, 0.88)
const RED := Color(0.82, 0.14, 0.12)

## Couleur du halo par valeur : commun, correct, bon, rare.
const TIERS: Array[Color] = [Color(0.85, 0.87, 0.85), Color(0.35, 0.90, 0.35),
		Color(0.30, 0.62, 1.0), Color(1.0, 0.72, 0.15)]
const BootsView := preload("res://src/view/boots_view.gd")
const ARMOR_COLORS: Array[Color] = [Color(0.55, 0.38, 0.22), Color(0.58, 0.61, 0.66), Color(0.90, 0.80, 0.45)]

static var _cache := {}

var kind := ""
var item := ""
var amount := 0
var _model: Node3D
var _phase := 0.0


func setup(info: Dictionary) -> void:
	kind = info.get("kind", "weapon")
	item = info.get("item", "")
	amount = info.get("amount", 0)
	position = info.get("pos", Vector3.ZERO)
	_phase = float(info.get("id", 0)) * 1.7
	var halo := _instance(_halo_mesh(tier()))
	halo.position.y = 0.06
	add_child(halo)
	_model = Node3D.new()
	_model.position.y = 0.75
	add_child(_model)
	var body: MeshInstance3D
	match kind:
		"weapon":
			body = _instance(weapon_mesh(item))
			# Debout et un peu penchée : la silhouette se lit de loin.
			body.rotation.x = PI * 0.5 - 0.35
			body.position.y = -0.3 if item != "spear" else -0.1
			if item == "bow":
				body.rotation = Vector3(PI * 0.5, 0, 0)
				body.position.y = 0.0
			elif item == "crossbow":
				body.rotation = Vector3(-PI * 0.6, 0, 0)
				body.position.y = -0.2
			body.scale = Vector3.ONE * 1.15
		"armor":
			body = _instance(armor_mesh(amount))
		"boots":
			body = _instance(boots_mesh(amount))
			body.scale = Vector3.ONE * 1.6
		"bandage":
			body = _instance(_bandage_mesh())
		"food":
			body = _instance(_food_mesh())
			body.scale = Vector3.ONE * (1.0 if amount < 2 else 1.2)
		"potion":
			body = _instance(_potion_mesh())
		"soul":
			body = _instance(_soul_mesh())
		"shield":
			body = _instance(shield_mesh(amount))
			body.scale = Vector3.ONE * 1.1
		_:
			body = _instance(_arrows_mesh())
	_model.add_child(body)


## Valeur de l'objet, 0 à 3.
func tier() -> int:
	match kind:
		"weapon":
			return Rules.WEAPONS.get(item, {}).get("tier", 0)
		"armor", "boots":
			return clampi(amount, 1, 3)
		"bandage":
			return 1
		"potion", "soul":
			return 2
		"shield":
			return clampi(amount, 1, 3)
	return 0


func _process(delta: float) -> void:
	if _model == null:
		return
	_phase += delta
	_model.rotation.y = _phase * 1.2
	_model.position.y = 0.75 + sin(_phase * 2.0) * 0.08


static func _instance(mesh: ArrayMesh) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.visibility_range_end = SEE
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node


## Matière facettée commune (couleurs par sommet).
static func material() -> StandardMaterial3D:
	if not _cache.has("mat"):
		var m := StandardMaterial3D.new()
		m.vertex_color_use_as_albedo = true
		m.vertex_color_is_srgb = true
		m.roughness = 0.9
		m.metallic_specular = 0.1
		_cache["mat"] = m
	return _cache["mat"]


static func _halo_mesh(value: int) -> ArrayMesh:
	var key := "halo%d" % value
	if _cache.has(key):
		return _cache[key]
	var mb := MeshBuilder.new()
	var n := 8
	for k in n:
		var a := Vector3(cos(k * TAU / n), 0, -sin(k * TAU / n))
		var b := Vector3(cos((k + 1) * TAU / n), 0, -sin((k + 1) * TAU / n))
		mb.quad(a * 0.45, a * 0.65, b * 0.65, b * 0.45, TIERS[value])
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.vertex_color_use_as_albedo = true
	mat.vertex_color_is_srgb = true
	_cache[key] = mb.mesh(mat)
	return _cache[key]


## Arme tenue en main : poignée à l'origine, pointée vers -Z.
## Arc : branches le long de Z, poignée à l'origine, corde vers +Y. Arbalète : fût le long
## de -Y. Hache : tranchant vers -Y (devant quand le manche est dressé).
## pull : de combien la corde d'un arc est tirée (m), arrondi à 4 cm.
static func weapon_mesh(weapon: String, pull := 0.0) -> ArrayMesh:
	pull = snappedf(pull, 0.04) if weapon == "bow" else 0.0
	var key := "w_" + weapon + ("" if pull == 0.0 else str(pull))
	if _cache.has(key):
		return _cache[key]
	var mb := MeshBuilder.new()
	var id := Transform3D.IDENTITY
	match weapon:
		"dagger":
			mb.box(id, Vector3(-0.035, -0.035, -0.08), Vector3(0.035, 0.035, 0.14), LEATHER)
			mb.box(id, Vector3(-0.12, -0.04, -0.12), Vector3(0.12, 0.04, -0.07), GOLD)
			_blade(mb, -0.12, -0.55, 0.065, STEEL)
		"sword":
			mb.box(id, Vector3(-0.04, -0.04, -0.08), Vector3(0.04, 0.04, 0.2), LEATHER)
			mb.box(id, Vector3(-0.07, -0.07, 0.2), Vector3(0.07, 0.07, 0.3), GOLD)
			mb.box(id, Vector3(-0.22, -0.045, -0.14), Vector3(0.22, 0.045, -0.07), GOLD)
			_blade(mb, -0.14, -1.15, 0.085, STEEL)
		"lordblade": # large lame sombre, longue garde dorée et pierre rouge
			mb.box(id, Vector3(-0.045, -0.045, -0.08), Vector3(0.045, 0.045, 0.3), LEATHER)
			mb.box(id, Vector3(-0.09, -0.09, 0.3), Vector3(0.09, 0.09, 0.44), GOLD)
			mb.box(id, Vector3(-0.34, -0.055, -0.17), Vector3(0.34, 0.055, -0.07), GOLD)
			mb.box(id, Vector3(-0.05, -0.075, -0.16), Vector3(0.05, 0.075, -0.08), RED)
			_blade(mb, -0.17, -1.55, 0.14, STEEL.darkened(0.25))
			mb.box(id, Vector3(-0.025, -0.05, -1.25), Vector3(0.025, 0.05, -0.22), RED)
		"troll_club": # tronc noueux hérissé de fer
			mb.box(id, Vector3(-0.05, -0.05, -0.55), Vector3(0.05, 0.05, 0.25), LEATHER)
			mb.box(id, Vector3(-0.13, -0.13, -1.25), Vector3(0.13, 0.13, -0.5), WOOD)
			mb.box(id, Vector3(-0.17, -0.17, -1.5), Vector3(0.17, 0.17, -1.15), WOOD.darkened(0.2))
			for z: float in [-1.4, -1.15, -0.85]:
				mb.box(id, Vector3(-0.26, -0.035, z), Vector3(0.26, 0.035, z + 0.07), IRON)
				mb.box(id, Vector3(-0.035, -0.26, z - 0.1), Vector3(0.035, 0.26, z - 0.03), IRON)
		"leech_blade": # lame courbe violette, veines rouges
			mb.box(id, Vector3(-0.035, -0.035, -0.08), Vector3(0.035, 0.035, 0.2), Color(0.12, 0.08, 0.14))
			mb.box(id, Vector3(-0.15, -0.04, -0.13), Vector3(0.15, 0.04, -0.07), Color(0.20, 0.10, 0.26))
			mb.box(id, Vector3(-0.06, -0.06, 0.2), Vector3(0.06, 0.06, 0.3), RED)
			_blade(mb, -0.13, -1.0, 0.09, Color(0.62, 0.30, 0.82))
			mb.box(id, Vector3(-0.015, -0.035, -0.8), Vector3(0.015, 0.035, -0.18), RED)
		"lute": # tenu par le manche : chevillier renversé, caisse en poire, table côté +Y
			var pale := Color(0.86, 0.62, 0.30)
			var dark := Color(0.34, 0.18, 0.08)
			# Chevillier cassé vers l'arrière et ses chevilles.
			mb.hexa(id, [Vector3(-0.04, -0.03, 0.06), Vector3(0.04, -0.03, 0.06), Vector3(0.04, 0.02, 0.06), Vector3(-0.04, 0.02, 0.06)],
					[Vector3(-0.03, -0.22, 0.2), Vector3(0.03, -0.22, 0.2), Vector3(0.03, -0.18, 0.22), Vector3(-0.03, -0.18, 0.22)], dark)
			for k in 3:
				mb.box(id, Vector3(-0.09, -0.07 - 0.05 * k, 0.09 + 0.035 * k), Vector3(0.09, -0.045 - 0.05 * k, 0.115 + 0.035 * k), pale)
			mb.box(id, Vector3(-0.045, -0.025, -0.45), Vector3(0.045, 0.025, 0.07), dark) # manche
			# La caisse : tranches successives, fond bombé, table claire et rosace.
			var rings := [[-0.42, 0.06, 0.05], [-0.52, 0.14, 0.09], [-0.66, 0.215, 0.14],
					[-0.82, 0.21, 0.135], [-0.95, 0.13, 0.08], [-1.0, 0.05, 0.03]]
			for k in rings.size() - 1:
				var a: Array = rings[k]
				var b: Array = rings[k + 1]
				var near := [Vector3(-a[1] * 0.55, -a[2], a[0]), Vector3(a[1] * 0.55, -a[2], a[0]),
						Vector3(a[1], 0.02, a[0]), Vector3(-a[1], 0.02, a[0])]
				var far := [Vector3(-b[1] * 0.55, -b[2], b[0]), Vector3(b[1] * 0.55, -b[2], b[0]),
						Vector3(b[1], 0.02, b[0]), Vector3(-b[1], 0.02, b[0])]
				mb.hexa(id, near, far, WOOD if k % 2 == 0 else WOOD.darkened(0.15))
				mb.quad(Vector3(-a[1], 0.022, a[0]), Vector3(a[1], 0.022, a[0]), Vector3(b[1], 0.022, b[0]),
						Vector3(-b[1], 0.022, b[0]), pale)
				mb.quad(Vector3(-b[1], 0.022, b[0]), Vector3(b[1], 0.022, b[0]), Vector3(a[1], 0.022, a[0]),
						Vector3(-a[1], 0.022, a[0]), pale)
			mb.cone(id, Vector3(0, 0.02, -0.66), 0.065, 0.065, 0.006, 10, dark) # rosace
			mb.box(id, Vector3(-0.08, 0.022, -0.86), Vector3(0.08, 0.04, -0.83), dark) # chevalet
			for x: float in [-0.022, 0.0, 0.022]: # cordes
				mb.box(id, Vector3(x - 0.003, 0.04, -0.85), Vector3(x + 0.003, 0.046, 0.05), WHITE)
		"axe":
			mb.box(id, Vector3(-0.04, -0.04, -0.85), Vector3(0.04, 0.04, 0.2), WOOD)
			# Fer : large tranchant d'un seul côté.
			# Demi-tour autour du manche : le fer est dessiné vers +Y puis retourné.
			var flip := Transform3D(Basis(Vector3.BACK, PI), Vector3.ZERO)
			mb.hexa(flip, [Vector3(-0.04, 0.0, -0.82), Vector3(0.04, 0.0, -0.82), Vector3(0.04, 0.0, -0.62), Vector3(-0.04, 0.0, -0.62)],
					[Vector3(-0.012, 0.36, -0.95), Vector3(0.012, 0.36, -0.95), Vector3(0.012, 0.36, -0.52), Vector3(-0.012, 0.36, -0.52)], STEEL)
			mb.box(flip, Vector3(-0.055, -0.13, -0.81), Vector3(0.055, 0.04, -0.63), IRON)
		"mace": # manche, collier de fer et tête à quatre ailettes
			mb.box(id, Vector3(-0.035, -0.035, -0.7), Vector3(0.035, 0.035, 0.18), WOOD)
			mb.box(id, Vector3(-0.055, -0.055, -0.72), Vector3(0.055, 0.055, -0.66), IRON)
			mb.box(id, Vector3(-0.09, -0.09, -0.94), Vector3(0.09, 0.09, -0.72), IRON)
			mb.box(id, Vector3(-0.19, -0.025, -0.91), Vector3(0.19, 0.025, -0.75), STEEL)
			mb.box(id, Vector3(-0.025, -0.19, -0.91), Vector3(0.025, 0.19, -0.75), STEEL)
			mb.box(id, Vector3(-0.025, -0.025, -1.04), Vector3(0.025, 0.025, -0.94), STEEL)
		"spear":
			mb.box(id, Vector3(-0.03, -0.03, -1.5), Vector3(0.03, 0.03, 0.8), WOOD)
			mb.box(id, Vector3(-0.05, -0.05, -1.55), Vector3(0.05, 0.05, -1.42), RED)
			_blade(mb, -1.55, -2.0, 0.09, STEEL)
		"bow":
			var pts := [Vector3(0, 0.30, -0.75), Vector3(0, 0.08, -0.45), Vector3(0, 0.0, 0),
					Vector3(0, 0.08, 0.45), Vector3(0, 0.30, 0.75)]
			for k in 4:
				_bar(mb, pts[k], pts[k + 1], 0.035, WOOD)
			_bar(mb, pts[0], Vector3(0, 0.30 + pull, 0), 0.008, WHITE)
			_bar(mb, Vector3(0, 0.30 + pull, 0), pts[4], 0.008, WHITE)
			mb.box(id, Vector3(-0.045, -0.045, -0.09), Vector3(0.045, 0.045, 0.09), LEATHER)
		"crossbow":
			mb.box(id, Vector3(-0.055, -0.62, -0.08), Vector3(0.055, 0.14, 0.04), WOOD)
			_bar(mb, Vector3(-0.42, -0.42, -0.03), Vector3(0, -0.6, -0.03), 0.038, IRON)
			_bar(mb, Vector3(0.42, -0.42, -0.03), Vector3(0, -0.6, -0.03), 0.038, IRON)
			_bar(mb, Vector3(-0.42, -0.42, -0.03), Vector3(0, -0.2, -0.09), 0.008, WHITE)
			_bar(mb, Vector3(0.42, -0.42, -0.03), Vector3(0, -0.2, -0.09), 0.008, WHITE)
			mb.box(id, Vector3(-0.015, -0.7, -0.115), Vector3(0.015, -0.18, -0.085), STEEL)
		_:
			return null
	_cache[key] = mb.mesh(material())
	return _cache[key]


## Poing fermé autour d'une poignée placée à l'origine, le long de Z : paume, quatre
## doigts repliés et pouce. Se pose dans le repère de l'arme.
static func fist_mesh(skin: Color) -> ArrayMesh:
	var key := "fist" + skin.to_html()
	if _cache.has(key):
		return _cache[key]
	var mb := MeshBuilder.new()
	var id := Transform3D.IDENTITY
	mb.box(id, Vector3(-0.088, -0.075, -0.062), Vector3(0.04, 0.075, 0.072), skin)
	for k in 4:
		var z := -0.062 + k * 0.034
		var shade := skin.darkened(0.06 if k % 2 == 0 else 0.18)
		mb.box(id, Vector3(0.02, -0.082, z), Vector3(0.09, 0.06, z + 0.031), shade)
		mb.box(id, Vector3(-0.04, 0.045, z), Vector3(0.06, 0.088, z + 0.031), shade)
	mb.box(id, Vector3(-0.095, 0.035, -0.082), Vector3(0.015, 0.098, -0.035), skin.darkened(0.1)) # pouce
	_cache[key] = mb.mesh(material())
	return _cache[key]


## Flèche ou carreau, pointe vers -Z, centre à l'origine.
static func arrow_mesh(weapon: String) -> ArrayMesh:
	var bolt := weapon == "crossbow"
	var key := "bolt" if bolt else "arrow"
	if _cache.has(key):
		return _cache[key]
	var mb := MeshBuilder.new()
	var half := 0.28 if bolt else 0.45
	_arrow(mb, Transform3D.IDENTITY, half, 0.028 if bolt else 0.018, IRON if bolt else WOOD)
	_cache[key] = mb.mesh(material())
	return _cache[key]


static func _arrow(mb: MeshBuilder, xf: Transform3D, half: float, thick: float, shaft: Color) -> void:
	mb.box(xf, Vector3(-thick, -thick, -half), Vector3(thick, thick, half), shaft)
	mb.box(xf, Vector3(-0.05, -0.05, -half - 0.12), Vector3(0.05, 0.05, -half), STEEL)
	mb.box(xf, Vector3(-0.07, -0.008, half - 0.16), Vector3(0.07, 0.008, half), WHITE)
	mb.box(xf, Vector3(-0.008, -0.07, half - 0.16), Vector3(0.008, 0.07, half), RED)


## Lame plate à pointe, entre la garde (z0) et la pointe (z1 < z0).
static func _blade(mb: MeshBuilder, z0: float, z1: float, w: float, color: Color) -> void:
	var shoulder := z1 + (z0 - z1) * 0.2
	mb.box(Transform3D.IDENTITY, Vector3(-w, -0.018, shoulder), Vector3(w, 0.018, z0), color)
	mb.hexa(Transform3D.IDENTITY,
			[Vector3(-0.005, -0.006, z1), Vector3(0.005, -0.006, z1), Vector3(w, -0.018, shoulder), Vector3(-w, -0.018, shoulder)],
			[Vector3(-0.005, 0.006, z1), Vector3(0.005, 0.006, z1), Vector3(w, 0.018, shoulder), Vector3(-w, 0.018, shoulder)], color)


## Barre carrée entre deux points.
static func _bar(mb: MeshBuilder, a: Vector3, b: Vector3, r: float, color: Color) -> void:
	var dir := (b - a).normalized()
	var up := Vector3.UP if absf(dir.y) < 0.9 else Vector3.RIGHT
	var xf := Transform3D(Basis.looking_at(dir, up), (a + b) * 0.5)
	var half := a.distance_to(b) * 0.5
	mb.box(xf, Vector3(-r, -r, -half), Vector3(r, r, half), color)


## La paire posée au sol, centrée.
static func boots_mesh(level: int) -> ArrayMesh:
	var lv := clampi(level, 1, 3)
	var key := "boots%d" % lv
	if not _cache.has(key):
		var mb := MeshBuilder.new()
		for side: float in [-1.0, 1.0]:
			BootsView.add(mb, Transform3D(Basis.IDENTITY, Vector3(side * 0.15, 0.28, 0.04)), lv)
		_cache[key] = mb.mesh(material())
	return _cache[key]


static func armor_mesh(level: int) -> ArrayMesh:
	var lv := clampi(level, 1, 3)
	var key := "armor%d" % lv
	if _cache.has(key):
		return _cache[key]
	var mb := MeshBuilder.new()
	var id := Transform3D.IDENTITY
	var c: Color = ARMOR_COLORS[lv - 1]
	mb.hexa(id, [Vector3(-0.22, -0.32, -0.14), Vector3(0.22, -0.32, -0.14), Vector3(0.22, -0.32, 0.14), Vector3(-0.22, -0.32, 0.14)],
			[Vector3(-0.32, 0.22, -0.17), Vector3(0.32, 0.22, -0.17), Vector3(0.32, 0.22, 0.17), Vector3(-0.32, 0.22, 0.17)], c)
	for side: float in [-1.0, 1.0]:
		mb.box(id, Vector3(side * 0.34 - 0.13, 0.14, -0.19), Vector3(side * 0.34 + 0.13, 0.34, 0.19), c.darkened(0.2))
	mb.box(id, Vector3(-0.24, -0.36, -0.16), Vector3(0.24, -0.27, 0.16), LEATHER)
	# Un chevron par niveau.
	for k in lv:
		mb.box(id, Vector3(-0.13, -0.16 + k * 0.12, -0.19), Vector3(0.13, -0.1 + k * 0.12, 0.19), c.darkened(0.45))
	_cache[key] = mb.mesh(material())
	return _cache[key]


## Bouclier debout, face vers -Z, centré à l'origine. 1 : rond de bois ; 2 : écu de fer.
static func shield_mesh(level: int) -> ArrayMesh:
	var lv := clampi(level, 1, 3)
	var key := "shield%d" % lv
	if _cache.has(key):
		return _cache[key]
	var mb := MeshBuilder.new()
	var outline: Array[Vector2] = []
	if lv == 1:
		for k in 8:
			var a := (k + 0.5) * TAU / 8.0
			outline.append(Vector2(cos(a), sin(a)) * 0.33)
		_plate(mb, outline, 1.0, -0.02, 0.035, WOOD.darkened(0.35))
		_plate(mb, outline, 0.82, -0.045, -0.02, WOOD.lightened(0.12))
		# Joints des planches et umbo de fer.
		for x: float in [-0.1, 0.1]:
			mb.box(Transform3D.IDENTITY, Vector3(x - 0.009, -0.25, -0.052), Vector3(x + 0.009, 0.25, -0.045), LEATHER)
		mb.box(Transform3D.IDENTITY, Vector3(-0.08, -0.08, -0.09), Vector3(0.08, 0.08, -0.045), IRON)
	else:
		outline = [Vector2(-0.32, 0.36), Vector2(-0.33, 0.02), Vector2(-0.2, -0.27), Vector2(0, -0.45),
				Vector2(0.2, -0.27), Vector2(0.33, 0.02), Vector2(0.32, 0.36)]
		var cursed := lv == 3 # l'écu du chevalier maudit : noir à croix violette
		var emblem := Color(0.70, 0.35, 0.95) if cursed else GOLD
		_plate(mb, outline, 1.12 if cursed else 1.0, -0.02, 0.035, Color(0.10, 0.09, 0.13) if cursed else STEEL)
		_plate(mb, outline, 0.82, -0.045, -0.02, Color(0.18, 0.16, 0.22) if cursed else IRON.darkened(0.12))
		mb.box(Transform3D.IDENTITY, Vector3(-0.045, -0.3, -0.065), Vector3(0.045, 0.27, -0.045), emblem)
		mb.box(Transform3D.IDENTITY, Vector3(-0.22, 0.05, -0.067), Vector3(0.22, 0.14, -0.045), emblem)
	_cache[key] = mb.mesh(material())
	return _cache[key]


## Plaque convexe : contour mis à l'échelle, extrudé entre les profondeurs z0 (devant) et z1.
static func _plate(mb: MeshBuilder, outline: Array[Vector2], k: float, z0: float, z1: float,
		color: Color) -> void:
	var n := outline.size()
	for i in n:
		var a := outline[i] * k
		var b := outline[(i + 1) % n] * k
		mb.tri(Vector3(0, 0, z0), Vector3(b.x, b.y, z0), Vector3(a.x, a.y, z0), color)
		mb.tri(Vector3(0, 0, z1), Vector3(a.x, a.y, z1), Vector3(b.x, b.y, z1), color)
		mb.quad(Vector3(a.x, a.y, z0), Vector3(b.x, b.y, z0), Vector3(b.x, b.y, z1), Vector3(a.x, a.y, z1),
				color.darkened(0.2))


static func _bandage_mesh() -> ArrayMesh:
	if _cache.has("bandage"):
		return _cache["bandage"]
	var mb := MeshBuilder.new()
	var id := Transform3D.IDENTITY
	mb.box(id, Vector3(-0.3, -0.22, -0.17), Vector3(0.3, 0.22, 0.17), WHITE)
	for z: float in [-0.18, 0.18]:
		mb.box(id, Vector3(-0.05, -0.15, z - 0.01), Vector3(0.05, 0.15, z + 0.01), RED)
		mb.box(id, Vector3(-0.15, -0.05, z - 0.012), Vector3(0.15, 0.05, z + 0.012), RED)
	_cache["bandage"] = mb.mesh(material())
	return _cache["bandage"]


## Un cuissot et son os.
static func _food_mesh() -> ArrayMesh:
	if _cache.has("food"):
		return _cache["food"]
	var mb := MeshBuilder.new()
	mb.blob(Vector3(0, 0.08, 0), Vector3(0.19, 0.22, 0.17), Color(0.66, 0.27, 0.18), 0.06, 3)
	mb.box(Transform3D.IDENTITY, Vector3(-0.03, -0.34, -0.03), Vector3(0.03, -0.08, 0.03), WHITE)
	for side: float in [-1.0, 1.0]:
		mb.blob(Vector3(side * 0.04, -0.35, 0), Vector3(0.05, 0.05, 0.05), WHITE)
	_cache["food"] = mb.mesh(material())
	return _cache["food"]


## Une fiole ronde et son bouchon.
static func _potion_mesh() -> ArrayMesh:
	if _cache.has("potion"):
		return _cache["potion"]
	var mb := MeshBuilder.new()
	var id := Transform3D.IDENTITY
	var liquid := Color(0.85, 0.12, 0.35)
	mb.box(id, Vector3(-0.2, -0.28, -0.14), Vector3(0.2, 0.06, 0.14), liquid)
	mb.box(id, Vector3(-0.14, -0.32, -0.1), Vector3(0.14, 0.12, 0.1), liquid)
	mb.box(id, Vector3(-0.07, 0.12, -0.06), Vector3(0.07, 0.28, 0.06), Color(0.7, 0.85, 0.9))
	mb.box(id, Vector3(-0.09, 0.28, -0.08), Vector3(0.09, 0.37, 0.08), WOOD)
	_cache["potion"] = mb.mesh(material())
	return _cache["potion"]


## Une petite flamme d'âme, blanche, qui luit même la nuit.
static func _soul_mesh() -> ArrayMesh:
	if _cache.has("soul"):
		return _cache["soul"]
	var mb := MeshBuilder.new()
	mb.blob(Vector3.ZERO, Vector3(0.2, 0.2, 0.2), Color(0.95, 0.98, 1.0))
	mb.cone(Transform3D.IDENTITY, Vector3(0, 0.12, 0), 0.14, 0.0, 0.34, 6, Color(0.70, 0.88, 1.0))
	var glow := StandardMaterial3D.new()
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	glow.vertex_color_use_as_albedo = true
	_cache["soul"] = mb.mesh(glow)
	return _cache["soul"]


static func _arrows_mesh() -> ArrayMesh:
	if _cache.has("arrows"):
		return _cache["arrows"]
	var mb := MeshBuilder.new()
	var upright := Basis(Vector3.RIGHT, PI * 0.5)
	for k in 5:
		var off := Vector3((k - 2) * 0.09, 0.0, 0.06 if k % 2 == 0 else -0.06)
		_arrow(mb, Transform3D(upright, off), 0.4, 0.018, WOOD)
	mb.box(Transform3D.IDENTITY, Vector3(-0.23, -0.07, -0.11), Vector3(0.23, 0.07, 0.11), LEATHER)
	_cache["arrows"] = mb.mesh(material())
	return _cache["arrows"]
