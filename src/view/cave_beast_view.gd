extends "res://src/view/animal_view.gd"
## Les monstres des grottes qui n'ont pas quatre pattes : ceux dont la forme
## (AnimalView.SHAPES) a une clé « form ». size : échelle ; fly : hauteur de vol (m).

const FLAP := 13.0         ## battements d'ailes (rad/s)
const LEGS := 8

var _limbs: Array[Node3D] = [] ## ailes ou pattes


func _build(kind: String) -> void:
	_rig = Node3D.new()
	add_child(_rig)
	_head = Node3D.new() # ce qui mord : le corps entier
	_head.scale = Vector3.ONE * float(_shape.size)
	_head.position.y = float(_shape.fly)
	_rig.add_child(_head)
	var bat: bool = _shape.form == "bat"
	_part(_head, _mesh(kind + "/body", _bat_body if bat else _spider_body))
	for k in (2 if bat else LEGS):
		var side := -1.0 if k % 2 == 0 else 1.0
		var limb := Node3D.new()
		@warning_ignore("integer_division")
		var row := k / 2
		limb.position = Vector3(side * 0.1, 0.06, 0) if bat else Vector3(side * 0.16, 0.42, -0.24 + 0.13 * row)
		if not bat:
			limb.rotation.y = side * (0.75 - 0.5 * row)
		_head.add_child(limb)
		_part(limb, _mesh("%s/limb%d" % [kind, k % 2], (_wing if bat else _spider_leg).bind(side)))
		_limbs.append(limb)
	_body = StaticBody3D.new()
	_body.collision_layer = FighterView.AIM_LAYER
	_body.collision_mask = 0
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(float(_shape.wide), float(_shape.deep), float(_shape.long))
	shape.shape = box
	shape.position.y = float(_shape.leg) + box.size.y * 0.5
	_body.add_child(shape)
	add_child(_body)


func _animate(delta: float) -> void:
	var moving := clampf(_speed / 5.0, 0.0, 1.0)
	if _shape.form == "bat":
		_phase += delta * FLAP * (1.0 + 0.35 * moving)
		_rig.position = Vector3(0, 0.12 * sin(_phase * 0.31) - 0.05 * sin(_phase), 0)
		_rig.rotation = Vector3(-0.35 * moving, 0, 0)
		for k in 2:
			var side := -1.0 if k == 0 else 1.0
			_limbs[k].rotation.z = side * (0.15 + 0.75 * sin(_phase))
	else:
		_phase += delta * _speed * float(_shape.gait) * PI
		_rig.position = Vector3(0, 0.02 * sin(_phase * 2.0) * moving, 0)
		_rig.rotation = Vector3.ZERO
		for k in LEGS: # deux groupes de quatre, en alternance
			@warning_ignore("integer_division")
			var row := k / 2
			var side := -1.0 if k % 2 == 0 else 1.0
			var beat := _phase + (PI if (row + k) % 2 == 0 else 0.0)
			_limbs[k].rotation = Vector3(0, side * (0.75 - 0.5 * row) + 0.3 * sin(beat) * moving,
					side * 0.22 * maxf(cos(beat), 0.0) * moving)
	var bite := 0.0
	if _bite >= 0.0:
		_bite += delta
		bite = sin(clampf(_bite / BITE_SECONDS, 0.0, 1.0) * PI)
		if _bite >= BITE_SECONDS:
			_bite = -1.0
	_rig.position.z = -0.45 * bite
	_head.rotation.x = 0.35 * bite
	if _hurt > 0.0:
		_hurt -= delta
		if _hurt <= 0.0:
			for m in _meshes:
				m.material_overlay = null


