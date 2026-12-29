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
const WHITE := Color(0.95, 0.94, 0.88)
const RED := Color(0.82, 0.14, 0.12)

## Couleur du halo par valeur : commun, correct, bon, rare.
const TIERS: Array[Color] = [Color(0.85, 0.87, 0.85), Color(0.35, 0.90, 0.35),
		Color(0.30, 0.62, 1.0), Color(1.0, 0.72, 0.15)]
const Body := preload("res://src/view/body_parts.gd")
const ARMOR_COLORS: Array[Color] = [Color(0.55, 0.38, 0.22), Color(0.58, 0.61, 0.66), Color(0.90, 0.80, 0.45)]

## Arme du jeu -> pièce, de tools/concepts/ia/armes/integrer.py ou des boss (tools/concepts/ia/).
const WEAPONS := {"dagger": "dague", "sword": "epee", "lordblade": "epee_seigneur", "troll_club": "massue_mousse",
		"wreck_club": "massue_epaves", "bell_club": "massue_clochers",
		"leech_blade": "reliques_sangsue", "frost_blade": "reliques_givre", "lute": "luth", "axe": "hache", "mace": "masse", "spear": "lance",
		"warhammer": "marteau", "halberd": "hallebarde", "cutlass": "sabre", "spyglass": "longue_vue",
		"bow": "arc", "crossbow": "arbalete",
		# Butin des boss : l'arme qu'ils portaient, ou la leur taillée pour une main d'homme.
		"menhir_hammer": "butin_marteau", "thorn_sword": "epee_ronces", "ninth_blade": "epee_neuvieme",
		"obsidian_axe": "butin_hache", "aurora_spear": "butin_lance"}
## Une arme plus petite que sa pièce : la massue du troll, à la taille d'un homme.
const SIZES := {"troll_club": 0.93}
## Une arme qui a plusieurs allures : chaque île a la sienne (island), la même du début à la fin de la partie.
const LOOKS := {"lute": ["luth", "luth_bourgs"]}
const ARROWS := {"bow": "fleche", "crossbow": "carreau"} ## ce que tire une arme ; pointe vers -Z, milieu à l'origine
## Petit butin : sa pièce, centrée à l'origine, et sa taille ; « more » : quand il y en a deux ou plus.
const SMALL := {"bandage": {"piece": "bandage", "size": 1.0}, "food": {"piece": "nourriture", "size": 1.0, "more": 1.2},
		"potion": {"piece": "potion", "size": 1.0}, "soul": {"piece": "ame", "size": 1.25}}
## Boucliers par niveau : rond de bois, rond de fer, écu du chevalier maudit, pavois de la colline.
const SHIELDS: Array[String] = ["bouclier_1", "bouclier_2", "reliques_ecu", "butin_pavois"]
const SHIELD_RELIEF := -0.06 ## une pièce qui avance au-delà est un ornement (bosse, croix)
const BOW_TIP := Vector3(0, 0.30, 0.75) ## bout de l'arc, où s'attache la corde
## Une arme au sol, debout : sa poignée à cette hauteur (m, sous le milieu de l'objet), ou plus
## haut si elle est longue, pour que son talon ne s'enterre pas de plus que « heel ».
const STANDING := {"grip": -0.3, "heel": 0.96, "size": 1.15}

