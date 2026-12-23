extends Node3D
## Un animal : silhouette facettée à quatre pattes, marche, attaque, coup reçu et mort.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const LootView := preload("res://src/view/loot_view.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")

const SEE := 150.0
const DEATH_SECONDS := 6.0
const BITE_SECONDS := 0.45
const HURT_SECONDS := 0.18

## Formes, en mètres. leg : longueur des pattes ; long, wide, deep : corps ; hump : dos
## plus haut à l'avant ; neck : [avancée, montée] de la tête ; head : [largeur, hauteur,
## longueur] ; snout : [largeur, hauteur, longueur] ; gait : pas par mètre ; extra : détails.
## « mane » : monture sellée ; mane : couleur des crins ; bard et cloth : armure et caparaçon.
const SHAPES := {
	"rabbit": {"coat": Color(0.62, 0.52, 0.42), "leg": 0.10, "long": 0.40, "wide": 0.20, "deep": 0.20,
			"hump": -0.04, "neck": [0.03, 0.05], "head": [0.14, 0.14, 0.16], "snout": [0.08, 0.07, 0.05],
			"thick": 0.05, "gait": 2.2, "hop": 0.16, "extra": "ears"},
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

var delay := 0.15
var dying := false
var led := false          ## tenu par le joueur local, qui le place lui-même

var _shape: Dictionary
var _kind := ""
var _coat := "naturelle"  ## robe choisie par le cavalier (Cosmetics.COATS)
var _rig: Node3D
var _head: Node3D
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
	_samples.append({"t": _clock, "pos": info.pos, "heading": info.heading})


## La monture prend la robe de son cavalier ; « naturelle » la lui rend.
func set_coat(coat: String) -> void:
	if coat == _coat or not SHAPES[_kind].has("mane"):
		return
	_coat = coat
	_shape = _dressed()
	# Les mailles changent, les os restent : la marche et la place ne bougent pas.
	var names: Array[String] = ["body", "head", "leg", "leg", "leg", "leg"]
	var fills := {"body": _add_body, "head": _add_head, "leg": _add_leg}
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
		_interpolate()
	_animate(delta)


func _interpolate() -> void:
	var t := _clock - delay
	while _samples.size() > 2 and float(_samples[1].t) <= t:
		_samples.pop_front()
	var a: Dictionary = _samples[0]
	var b: Dictionary = _samples[mini(1, _samples.size() - 1)]
	var span: float = b.t - a.t
	var k := clampf((t - float(a.t)) / span, 0.0, 1.0) if span > 0.0001 else 1.0
	position = (a.pos as Vector3).lerp(b.pos, k)
	# Demi-tour progressif : une bête ne pivote pas d'un coup.
	rotation.y = lerp_angle(rotation.y, lerp_angle(a.heading, b.heading, k), 0.25)


func _animate(delta: float) -> void:
	var moving := clampf(_speed / 5.0, 0.0, 1.0)
	_phase += delta * (_speed * float(_shape.gait) * PI if _speed > 0.2 else 1.2)
	var swing := sin(_phase) * 0.75 * moving
	# Au galop, les pattes avant et arrière vont par paires ; au pas, en diagonale.
	var gallop := _speed > 5.5
	for k in 4:
		var front := k < 2
		var side := k % 2 == 0
		_legs[k].rotation.x = swing * ((1.0 if front else -1.0) if gallop else (1.0 if front == side else -1.0))
	_rig.position = Vector3(0, absf(sin(_phase)) * float(_shape.hop) * moving, 0)
	_rig.rotation = Vector3(sin(_phase) * 0.06 * moving, 0, 0)
	# Au repos, la tête s'abaisse de temps en temps, comme pour brouter ou flairer.
	var graze := clampf(sin(_phase * 0.35) * 2.0 - 1.0, 0.0, 1.0) if _speed <= 0.2 else 0.0
	_head.rotation.x = -0.45 * graze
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
	_head.position = Vector3(0, float(s.leg) + float(s.deep) * 0.75 + float(s.hump), -float(s.long) * 0.45)
	_rig.add_child(_head)
	_part(_head, _mesh(kind + "/naturelle/head", _add_head))
	for k in 4:
		var leg := Node3D.new()
		leg.position = Vector3((float(s.wide) * 0.5 - float(s.thick) * 0.6) * (-1.0 if k % 2 == 0 else 1.0),
				float(s.leg) + 0.06, float(s.long) * (-0.36 if k < 2 else 0.36))
		_rig.add_child(leg)
		_part(leg, _mesh(kind + "/naturelle/leg", _add_leg))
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


## Corps en deux volumes : croupe, puis poitrail plus haut selon `hump`.
func _add_body(mb: MeshBuilder) -> void:
	var s := _shape
	var id := Transform3D.IDENTITY
	var coat: Color = s.coat
	var w: float = s.wide * 0.5
	var lo: float = s.leg
	var hi: float = lo + s.deep
	var z: float = s.long * 0.5
	var up: float = s.hump
	mb.hexa(id, [Vector3(-w * 0.7, lo + 0.03, 0), Vector3(w * 0.7, lo + 0.03, 0), Vector3(w * 0.6, lo + 0.06, z), Vector3(-w * 0.6, lo + 0.06, z)],
			[Vector3(-w * 0.75, hi + up * 0.6, 0), Vector3(w * 0.75, hi + up * 0.6, 0), Vector3(w * 0.55, hi - 0.03, z), Vector3(-w * 0.55, hi - 0.03, z)], coat)
	mb.hexa(id, [Vector3(-w * 0.6, lo + 0.02, -z), Vector3(w * 0.6, lo + 0.02, -z), Vector3(w * 0.7, lo + 0.03, 0), Vector3(-w * 0.7, lo + 0.03, 0)],
			[Vector3(-w * 0.6, hi + up, -z), Vector3(w * 0.6, hi + up, -z), Vector3(w * 0.75, hi + up * 0.6, 0), Vector3(-w * 0.75, hi + up * 0.6, 0)], coat.lightened(0.04))
	# Flancs bombés et ventre plus clair.
	mb.box(id, Vector3(-w, lo + s.deep * 0.25, -z * 0.8), Vector3(w, lo + s.deep * 0.8, z * 0.8), coat.darkened(0.06))
	mb.box(id, Vector3(-w * 0.5, lo - 0.01, -z * 0.7), Vector3(w * 0.5, lo + 0.06, z * 0.7), coat.lightened(0.25))
	match s.extra:
		"ears", "antlers":
			mb.box(id, Vector3(-0.05, hi - 0.12, z), Vector3(0.05, hi + 0.01, z + 0.08), Color(0.95, 0.93, 0.88))
		"brush":
			mb.hexa(id, [Vector3(-0.03, hi - 0.32, z + 0.28), Vector3(0.03, hi - 0.32, z + 0.28), Vector3(0.03, hi - 0.38, z + 0.34), Vector3(-0.03, hi - 0.38, z + 0.34)],
					[Vector3(-0.07, hi - 0.05, z - 0.02), Vector3(0.07, hi - 0.05, z - 0.02), Vector3(0.07, hi - 0.10, z + 0.14), Vector3(-0.07, hi - 0.10, z + 0.14)], coat.darkened(0.15))
		"tusks":
			# Crinière dressée le long du dos.
			mb.box(id, Vector3(-0.05, hi + up * 0.3, -z * 0.9), Vector3(0.05, hi + up + 0.08, z * 0.2), coat.darkened(0.4))
		"mane":
			_add_tack(mb, w, hi, z)
		"round":
			mb.box(id, Vector3(-0.08, hi - 0.25, z), Vector3(0.08, hi - 0.10, z + 0.08), coat.darkened(0.2))


## Queue, tapis, selle et, pour un destrier, l'armure.
func _add_tack(mb: MeshBuilder, w: float, hi: float, z: float) -> void:
	var s := _shape
	var id := Transform3D.IDENTITY
	var leather := Color(0.30, 0.17, 0.09)
	mb.hexa(id, [Vector3(-0.03, hi - 0.75, z + 0.16), Vector3(0.03, hi - 0.75, z + 0.16), Vector3(0.03, hi - 0.75, z + 0.22), Vector3(-0.03, hi - 0.75, z + 0.22)],
			[Vector3(-0.06, hi - 0.06, z - 0.02), Vector3(0.06, hi - 0.06, z - 0.02), Vector3(0.06, hi - 0.10, z + 0.12), Vector3(-0.06, hi - 0.10, z + 0.12)], s.mane)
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
	# Cou, puis crâne et museau.
	mb.hexa(id, [Vector3(-n, -h * 0.55, -0.02), Vector3(n, -h * 0.55, -0.02), Vector3(n, -h * 0.4, 0.16), Vector3(-n, -h * 0.4, 0.16)],
			[Vector3(-n * 0.8, up + h * 0.3, -out - 0.06), Vector3(n * 0.8, up + h * 0.3, -out - 0.06), Vector3(n, up * 0.5 + h * 0.45, 0.14), Vector3(-n, up * 0.5 + h * 0.45, 0.14)], coat.lightened(0.04))
	var front := -out - l
	mb.box(id, Vector3(-w, up - h * 0.35, front), Vector3(w, up + h * 0.65, -out), coat.lightened(0.08))
	var sw: float = s.snout[0] * 0.5
	var sh: float = s.snout[1]
	var sl: float = s.snout[2]
	mb.box(id, Vector3(-sw, up - h * 0.30, front - sl), Vector3(sw, up - h * 0.30 + sh, front), coat.lightened(0.18))
	mb.box(id, Vector3(-sw * 0.6, up - h * 0.30 + sh * 0.55, front - sl - 0.02), Vector3(sw * 0.6, up - h * 0.30 + sh * 1.02, front - sl + 0.03), Color(0.10, 0.08, 0.08))
	if s.has("mane"):
		mb.hexa(id, [Vector3(-0.035, -h * 0.1, 0.18), Vector3(0.035, -h * 0.1, 0.18), Vector3(0.035, -h * 0.1, 0.26), Vector3(-0.035, -h * 0.1, 0.26)],
				[Vector3(-0.035, up + h * 0.72, -out - 0.10), Vector3(0.035, up + h * 0.72, -out - 0.10), Vector3(0.035, up + h * 0.62, -out + 0.10), Vector3(-0.035, up + h * 0.62, -out + 0.10)], s.mane)
	if s.has("bard"):
		mb.box(id, Vector3(-w - 0.02, up + h * 0.12, front - 0.02), Vector3(w + 0.02, up + h * 0.68, front + l * 0.18), s.bard)
		mb.box(id, Vector3(-sw * 0.7, up - h * 0.28 + sh, front - sl * 0.9), Vector3(sw * 0.7, up - h * 0.28 + sh + 0.025, front), s.bard)
	for side: float in [-1.0, 1.0]:
		var eye := Vector3(side * w, up + h * 0.28, front + l * 0.25)
		var e := h * 0.09
		mb.box(id, eye - Vector3(0.008, e, e), eye + Vector3(0.008, e, e),
				Color(0.95, 0.75, 0.2) if s.extra == "brush" else Color(0.07, 0.05, 0.05))
		var top := Vector3(side * w * 0.65, up + h * 0.62, -out - l * 0.3)
		match s.extra:
			"ears":
				mb.box(id, top + Vector3(-0.022, 0, -0.012), top + Vector3(0.022, 0.20, 0.018), coat.lightened(0.05))
			"antlers":
				mb.box(Transform3D(Basis(Vector3.BACK, -side * 1.1), top), Vector3(-0.03, 0, -0.02), Vector3(0.03, 0.15, 0.02), coat)
				var bone := Color(0.83, 0.76, 0.60)
				var stem := Transform3D(Basis(Vector3.BACK, -side * 0.45), top)
				mb.box(stem, Vector3(-0.018, 0, -0.018), Vector3(0.018, 0.48, 0.018), bone)
				for tine: Array in [[0.18, -0.7], [0.32, 0.6], [0.44, -0.5]]:
					var at := stem * Transform3D(Basis(Vector3.RIGHT, tine[1]), Vector3(0, tine[0], 0))
					mb.box(at, Vector3(-0.013, 0, -0.013), Vector3(0.013, 0.2, 0.013), bone)
			"tusks":
				mb.box(id, top + Vector3(-0.05, -0.02, -0.02), top + Vector3(0.05, 0.10, 0.02), coat.darkened(0.2))
				mb.cone(id, Vector3(side * sw * 1.05, up - h * 0.28, front - sl * 0.6), 0.025, 0.0, 0.15, 4, Color(0.94, 0.91, 0.80))
			"brush":
				mb.cone(id, top + Vector3(0, -0.02, 0), 0.055, 0.0, 0.15, 4, coat.darkened(0.12))
			"mane":
				mb.cone(id, top + Vector3(0, -0.02, 0.02), 0.04, 0.0, 0.14, 4, coat)
				# Bride.
				mb.box(id, Vector3(side * (sw + 0.006) - 0.008, up - h * 0.32, front - sl * 0.45), Vector3(side * (sw + 0.006) + 0.008, up + h * 0.05, front - sl * 0.35), Color(0.25, 0.14, 0.08))
			"round":
				mb.box(id, top + Vector3(-0.07, -0.02, -0.03), top + Vector3(0.07, 0.10, 0.03), coat.darkened(0.15))


## Patte, depuis la hanche.
func _add_leg(mb: MeshBuilder) -> void:
	var s := _shape
	var t: float = s.thick * 0.5
	var down: float = s.leg + 0.06
	var id := Transform3D.IDENTITY
	var coat: Color = s.coat
	mb.box(id, Vector3(-t * 1.25, -down * 0.5, -t * 1.4), Vector3(t * 1.25, 0.05, t * 1.4), coat.darkened(0.08))
	mb.box(id, Vector3(-t, -down, -t), Vector3(t, -down * 0.45, t), coat.darkened(0.18))
	mb.box(id, Vector3(-t * 1.15, -down, -t * 1.7), Vector3(t * 1.15, -down + minf(0.08, down * 0.25), t * 1.1), coat.darkened(0.5))
