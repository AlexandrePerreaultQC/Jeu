extends Node3D
## Un animal : silhouette facettée à quatre pattes, marche, attaque, coup reçu et mort.

const Smooth := preload("res://src/view/smooth.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const LootView := preload("res://src/view/loot_view.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")

const SEE := 150.0
const DEATH_SECONDS := 6.0
const BITE_SECONDS := 0.45
const HURT_SECONDS := 0.18
const GALLOP_LAG := 0.5     ## retard (radians) d'une patte sur sa voisine au galop
const GALLOP_PITCH := 0.09  ## tangage du corps au galop
const HEAD_NOD := 0.07      ## balancement de la tête au pas

## Formes, en mètres. leg : longueur des pattes ; long, wide, deep : corps ; hump : dos
## plus haut à l'avant ; neck : [avancée, montée] de la tête ; head : [largeur, hauteur,
## longueur] ; snout : [largeur, hauteur, longueur] ; gait : pas par mètre ; extra : détails.
## « mane » : monture sellée ; mane : couleur des crins ; bard et cloth : armure et caparaçon.
const SHAPES := {
	"rabbit": {"coat": Color(0.62, 0.52, 0.42), "leg": 0.10, "long": 0.40, "wide": 0.20, "deep": 0.20,
			"hump": -0.04, "neck": [0.03, 0.05], "head": [0.14, 0.14, 0.16], "snout": [0.08, 0.07, 0.05],
			"thick": 0.05, "gait": 2.2, "hop": 0.16, "extra": "ears"},
	"fox": {"coat": Color(0.80, 0.36, 0.10), "leg": 0.28, "long": 0.72, "wide": 0.22, "deep": 0.25,
			"hump": 0.02, "neck": [0.10, 0.12], "head": [0.19, 0.17, 0.18], "snout": [0.08, 0.07, 0.17],
			"thick": 0.06, "gait": 1.6, "hop": 0.10, "extra": "brush"},
	"deer": {"coat": Color(0.58, 0.37, 0.20), "leg": 0.78, "long": 1.15, "wide": 0.38, "deep": 0.44,
			"hump": 0.04, "neck": [0.22, 0.42], "head": [0.20, 0.22, 0.28], "snout": [0.12, 0.12, 0.18],
			"thick": 0.09, "gait": 0.8, "hop": 0.10, "extra": "antlers"},
	"boar": {"coat": Color(0.29, 0.21, 0.17), "leg": 0.34, "long": 1.05, "wide": 0.46, "deep": 0.52,
			"hump": 0.14, "neck": [0.10, -0.08], "head": [0.32, 0.34, 0.34], "snout": [0.17, 0.16, 0.24],
			"thick": 0.11, "gait": 1.4, "hop": 0.04, "extra": "tusks"},
	"wolf": {"coat": Color(0.42, 0.44, 0.48), "leg": 0.48, "long": 1.05, "wide": 0.32, "deep": 0.36,
			"hump": 0.07, "neck": [0.14, 0.14], "head": [0.25, 0.24, 0.26], "snout": [0.13, 0.12, 0.22],
			"thick": 0.09, "gait": 1.1, "hop": 0.07, "extra": "brush"},
	"bear": {"coat": Color(0.32, 0.20, 0.12), "leg": 0.55, "long": 1.65, "wide": 0.85, "deep": 0.80,
			"hump": 0.20, "neck": [0.18, 0.02], "head": [0.46, 0.44, 0.42], "snout": [0.24, 0.20, 0.24],
			"thick": 0.24, "gait": 0.75, "hop": 0.05, "extra": "round"},
	# Monstres des grottes (cave_beast_view.gd) : « form » ; ici leg, wide, deep et long ne
	# donnent que la boîte de visée.
	"bat": {"form": "bat", "size": 1.25, "fly": 1.3, "coat": Color(0.46, 0.33, 0.30), "skin": Color(0.66, 0.36, 0.32),
			"eyes": Color(1.0, 0.55, 0.15), "leg": 0.9, "wide": 1.3, "deep": 0.9, "long": 1.0, "gait": 1.0},
	"spider": {"form": "spider", "size": 1.1, "fly": 0.0, "coat": Color(0.44, 0.34, 0.27), "skin": Color(0.80, 0.52, 0.20),
			"eyes": Color(0.95, 0.25, 0.12), "leg": 0.0, "wide": 1.3, "deep": 1.0, "long": 1.5, "gait": 1.0},
	"brood_spider": {"form": "spider", "size": 1.9, "fly": 0.0, "coat": Color(0.48, 0.26, 0.34), "skin": Color(0.72, 0.68, 0.52),
			"eyes": Color(0.95, 0.25, 0.12), "leg": 0.0, "wide": 2.2, "deep": 1.7, "long": 2.5, "gait": 0.6},
	"pony": {"coat": Color(0.63, 0.49, 0.33), "leg": 0.62, "long": 1.35, "wide": 0.52, "deep": 0.52,
			"hump": 0.02, "neck": [0.30, 0.42], "head": [0.22, 0.26, 0.30], "snout": [0.16, 0.17, 0.24],
			"thick": 0.13, "gait": 0.6, "hop": 0.08, "extra": "mane", "mane": Color(0.88, 0.82, 0.66)},
	"horse": {"coat": Color(0.45, 0.26, 0.14), "leg": 0.86, "long": 1.65, "wide": 0.56, "deep": 0.58,
			"hump": 0.02, "neck": [0.40, 0.60], "head": [0.22, 0.28, 0.34], "snout": [0.16, 0.18, 0.28],
			"thick": 0.14, "gait": 0.5, "hop": 0.09, "extra": "mane", "mane": Color(0.10, 0.07, 0.06)},
	"courser": {"coat": Color(0.80, 0.79, 0.76), "leg": 0.95, "long": 1.70, "wide": 0.52, "deep": 0.56,
			"hump": 0.03, "neck": [0.44, 0.66], "head": [0.21, 0.27, 0.35], "snout": [0.15, 0.17, 0.29],
			"thick": 0.12, "gait": 0.45, "hop": 0.10, "extra": "mane", "mane": Color(0.36, 0.36, 0.40)},
	"warhorse": {"coat": Color(0.17, 0.14, 0.14), "leg": 0.92, "long": 1.75, "wide": 0.64, "deep": 0.64,
			"hump": 0.03, "neck": [0.40, 0.62], "head": [0.25, 0.30, 0.35], "snout": [0.18, 0.19, 0.28],
			"thick": 0.17, "gait": 0.5, "hop": 0.07, "extra": "mane", "mane": Color(0.07, 0.06, 0.07),
			"bard": Color(0.62, 0.65, 0.70), "cloth": Color(0.13, 0.24, 0.47)},
}

static var _cache := {}

## Les huit pans d'une coupe (droite, haut), dans l'ordre : flanc droit, dos, flanc gauche,
## ventre (pans 5 et 6).
const ANGLES: Array[Vector2] = [Vector2(1.0, -0.45), Vector2(1.0, 0.45), Vector2(0.55, 1.0),
		Vector2(-0.55, 1.0), Vector2(-1.0, 0.45), Vector2(-1.0, -0.45), Vector2(-0.55, -1.0),
		Vector2(0.55, -1.0)]
## Six pans pour les membres : moins de triangles que le tronc.
const LIMB_ANGLES: Array[Vector2] = [Vector2(1.0, 0.0), Vector2(0.5, 1.0), Vector2(-0.5, 1.0),
		Vector2(-1.0, 0.0), Vector2(-0.5, -1.0), Vector2(0.5, -1.0)]
## Tronc, de l'avant à l'arrière : [place sur la longueur (-1 à 1), relevé du ventre (part
## de la profondeur), part de la bosse, creux du dos (part de la profondeur), largeur].
const BODY: Array = [[-1.0, 0.24, 0.6, 0.12, 0.50], [-0.72, 0.0, 1.0, 0.0, 0.94],
		[-0.28, 0.02, 0.72, 0.0, 1.0], [0.16, 0.12, 0.30, 0.02, 0.84], [0.66, 0.05, 0.0, 0.0, 0.96],
		[1.0, 0.24, 0.0, 0.14, 0.58]]
## Pattes : [descente (part de la longueur), recul (idem), demi-largeur et demi-épaisseur
## (parts de la demi-grosseur)].
const FORELEG: Array = [[-0.18, 0.0, 0.9, 1.2], [0.02, 0.0, 1.25, 1.6], [0.22, 0.0, 1.25, 1.5], [0.52, -0.015, 0.78, 0.9],
		[0.60, -0.015, 0.90, 1.0], [0.92, 0.0, 0.70, 0.75]]
const HINDLEG: Array = [[-0.18, 0.0, 0.9, 1.5], [0.04, 0.0, 1.3, 2.0], [0.28, -0.04, 1.3, 1.8], [0.54, 0.09, 0.82, 1.0],
		[0.66, 0.085, 0.72, 0.9], [0.92, 0.0, 0.70, 0.75]]

var delay := 0.15
var dying := false
var led := false          ## tenu par le joueur local, qui le place lui-même

var _shape: Dictionary
var _kind := ""
var _coat := "naturelle"  ## robe choisie par le cavalier (Cosmetics.COATS)
var _rig: Node3D
var _head: Node3D
var _neck_y := 0.0
var _legs: Array[Node3D] = []
var _meshes: Array[MeshInstance3D] = []
var _body: StaticBody3D
var _samples: Array[Dictionary] = []
var _clock := 0.0
var _speed := 0.0
var _phase := 0.0
var _bite := -1.0
var _hurt := 0.0
var _dead_time := 0.0


func setup(info: Dictionary) -> void:
	_kind = info.kind
	_shape = _dressed()
	_build(_kind)
	_phase = float(info.id)
	position = info.pos
	rotation.y = info.heading
	_samples = [{"t": _clock, "pos": position, "heading": rotation.y}]
	apply(info)


func apply(info: Dictionary) -> void:
	if dying:
		return
	_speed = info.speed
	var last: Dictionary = _samples[-1]
	if info.pos == last.pos and info.heading == last.heading:
		return
	if (info.pos as Vector3).distance_to(last.pos) > FighterView.SNAP_DISTANCE:
		position = info.pos
		_samples.clear()
	elif _clock - float(last.t) > delay:
		_samples.append({"t": _clock - minf(delay, 0.1), "pos": last.pos, "heading": last.heading})
	_samples.append({"t": Smooth.stamp(_clock), "pos": info.pos, "heading": info.heading})


## La monture prend la robe de son cavalier ; « naturelle » la lui rend.
func set_coat(coat: String) -> void:
	if coat == _coat or not SHAPES[_kind].has("mane"):
		return
	_coat = coat
	_shape = _dressed()
	# Les mailles changent, les os restent : la marche et la place ne bougent pas.
	var names: Array[String] = ["body", "head", "leg", "leg", "hind", "hind"]
	var fills := {"body": _add_body, "head": _add_head, "leg": _add_leg, "hind": _add_hind_leg}
	for i in _meshes.size():
		_meshes[i].mesh = _mesh("%s/%s/%s" % [_kind, _coat, names[i]], fills[names[i]])


func _dressed() -> Dictionary:
	var shape: Dictionary = (SHAPES[_kind] as Dictionary).duplicate()
	var coat: Dictionary = Cosmetics.COATS.get(_coat, {})
	for key: String in ["coat", "mane", "cloth"]:
		if coat.has(key):
			shape[key] = coat[key]
	return shape


## Monture du joueur : aucune interpolation, et la visée passe au travers.
func lead(heading: float, speed: float) -> void:
	if not led:
		led = true
		position = Vector3.ZERO
		_body.collision_layer = 0
	rotation.y = heading
	_speed = speed


func play_attack(_weapon: String) -> void:
	_bite = 0.0


func play_block(_parry: bool, _broken: bool) -> void:
	pass


func play_hurt() -> void:
	if dying:
		return
	_hurt = HURT_SECONDS
	for m in _meshes:
		m.material_overlay = FighterView._flash_material()


## Bascule sur le flanc, reste un moment, s'enfonce puis se supprime.
func play_death() -> void:
	dying = true
	_body.collision_layer = 0
	for m in _meshes:
		m.material_overlay = null


func _process(delta: float) -> void:
	if _rig == null:
		return
	_clock += delta
	if dying:
		_dead_time += delta
		var k := minf(_dead_time / 0.5, 1.0)
		_rig.rotation = Vector3(0, 0, k * k * PI * 0.5)
		_rig.position = Vector3(0, float(_shape.wide) * 0.5 * k
				- maxf(_dead_time - (DEATH_SECONDS - 1.0), 0.0) * 0.9, 0)
		if _dead_time >= DEATH_SECONDS:
			queue_free()
		return
	if not led:
		_interpolate(delta)
	_animate(delta)


func _interpolate(delta: float) -> void:
	var t := _clock - delay
	while _samples.size() > 2 and float(_samples[1].t) <= t:
		_samples.pop_front()
	var a: Dictionary = _samples[0]
	var b: Dictionary = _samples[mini(1, _samples.size() - 1)]
	var span: float = b.t - a.t
	var k := clampf((t - float(a.t)) / span, 0.0, 1.0) if span > 0.0001 else 1.0
	position = (a.pos as Vector3).lerp(b.pos, k)
	# Demi-tour progressif : une bête ne pivote pas d'un coup.
	rotation.y = lerp_angle(rotation.y, lerp_angle(a.heading, b.heading, k), Smooth.share(0.25, delta))


func _animate(delta: float) -> void:
	var moving := clampf(_speed / 5.0, 0.0, 1.0)
	_phase += delta * (_speed * float(_shape.gait) * PI if _speed > 0.2 else 1.2)
	var swing := sin(_phase) * 0.75 * moving
	# Au galop, les pattes avant et arrière vont par paires ; au pas, en diagonale.
	var gallop := _speed > 5.5
	for k in 4:
		var front := k < 2
		var side := k % 2 == 0
		if gallop: # les deux pattes d'une paire ne touchent pas tout à fait ensemble
			var lag := 0.0 if side else GALLOP_LAG
			_legs[k].rotation.x = sin(_phase - lag) * 0.75 * moving * (1.0 if front else -1.0)
		else:
			_legs[k].rotation.x = swing * (1.0 if front == side else -1.0)
	_rig.position = Vector3(0, absf(sin(_phase)) * float(_shape.hop) * moving, 0)
	_rig.rotation = Vector3(sin(_phase) * (GALLOP_PITCH if gallop else 0.04) * moving, 0, 0)
	# Au repos, la tête s'abaisse de temps en temps, comme pour brouter ou flairer.
	var graze := clampf(sin(_phase * 0.35) * 2.0 - 1.0, 0.0, 1.0) if _speed <= 0.2 else 0.0
	var nod := sin(_phase * (1.0 if gallop else 2.0) - 0.8) * HEAD_NOD * moving
	var breath := sin(_phase * 1.7) * (1.0 - moving)
	_head.rotation.x = -0.45 * graze + nod + 0.03 * breath
	_head.position.y = _neck_y + 0.008 * breath
	if _bite >= 0.0:
		_bite += delta
		var k := _bite / BITE_SECONDS
		var push := sin(clampf(k, 0.0, 1.0) * PI)
		_rig.position.z = -0.35 * push
		_head.rotation.x = 0.5 * push - 0.8 * push * k
		if k >= 1.0:
			_bite = -1.0
	if _hurt > 0.0:
		_hurt -= delta
		if _hurt <= 0.0:
			for m in _meshes:
				m.material_overlay = null


# --- Construction ------------------------------------------------------------

func _build(kind: String) -> void:
	_rig = Node3D.new()
	add_child(_rig)
	var s := _shape
	_part(_rig, _mesh(kind + "/naturelle/body", _add_body))
	_head = Node3D.new()
	_neck_y = float(s.leg) + float(s.deep) * 0.75 + float(s.hump)
	_head.position = Vector3(0, _neck_y, -float(s.long) * 0.45)
	_rig.add_child(_head)
	_part(_head, _mesh(kind + "/naturelle/head", _add_head))
	for k in 4:
		var leg := Node3D.new()
		leg.position = Vector3((float(s.wide) * 0.5 - float(s.thick) * 0.6) * (-1.0 if k % 2 == 0 else 1.0),
				float(s.leg) + 0.06, float(s.long) * (-0.36 if k < 2 else 0.36))
		_rig.add_child(leg)
		_part(leg, _mesh(kind + "/naturelle/leg", _add_leg) if k < 2
				else _mesh(kind + "/naturelle/hind", _add_hind_leg))
		_legs.append(leg)
	_body = StaticBody3D.new()
	_body.collision_layer = FighterView.AIM_LAYER
	_body.collision_mask = 0
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(float(s.wide) + 0.1, float(s.leg) + float(s.deep) + 0.15, float(s.long) + 0.5)
	shape.shape = box
	shape.position.y = box.size.y * 0.5
	_body.add_child(shape)
	add_child(_body)


func _part(parent: Node3D, mesh: ArrayMesh) -> void:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.visibility_range_end = SEE
	parent.add_child(node)
	_meshes.append(node)


func _mesh(key: String, fill: Callable) -> ArrayMesh:
	if not _cache.has(key):
		var mb := MeshBuilder.new()
		fill.call(mb)
		_cache[key] = mb.mesh(LootView.material())
	return _cache[key]


## Coupe à pans d'un corps : centre, demi-largeur et demi-hauteur dans les axes donnés.
static func _ring(at: Vector3, side: Vector3, up: Vector3, half_w: float, half_h: float,
		angles := ANGLES) -> Array[Vector3]:
	var ring: Array[Vector3] = []
	for p: Vector2 in angles:
		ring.append(at + side * (p.x * half_w) + up * (p.y * half_h))
	return ring


## Peau tendue entre des coupes successives ; le dessous prend la couleur du ventre.
static func _skin(mb: MeshBuilder, rings: Array, color: Color, belly: Color, cap_start := true,
		cap_end := true) -> void:
	for k in rings.size() - 1:
		var a: Array = rings[k]
		var b: Array = rings[k + 1]
		var n := a.size()
		for j in n:
			var l := (j + 1) % n
			mb.quad(a[j], a[l], b[l], b[j], belly if n == 8 and (j == 5 or j == 6) else color)
	for j in range(1, (rings[0] as Array).size() - 1):
		if cap_start:
			mb.tri(rings[0][0], rings[0][j + 1], rings[0][j], color)
		if cap_end:
			mb.tri(rings[-1][0], rings[-1][j], rings[-1][j + 1], color)


## Membre effilé d'un point à l'autre ; points : [position, demi-largeur, demi-épaisseur].
static func _limb(mb: MeshBuilder, points: Array, color: Color, cap_start := true, cap_end := true) -> void:
	var rings: Array = []
	for k in points.size():
		var before: Vector3 = points[maxi(k - 1, 0)][0]
		var after: Vector3 = points[mini(k + 1, points.size() - 1)][0]
		var axis := (after - before).normalized()
		var up := axis.cross(Vector3.RIGHT).normalized()
		rings.append(_ring(points[k][0], up.cross(axis), up, points[k][1], points[k][2], LIMB_ANGLES))
	_skin(mb, rings, color, color, cap_start, cap_end)


## Tronc d'un seul tenant : poitrail, garrot (plus haut selon `hump`), ventre et croupe.
func _add_body(mb: MeshBuilder) -> void:
	var s := _shape
	var coat: Color = s.coat
	var w: float = s.wide * 0.5
	var lo: float = s.leg
	var d: float = s.deep
	var hi: float = lo + d
	var z: float = s.long * 0.5
	var up: float = s.hump
	var rings: Array = []
	for layer: Array in BODY:
		var top: float = hi + up * float(layer[2])
		top -= d * float(layer[3])
		var bottom: float = lo + d * float(layer[1])
		rings.append(_ring(Vector3(0, (top + bottom) * 0.5, z * float(layer[0])), Vector3.RIGHT, Vector3.UP,
				w * float(layer[4]), (top - bottom) * 0.5))
	_skin(mb, rings, coat, coat.lightened(0.25))
	var id := Transform3D.IDENTITY
	match s.extra:
		"ears", "antlers": # queue blanche, retroussée
			_limb(mb, [[Vector3(0, hi - 0.10, z * 0.92), 0.04, 0.04], [Vector3(0, hi - 0.06, z + 0.06), 0.07, 0.06],
					[Vector3(0, hi + 0.01, z + 0.08), 0.02, 0.02]], Color(0.95, 0.93, 0.88), false)
		"brush": # queue touffue, pointe claire
			_limb(mb, [[Vector3(0, hi - 0.08, z * 0.9), 0.045, 0.05], [Vector3(0, hi - 0.14, z + 0.14), 0.085, 0.09],
					[Vector3(0, hi - 0.28, z + 0.28), 0.07, 0.075]], coat.darkened(0.15), false, false)
			_limb(mb, [[Vector3(0, hi - 0.28, z + 0.28), 0.07, 0.075], [Vector3(0, hi - 0.38, z + 0.34), 0.012, 0.012]],
					coat.lightened(0.2), false)
		"tusks": # crinière de soies le long du dos, petite queue
			for k in 5:
				var at := -z * 0.75 + k * z * 0.25
				var base: float = hi + up * (1.0 - k * 0.17) - 0.04
				mb.tri(Vector3(0, base, at - 0.09), Vector3(0, base + 0.15 - k * 0.012, at + 0.04), Vector3(0.035, base, at + 0.09), coat.darkened(0.45))
				mb.tri(Vector3(0, base, at - 0.09), Vector3(-0.035, base, at + 0.09), Vector3(0, base + 0.15 - k * 0.012, at + 0.04), coat.darkened(0.45))
				mb.tri(Vector3(0.035, base, at + 0.09), Vector3(0, base + 0.15 - k * 0.012, at + 0.04), Vector3(-0.035, base, at + 0.09), coat.darkened(0.35))
			_limb(mb, [[Vector3(0, hi - 0.10, z * 0.9), 0.025, 0.025], [Vector3(0, hi - 0.30, z + 0.10), 0.012, 0.012],
					[Vector3(0, hi - 0.36, z + 0.11), 0.035, 0.035]], coat.darkened(0.3), false)
		"mane":
			_add_tack(mb, w, hi, z)
		"round":
			_limb(mb, [[Vector3(0, hi - 0.24, z * 0.92), 0.09, 0.09], [Vector3(0, hi - 0.20, z + 0.09), 0.04, 0.04]],
					coat.darkened(0.2), false)


## Queue, tapis, selle et, pour un destrier, l'armure.
func _add_tack(mb: MeshBuilder, w: float, hi: float, z: float) -> void:
	var s := _shape
	var id := Transform3D.IDENTITY
	var leather := Color(0.30, 0.17, 0.09)
	# Queue en crins : attache, panache puis pointe.
	_limb(mb, [[Vector3(0, hi - 0.08, z * 0.92), 0.04, 0.045], [Vector3(0, hi - 0.16, z + 0.13), 0.07, 0.075],
			[Vector3(0, hi - 0.45, z + 0.20), 0.085, 0.07], [Vector3(0, hi - 0.76, z + 0.18), 0.02, 0.02]], s.mane, false)
	var low: float = s.leg + s.deep * 0.35
	if s.has("bard"):
		var plate: Color = s.bard
		# Caparaçon sur la croupe et le poitrail, plaques par-dessus.
		mb.box(id, Vector3(-w - 0.03, s.leg - 0.05, z * 0.3), Vector3(w + 0.03, hi + 0.03, z + 0.03), s.cloth)
		mb.box(id, Vector3(-w - 0.03, s.leg - 0.02, -z - 0.04), Vector3(w + 0.03, hi + 0.04, -z * 0.45), s.cloth)
		mb.box(id, Vector3(-w - 0.05, hi - 0.24, z * 0.4), Vector3(w + 0.05, hi + 0.05, z * 0.95), plate)
		mb.box(id, Vector3(-w - 0.05, low, -z - 0.07), Vector3(w + 0.05, hi - 0.06, -z * 0.7), plate.darkened(0.08))
	mb.box(id, Vector3(-w - 0.02, low, -0.30), Vector3(w + 0.02, hi + 0.035, 0.26), s.get("cloth", Color(0.55, 0.20, 0.14)))
	mb.box(id, Vector3(-0.17, hi, -0.24), Vector3(0.17, hi + 0.08, 0.20), leather)
	mb.box(id, Vector3(-0.09, hi + 0.06, -0.28), Vector3(0.09, hi + 0.18, -0.20), leather.darkened(0.2))
	mb.box(id, Vector3(-0.16, hi + 0.06, 0.16), Vector3(0.16, hi + 0.20, 0.23), leather.darkened(0.2))
	for side: float in [-1.0, 1.0]: # étriers
		mb.box(id, Vector3(side * (w + 0.04) - 0.015, s.leg + 0.02, -0.08), Vector3(side * (w + 0.04) + 0.015, hi, -0.03), leather)


## Repère de la tête : l'attache du cou.
func _add_head(mb: MeshBuilder) -> void:
	var s := _shape
	var id := Transform3D.IDENTITY
	var coat: Color = s.coat
	var out: float = s.neck[0]
	var up: float = s.neck[1]
	var w: float = s.head[0] * 0.5
	var h: float = s.head[1]
	var l: float = s.head[2]
	var n := w * 0.85
	var mid := up + h * 0.15 ## axe du crâne
	var front := -out - l
	# Encolure large aux épaules, fine à la nuque.
	_limb(mb, [[Vector3(0, -h * 0.22, 0.11), n * 1.12, h * 0.55], [Vector3(0, up * 0.55, -out * 0.45), n * 0.82, h * 0.40],
			[Vector3(0, mid + h * 0.02, -out - l * 0.15), n * 0.78, h * 0.36]], coat.lightened(0.02), false, false)
	# Crâne arrondi, puis chanfrein qui s'affine jusqu'au museau.
	var sw: float = s.snout[0] * 0.5
	var sh: float = s.snout[1]
	var sl: float = s.snout[2]
	var nose := up - h * 0.30 + sh * 0.5
	var skull: Array = []
	for layer: Array in [[-out + l * 0.08, mid, w * 0.72, h * 0.36], [-out - l * 0.3, mid, w, h * 0.50],
			[front, mid - h * 0.08, w * 0.78, h * 0.38]]:
		skull.append(_ring(Vector3(0, layer[1], layer[0]), Vector3.LEFT, Vector3.UP, layer[2], layer[3]))
	_skin(mb, skull, coat.lightened(0.08), coat.lightened(0.14))
	var muzzle: Array = [_ring(Vector3(0, mid - h * 0.14, front + 0.01), Vector3.LEFT, Vector3.UP, sw * 1.18, sh * 0.66),
			_ring(Vector3(0, nose, front - sl), Vector3.LEFT, Vector3.UP, sw * 0.82, sh * 0.42)]
	_skin(mb, muzzle, coat.lightened(0.18), coat.lightened(0.28), false, true)
	mb.box(id, Vector3(-sw * 0.5, nose + sh * 0.02, front - sl - 0.02), Vector3(sw * 0.5, nose + sh * 0.40, front - sl + 0.03), Color(0.10, 0.08, 0.08))
	if s.has("mane"):
		# Crinière en mèches le long de l'encolure, toupet entre les oreilles.
		var crest := [Vector3(0, h * 0.28, 0.16), Vector3(0, up * 0.6 + h * 0.38, -out * 0.40 + 0.07),
				Vector3(0, mid + h * 0.46, -out - l * 0.15)]
		for k in 2:
			for j in 2:
				var a: Vector3 = (crest[k] as Vector3).lerp(crest[k + 1], j * 0.5)
				var b: Vector3 = (crest[k] as Vector3).lerp(crest[k + 1], j * 0.5 + 0.5)
				var tip := (a + b) * 0.5 + Vector3(0, 0.02, 0.11)
				var tone: Color = (s.mane as Color).lightened(0.06 if j == 0 else 0.0)
				mb.tri(a, tip, b, tone)
				mb.tri(a, b, tip, tone)
				_limb(mb, [[a, 0.03, 0.035], [b, 0.03, 0.035]], tone, false, false)
		mb.tri(Vector3(-0.045, mid + h * 0.50, -out - l * 0.1), Vector3(0, mid + h * 0.30, -out - l * 0.55), Vector3(0.045, mid + h * 0.50, -out - l * 0.1), s.mane)
	if s.has("bard"):
		mb.box(id, Vector3(-w - 0.02, up + h * 0.12, front - 0.02), Vector3(w + 0.02, up + h * 0.68, front + l * 0.18), s.bard)
		mb.box(id, Vector3(-sw * 0.7, up - h * 0.28 + sh, front - sl * 0.9), Vector3(sw * 0.7, up - h * 0.28 + sh + 0.025, front), s.bard)
	for side: float in [-1.0, 1.0]:
		var eye := Vector3(side * w * 0.93, up + h * 0.28, front + l * 0.3)
		var e := h * 0.085
		mb.box(id, eye - Vector3(0.012, e, e), eye + Vector3(0.012, e, e),
				Color(0.95, 0.75, 0.2) if s.extra == "brush" else Color(0.07, 0.05, 0.05))
		var top := Vector3(side * w * 0.62, up + h * 0.56, -out - l * 0.3)
		match s.extra:
			"ears":
				_ear(mb, top, side, 0.032, 0.21, coat.lightened(0.05))
			"antlers":
				_ear(mb, top + Vector3(side * w * 0.3, -h * 0.05, 0.02), side * 4.0, 0.04, 0.15, coat)
				var bone := Color(0.83, 0.76, 0.60)
				var stem := Transform3D(Basis(Vector3.BACK, -side * 0.45), top)
				mb.cone(stem, Vector3.ZERO, 0.028, 0.012, 0.48, 4, bone)
				for tine: Array in [[0.18, -0.7], [0.32, 0.6], [0.44, -0.5]]:
					var at := stem * Transform3D(Basis(Vector3.RIGHT, tine[1]), Vector3(0, tine[0], 0))
					mb.cone(at, Vector3.ZERO, 0.018, 0.0, 0.2, 4, bone)
			"tusks":
				_ear(mb, top, side * 2.0, 0.055, 0.13, coat.darkened(0.2))
				mb.cone(id, Vector3(side * sw * 1.02, up - h * 0.28, front - sl * 0.6), 0.025, 0.0, 0.15, 4, Color(0.94, 0.91, 0.80))
			"brush":
				_ear(mb, top, side, 0.06, 0.17, coat.darkened(0.12))
			"mane":
				_ear(mb, top + Vector3(0, -0.02, 0.02), side, 0.042, 0.15, coat)
				# Bride.
				mb.box(id, Vector3(side * (sw + 0.006) - 0.008, up - h * 0.32, front - sl * 0.45), Vector3(side * (sw + 0.006) + 0.008, up + h * 0.05, front - sl * 0.35), Color(0.25, 0.14, 0.08))
			"round":
				mb.blob(top + Vector3(0, 0.03, 0), Vector3(0.085, 0.085, 0.05), coat.darkened(0.15))


## Oreille pointue, creux plus clair devant ; « lean » l'écarte.
static func _ear(mb: MeshBuilder, base: Vector3, lean: float, half: float, high: float, color: Color) -> void:
	var tip := base + Vector3(lean * high * 0.22, high, 0.02)
	var a := base + Vector3(-half, -0.01, 0)
	var b := base + Vector3(half, -0.01, 0)
	var back := base + Vector3(0, -0.01, half)
	mb.tri(a, tip, b, color.lightened(0.14))
	mb.tri(b, tip, back, color)
	mb.tri(back, tip, a, color.darkened(0.12))


## Patte avant, depuis l'épaule : genou presque droit.
func _add_leg(mb: MeshBuilder) -> void:
	_leg(mb, FORELEG)


## Patte arrière, depuis la hanche : cuisse forte et jarret coudé.
func _add_hind_leg(mb: MeshBuilder) -> void:
	_leg(mb, HINDLEG)


func _leg(mb: MeshBuilder, joints: Array) -> void:
	var s := _shape
	var t: float = s.thick * 0.5
	var down: float = s.leg + 0.06
	var coat: Color = s.coat
	var points: Array = []
	for j: Array in joints:
		points.append([Vector3(0, -down * float(j[0]), down * float(j[1])), t * float(j[2]), t * float(j[3])])
	_limb(mb, points, coat.darkened(0.12), false, false)
	var hoof := minf(0.08, down * 0.25)
	var foot: Array = [_ring(Vector3(0, -down, -t * 0.35), Vector3.RIGHT, Vector3.BACK, t * 1.15, t * 1.45, LIMB_ANGLES),
			_ring(Vector3(0, -down + hoof, -t * 0.05), Vector3.RIGHT, Vector3.BACK, t * 0.9, t * 1.0, LIMB_ANGLES)]
	_skin(mb, foot, coat.darkened(0.5), coat.darkened(0.5))
