extends Node3D
## Un animal à quatre pattes : marche, attaque, coup reçu et mort.
## Les pièces viennent de tools/blender/betes.py, qui lit ses cotes dans SHAPES : après un
## changement de forme, relancer betes.py puis graver.gd.

const Smooth := preload("res://src/view/smooth.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const Body := preload("res://src/view/body_parts.gd")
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
	"bat": {"form": "bat", "model": "chauve_souris", "size": 1.25, "fly": 1.3, "coat": Color(0.46, 0.33, 0.30), "skin": Color(0.66, 0.36, 0.32),
			"eyes": Color(1.0, 0.55, 0.15), "leg": 0.9, "wide": 1.3, "deep": 0.9, "long": 1.0, "gait": 1.0},
	"spider": {"form": "spider", "model": "araignee", "size": 1.1, "fly": 0.0, "coat": Color(0.44, 0.34, 0.27), "skin": Color(0.80, 0.52, 0.20),
			"eyes": Color(0.95, 0.25, 0.12), "leg": 0.0, "wide": 1.3, "deep": 1.0, "long": 1.5, "gait": 1.0},
	"brood_spider": {"form": "spider", "model": "araignee", "size": 1.9, "fly": 0.0, "coat": Color(0.48, 0.26, 0.34), "skin": Color(0.72, 0.68, 0.52),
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

## Pièces d'une bête (tools/blender/betes.py) : tronc, tête, pattes avant puis arrière.
const PIECES: Array[String] = ["corps", "tete", "avant", "avant", "arriere", "arriere"]

static var _cache := {}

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
	for i in _meshes.size():
		_meshes[i].mesh = _piece(PIECES[i])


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

func _build(_name: String) -> void:
	_rig = Node3D.new()
	add_child(_rig)
	var s := _shape
	_part(_rig, _piece(PIECES[0]))
	_head = Node3D.new()
	_neck_y = float(s.leg) + float(s.deep) * 0.75 + float(s.hump)
	_head.position = Vector3(0, _neck_y, -float(s.long) * 0.45)
	_rig.add_child(_head)
	_part(_head, _piece(PIECES[1]))
	for k in 4:
		var leg := Node3D.new()
		leg.position = Vector3((float(s.wide) * 0.5 - float(s.thick) * 0.6) * (-1.0 if k % 2 == 0 else 1.0),
				float(s.leg) + 0.06, float(s.long) * (-0.36 if k < 2 else 0.36))
		_rig.add_child(leg)
		_part(leg, _piece(PIECES[2 + k]))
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


## Pièce peinte (betes.py) aux couleurs de la robe portée.
func _piece(part: String) -> ArrayMesh:
	var key := "%s/%s/%s" % [_kind, _coat, part]
	if not _cache.has(key):
		var mesh: ArrayMesh = Body.piece("%s_%s" % [_kind, part]).duplicate()
		mesh.surface_set_material(0, Body.beast_paint(_shape))
		_cache[key] = mesh
	return _cache[key]
