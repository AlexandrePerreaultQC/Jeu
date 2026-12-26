extends "res://src/view/animal_view.gd"
## Les monstres des grottes qui n'ont pas quatre pattes : ceux dont la forme
## (AnimalView.SHAPES) a une clé « form ». model : début du nom de ses pièces (monstres.py) ; size : échelle ; fly : hauteur de vol (m).

const FLAP := 13.0         ## battements d'ailes (rad/s)
const LEGS := 8

var _limbs: Array[Node3D] = [] ## ailes ou pattes


func _build(_name: String) -> void:
	_rig = Node3D.new()
	add_child(_rig)
	_head = Node3D.new() # ce qui mord : le corps entier
	_head.scale = Vector3.ONE * float(_shape.size)
	_head.position.y = float(_shape.fly)
	_rig.add_child(_head)
	var bat: bool = _shape.form == "bat"
	_part(_head, "corps")
	for k in (2 if bat else LEGS):
		var side := -1.0 if k % 2 == 0 else 1.0
		var limb := Node3D.new()
		@warning_ignore("integer_division")
		var row := k / 2
		limb.position = Vector3(side * 0.1, 0.06, 0) if bat else Vector3(side * 0.16, 0.42, -0.24 + 0.13 * row)
		if not bat:
			limb.rotation.y = side * (0.75 - 0.5 * row)
		_head.add_child(limb)
		_part(limb, ("aile_" if bat else "patte_") + ("g" if side < 0.0 else "d"))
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


## Bascule sur le flanc, puis s'enfonce.
func _animate_death(_delta: float) -> void:
	var k := minf(_dead_time / 0.5, 1.0)
	_rig.rotation = Vector3(0, 0, k * k * PI * 0.5)
	_rig.position = Vector3(0, float(_shape.wide) * 0.5 * k
			- maxf(_dead_time - (DEATH_SECONDS - 1.0), 0.0) * 0.9, 0)


func _piece(part: String) -> ArrayMesh:
	var key := "%s/%s" % [_kind, part]
	if not _cache.has(key):
		var mesh: ArrayMesh = Body.piece("%s_%s" % [_shape.model, part]).duplicate()
		mesh.surface_set_material(0, Body.cave_paint(_shape))
		_cache[key] = mesh
	return _cache[key]