static var _cache := {}
static var island := 0 ## numéro de l'île où l'on joue (match_view.gd)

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
	var body: Node3D
	match kind:
		"weapon":
			var mesh := weapon_mesh(item)
			body = _instance(mesh)
			# Debout et un peu penchée : la silhouette se lit de loin.
			body.rotation.x = PI * 0.5 - 0.35
			body.position.y = maxf(STANDING.grip, mesh.get_aabb().end.z * STANDING.size - STANDING.heel)
			if item == "bow":
				body.rotation = Vector3(PI * 0.5, 0, 0)
				body.position.y = 0.0
			elif item == "crossbow":
				body.rotation = Vector3(-PI * 0.6, 0, 0)
				body.position.y = -0.2
			body.scale = Vector3.ONE * STANDING.size
		"armor":
			body = Node3D.new()
			for part: String in ["torso", "waist"]:
				if Body.armor(part, amount) != null:
					var plate := _instance(Body.armor(part, amount))
					plate.material_override = Body.paint({}, "uni", true)
					body.add_child(plate)
			body.position.y = -1.15 # la pièce est à hauteur d'épaules
		"boots":
			body = Node3D.new()
			for side: float in [-1.0, 1.0]:
				for foot: bool in [false, true]:
					var boot := _instance(Body.boot(amount, foot))
					boot.material_override = Body.paint({}, "uni", true)
					boot.position = Vector3(side * 0.15, 0.28, 0.04)
					body.add_child(boot)
			body.scale = Vector3.ONE * 1.6
		"bandage", "food", "potion", "soul":
			var look: Dictionary = SMALL[kind]
			body = _instance(painted(look.piece))
			body.scale = Vector3.ONE * float(look.get("more", look.size) if amount > 1 else look.size)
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
## pull : de combien la corde d'un arc est tirée (m), arrondi à 4 cm. own : la pièce d'une arme
## à soi (folk_looks.gd), qui a la forme et les cotes de celle du jeu  ;
## bowstring : la couleur de sa corde.
static func weapon_mesh(weapon: String, pull := 0.0, own := "", bowstring := WHITE) -> ArrayMesh:
	pull = snappedf(pull, 0.04) if weapon == "bow" else 0.0
	var name: String = own if own != "" else _piece_of(weapon)
	var key := "w_%s/%s/%s/%s" % [weapon, name, pull, bowstring.to_html()]
	if _cache.has(key):
		return _cache[key]
	if name == "":
		return null
	var strings := MeshBuilder.new()
	match weapon:
		"bow":
			var nock := Vector3(0, BOW_TIP.y + pull, 0)
			for side: float in [-1.0, 1.0]:
				_bar(strings, Vector3(0, BOW_TIP.y, side * BOW_TIP.z), nock, 0.006, bowstring)
		"crossbow":
			for side: float in [-1.0, 1.0] if own == "" else []: # une arbalète à soi a déjà la sienne
				_bar(strings, Vector3(side * 0.42, -0.42, -0.03), Vector3(0, -0.2, -0.07), 0.006, bowstring)
	_cache[key] = painted(name, strings, SIZES.get(weapon, 1.0))
	return _cache[key]


static func _piece_of(weapon: String) -> String:
	var looks: Array = LOOKS.get(weapon, [])
	return WEAPONS.get(weapon, "") if looks.is_empty() else looks[posmod(island, looks.size())]


## Pièce peinte, avec sa matière : sa surface porte le nom de son image (graver.gd). strings : cordes
## dessinées par code, qui peuvent bouger ; sans elles, la pièce est partagée. size : voir SIZES.
static func painted(piece: String, strings: MeshBuilder = null, size := 1.0) -> ArrayMesh:
	var bare := (strings == null or strings.is_empty()) and size == 1.0
	if bare and _cache.has(piece):
		return _cache[piece]
	var mesh: ArrayMesh = Body.piece(piece, size).duplicate()
	mesh.surface_set_material(0, Body.own_paint({}, mesh.surface_get_name(0)))
	if bare:
		_cache[piece] = mesh
		return mesh
	if strings == null or strings.is_empty():
		return mesh
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, strings.mesh(material()).surface_get_arrays(0))
	mesh.surface_set_material(1, material())
	return mesh


## Flèche ou carreau, pointe vers -Z, milieu à l'origine.
static func arrow_mesh(weapon: String) -> ArrayMesh:
	return painted(ARROWS.get(weapon, ARROWS.bow))


## Demi-épaisseurs d'une flèche du fagot (m) : hampe, pointe, empennage (et sa tranche).
const ARROW_SHAFT := 0.008
const ARROW_HEAD := 0.022
const ARROW_HEAD_LENGTH := 0.085
const ARROW_FLETCH := 0.038
const ARROW_FLETCH_EDGE := 0.003