func _bat_body(mb: MeshBuilder) -> void:
	var coat: Color = _shape.coat
	mb.blob(Vector3(0, 0, 0.08), Vector3(0.15, 0.15, 0.26), coat, 0.08, 1)
	mb.blob(Vector3(0, 0.08, -0.24), Vector3(0.13, 0.12, 0.13), coat.lightened(0.08), 0.05, 2)
	for side: float in [-1.0, 1.0]:
		_ear(mb, Vector3(side * 0.07, 0.15, -0.23), side, 0.055, 0.22, coat.darkened(0.15))
		mb.blob(Vector3(side * 0.055, 0.11, -0.355), Vector3.ONE * 0.022, _shape.eyes)
		mb.cone(Transform3D(Basis(Vector3.RIGHT, PI), Vector3(side * 0.03, 0.04, -0.35)), Vector3.ZERO, 0.012, 0.0, 0.07, 4, Color.WHITE)


## Une aile : le bras, deux doigts, et la peau tendue, vue des deux côtés.
func _wing(mb: MeshBuilder, side: float) -> void:
	var skin: Color = _shape.skin
	var edge: Array[Vector3] = [Vector3(0, 0, -0.14), Vector3(side * 0.42, 0.10, -0.24), Vector3(side * 0.98, 0.02, -0.02),
			Vector3(side * 0.70, 0.0, 0.16), Vector3(side * 0.52, 0.0, 0.34), Vector3(side * 0.28, 0.0, 0.22), Vector3(0, 0, 0.26)]
	for k in range(1, edge.size()):
		if k == 1:
			continue
		var tone := skin.lightened(0.04 * (k % 2))
		mb.tri(edge[1] if k > 1 and k < 5 else edge[0], edge[k - 1], edge[k], tone)
		mb.tri(edge[1] if k > 1 and k < 5 else edge[0], edge[k], edge[k - 1], tone)
	mb.tri(edge[0], edge[1], edge[4], skin)
	mb.tri(edge[0], edge[4], edge[1], skin)
	for line: Array in [[0, 1], [1, 2], [1, 4]]:
		_limb(mb, [[edge[line[0]], 0.018, 0.018], [edge[line[1]], 0.01, 0.01]], _shape.coat)


func _spider_body(mb: MeshBuilder) -> void:
	var coat: Color = _shape.coat
	mb.blob(Vector3(0, 0.44, -0.12), Vector3(0.24, 0.17, 0.30), coat.lightened(0.05), 0.08, 3)
	mb.blob(Vector3(0, 0.56, 0.52), Vector3(0.38, 0.34, 0.46), coat, 0.10, 4)
	for k in 3: # marques sur l'abdomen
		mb.blob(Vector3(0, 0.84 - 0.05 * k, 0.36 + 0.17 * k), Vector3(0.12 - 0.025 * k, 0.05, 0.06), _shape.skin)
	for side: float in [-1.0, 1.0]:
		for e: Array in [[0.05, 0.53, 0.035], [0.12, 0.51, 0.025]]:
			mb.blob(Vector3(side * float(e[0]), e[1], -0.375 + 0.04 * (e[0] as float) / 0.12), Vector3.ONE * float(e[2]), _shape.eyes)
		_limb(mb, [[Vector3(side * 0.07, 0.42, -0.36), 0.045, 0.045], [Vector3(side * 0.05, 0.26, -0.46), 0.01, 0.01]],
				coat.darkened(0.3))


func _spider_leg(mb: MeshBuilder, side: float) -> void:
	var coat: Color = _shape.coat
	var knee := Vector3(side * 0.42, 0.34, 0)
	var ankle := Vector3(side * 0.74, -0.08, 0)
	_limb(mb, [[Vector3.ZERO, 0.05, 0.05], [knee, 0.04, 0.04]], coat.lightened(0.05))
	_limb(mb, [[knee, 0.042, 0.042], [ankle, 0.028, 0.028]], coat.lightened(0.12))
	_limb(mb, [[ankle, 0.028, 0.028], [Vector3(side * 0.86, -0.42, 0), 0.008, 0.008]], _shape.skin)