static func _arrow(mb: MeshBuilder, xf: Transform3D, half: float, thick: float, shaft: Color) -> void:
	mb.box(xf, Vector3(-thick, -thick, -half), Vector3(thick, thick, half), shaft)
	mb.box(xf, Vector3(-ARROW_HEAD, -ARROW_HEAD, -half - ARROW_HEAD_LENGTH), Vector3(ARROW_HEAD, ARROW_HEAD, -half), STEEL)
	mb.box(xf, Vector3(-ARROW_FLETCH, -ARROW_FLETCH_EDGE, half - 0.14), Vector3(ARROW_FLETCH, ARROW_FLETCH_EDGE, half), WHITE)
	mb.box(xf, Vector3(-ARROW_FLETCH_EDGE, -ARROW_FLETCH, half - 0.14), Vector3(ARROW_FLETCH_EDGE, ARROW_FLETCH, half), RED)


## Barre carrée entre deux points.
static func _bar(mb: MeshBuilder, a: Vector3, b: Vector3, r: float, color: Color) -> void:
	var dir := (b - a).normalized()
	var up := Vector3.UP if absf(dir.y) < 0.9 else Vector3.RIGHT
	var xf := Transform3D(Basis.looking_at(dir, up), (a + b) * 0.5)
	var half := a.distance_to(b) * 0.5
	mb.box(xf, Vector3(-r, -r, -half), Vector3(r, r, half), color)


## Bouclier debout, face vers -Z, centré à l'origine. bare : sans ornement au milieu, pour un blason.
static func shield_mesh(level: int, bare := false) -> ArrayMesh:
	var piece: String = SHIELDS[clampi(level, 1, SHIELDS.size()) - 1]
	if not bare:
		return painted(piece)
	var key := piece + "/nu"
	if not _cache.has(key):
		_cache[key] = _without_relief(painted(piece))
	return _cache[key]


## La maille sans ses pièces détachées qui dépassent SHIELD_RELIEF.
static func _without_relief(mesh: ArrayMesh) -> ArrayMesh:
	var arrays := mesh.surface_get_arrays(0)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var parent := {} # point -> point voisin, jusqu'au représentant de sa pièce
	var top := func(p: Vector3) -> Vector3:
		while parent[p] != p:
			parent[p] = parent[parent[p]] # le chemin raccourcit à chaque passage
			p = parent[p]
		return p
	for p: Vector3 in points:
		parent[p] = p
	for k in range(0, index.size(), 3):
		var a: Vector3 = top.call(points[index[k]])
		for j in [1, 2]:
			parent[top.call(points[index[k + j]])] = a
	var raised := {}
	for p: Vector3 in points:
		if p.z < SHIELD_RELIEF:
			raised[top.call(p)] = true
	var kept := PackedInt32Array()
	for k in range(0, index.size(), 3):
		if not raised.has(top.call(points[index[k]])):
			kept.append_array(index.slice(k, k + 3))
	arrays[Mesh.ARRAY_INDEX] = kept
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	out.surface_set_material(0, mesh.surface_get_material(0))
	return out


static func _arrows_mesh() -> ArrayMesh:
	if _cache.has("arrows"):
		return _cache["arrows"]
	var mb := MeshBuilder.new()
	var upright := Basis(Vector3.RIGHT, PI * 0.5)
	for k in 5:
		var off := Vector3((k - 2) * 0.09, 0.0, 0.06 if k % 2 == 0 else -0.06)
		_arrow(mb, Transform3D(upright, off), 0.4, ARROW_SHAFT, WOOD)
	mb.box(Transform3D.IDENTITY, Vector3(-0.23, -0.07, -0.11), Vector3(0.23, 0.07, 0.11), LEATHER)
	_cache["arrows"] = mb.mesh(material())
	return _cache["arrows"]
