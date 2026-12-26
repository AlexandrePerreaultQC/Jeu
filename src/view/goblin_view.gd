extends "res://src/view/resident_view.gd"
## Un gobelin : les gestes d'un combattant sur un corps à lui, petit et voûté : grosse tête
## basse, longues oreilles tombantes, nez en lame, bras trop longs et pieds nus. Sa tenue
## (creature_catalog.gd « look ») : skin, hat (« none », « rag », « pot », « bones »).

const EYE := Color(1.0, 0.80, 0.16)
const BONE := Color(0.86, 0.82, 0.70)
const HIDE := Color(0.33, 0.23, 0.15)
const DROP := 0.13        ## la tête est rentrée d'autant dans les épaules
const FORWARD := -0.12    ## et portée en avant

const ARM: Array = [[-0.56, 0.030, 0.036, -0.01], [-0.44, 0.048, 0.052, 0.0], [-0.30, 0.060, 0.064, 0.0],
		[-0.20, 0.046, 0.050, 0.0], [-0.04, 0.068, 0.074, 0.0], [0.05, 0.048, 0.052, 0.0]]
const HAND: Array = [[-0.70, 0.030, 0.045, -0.012], [-0.62, 0.058, 0.070, -0.008], [-0.54, 0.042, 0.048, 0.0]]
const THIGH_G: Array = [[-0.43, 0.055, 0.060, -0.02], [-0.22, 0.085, 0.095, -0.02], [0.02, 0.095, 0.105, 0.0]]
const SHIN_G: Array = [[-0.38, 0.040, 0.044, 0.03], [-0.20, 0.062, 0.070, 0.03], [0.02, 0.056, 0.062, 0.0]]
const BELLY: Array = [[0.72, 0.20, 0.17, 0.0], [0.90, 0.255, 0.225, -0.035], [1.10, 0.235, 0.19, -0.01],
		[1.30, 0.265, 0.17, 0.03], [1.43, 0.20, 0.14, 0.02], [1.49, 0.10, 0.09, -0.02]]


func _skin() -> Color:
	return Catalog.KINDS[_kind].look.skin


func _build() -> void:
	super._build()
	for k in 2:
		(_legs[k].get_child(0) as MeshInstance3D).mesh = _dress("thigh", func(mb: MeshBuilder) -> void: _add_thigh(mb, Transform3D.IDENTITY))
		(_knees[k].get_child(0) as MeshInstance3D).mesh = _dress("shin", func(mb: MeshBuilder) -> void: _add_shin(mb, Transform3D.IDENTITY))
		_sleeves[k].mesh = _dress("arm", func(mb: MeshBuilder) -> void: _add_arm(mb, Transform3D.IDENTITY))
	_fist.mesh = LootView.fist_mesh(_skin())


func _set_armor(level: int) -> void:
	armor = level
	_torso.mesh = _dress("torso", _add_body)
	_head.mesh = _dress("head", _add_snout)
	_far.mesh = _dress("far", func(mb: MeshBuilder) -> void:
		_add_body(mb)
		_add_snout(mb)
		for side: float in [-1.0, 1.0]:
			_add_thigh(mb, Transform3D(Basis.IDENTITY, Vector3(side * 0.14, 0.82, 0)))
			_add_shin(mb, Transform3D(Basis.IDENTITY, Vector3(side * 0.14, 0.41, 0)))
			_add_arm(mb, Transform3D(Basis.IDENTITY, Vector3(side * 0.37, 1.38, 0))))


func _add_arm(mb: MeshBuilder, xf: Transform3D) -> void:
	BodyMesh.loft(mb, xf, ARM, _skin())
	BodyMesh.loft(mb, xf, HAND, _skin().darkened(0.12))
	BodyMesh.loft(mb, xf, [[-0.47, 0.062, 0.066, 0.0], [-0.34, 0.072, 0.076, 0.0]], HIDE)


func _add_thigh(mb: MeshBuilder, xf: Transform3D) -> void:
	BodyMesh.loft(mb, xf, THIGH_G, _skin().darkened(0.08))


func _add_shin(mb: MeshBuilder, xf: Transform3D) -> void:
	BodyMesh.loft(mb, xf, SHIN_G, _skin().darkened(0.12))
	mb.hexa(xf, [Vector3(-0.10, -0.41, -0.24), Vector3(0.10, -0.41, -0.24), Vector3(0.06, -0.41, 0.09), Vector3(-0.06, -0.41, 0.09)],
			[Vector3(-0.085, -0.375, -0.22), Vector3(0.085, -0.375, -0.22), Vector3(0.045, -0.31, 0.07), Vector3(-0.045, -0.31, 0.07)],
			_skin().darkened(0.2))
	for k in 3:
		mb.cone(xf * Transform3D(Basis(Vector3.RIGHT, -PI * 0.5), Vector3((k - 1) * 0.066, -0.39, -0.22)), Vector3.ZERO,
				0.022, 0.0, 0.07, 4, BONE)


func _add_body(mb: MeshBuilder) -> void:
	var id := Transform3D.IDENTITY
	BodyMesh.loft(mb, id, BELLY, _skin())
	# Bosse du dos, pagne de peau et gilet dépareillé, ceinture de corde.
	mb.blob(Vector3(0, 1.32, 0.13), Vector3(0.24, 0.18, 0.14), _skin().darkened(0.1), 0.06, 4)
	BodyMesh.loft(mb, id, [[0.56, 0.25, 0.21, 0.0], [0.70, 0.235, 0.205, 0.0], [0.84, 0.262, 0.235, -0.03]], _tunic.darkened(0.2), true, false)
	mb.box(id, Vector3(-0.13, 0.46, -0.235), Vector3(0.11, 0.84, -0.205), _tunic)
	BodyMesh.loft(mb, id, [[0.80, 0.262, 0.238, -0.03], [0.87, 0.268, 0.242, -0.035]], BONE.darkened(0.35))
	for side: float in [-1.0, 1.0]:
		mb.hexa(id, [Vector3(side * 0.20 - 0.075, 0.92, -0.26), Vector3(side * 0.20 + 0.075, 0.92, -0.22),
				Vector3(side * 0.20 + 0.075, 0.92, 0.22), Vector3(side * 0.20 - 0.075, 0.92, 0.23)],
				[Vector3(side * 0.20 - 0.06, 1.45, -0.16), Vector3(side * 0.20 + 0.075, 1.43, -0.14),
				Vector3(side * 0.20 + 0.075, 1.43, 0.20), Vector3(side * 0.20 - 0.06, 1.45, 0.22)], _tunic.lightened(0.05 + 0.05 * side))
	for k in 3: # un collier de dents
		mb.cone(Transform3D(Basis(Vector3.RIGHT, PI), Vector3((k - 1) * 0.07, 1.36 - 0.02 * absf(k - 1.0), -0.185)), Vector3.ZERO, 0.02, 0.0, 0.08, 4, BONE)
	if _hat == "bones": # le chef : épaulières d'os et cape de peau
		for side: float in [-1.0, 1.0]:
			mb.blob(Vector3(side * 0.33, 1.44, 0.02), Vector3(0.15, 0.11, 0.17), BONE, 0.05, 7)
			for k in 3:
				mb.cone(Transform3D(Basis(Vector3.BACK, -side * 0.7), Vector3(side * 0.34, 1.50, 0.10 - 0.10 * k)), Vector3.ZERO, 0.035, 0.0, 0.16, 4, BONE.darkened(0.1))
		mb.hexa(id, [Vector3(-0.34, 0.45, 0.30), Vector3(0.34, 0.45, 0.30), Vector3(0.34, 0.45, 0.35), Vector3(-0.34, 0.45, 0.35)],
				[Vector3(-0.27, 1.44, 0.24), Vector3(0.27, 1.44, 0.24), Vector3(0.27, 1.44, 0.29), Vector3(-0.27, 1.44, 0.29)], HIDE)
	if _quiver:
		mb.box(Transform3D(Basis(Vector3.BACK, -0.45), Vector3(0.06, 1.15, 0.34)), Vector3(-0.07, -0.3, -0.06), Vector3(0.07, 0.25, 0.06), HIDE)


func _add_snout(mb: MeshBuilder) -> void:
	var skin := _skin()
	var at := Vector3(0, 1.62 - DROP, FORWARD)
	mb.blob(at, Vector3(0.235, 0.185, 0.215), skin, 0.03, 1) # crâne large et plat
	mb.blob(at + Vector3(0, -0.10, -0.06), Vector3(0.175, 0.10, 0.17), skin.darkened(0.07), 0.03, 2) # mâchoire en avant
	mb.box(Transform3D.IDENTITY, at + Vector3(-0.12, -0.105, -0.232), at + Vector3(0.12, -0.085, -0.205), Color(0.16, 0.07, 0.06))
	for side: float in [-1.0, 1.0]:
		mb.cone(Transform3D.IDENTITY, at + Vector3(side * 0.075, -0.10, -0.225), 0.018, 0.0, 0.075, 4, BONE) # crocs du bas
		mb.blob(at + Vector3(side * 0.095, 0.035, -0.185), Vector3(0.052, 0.044, 0.035), EYE)
		mb.blob(at + Vector3(side * 0.090, 0.035, -0.217), Vector3(0.014, 0.030, 0.012), Color(0.08, 0.04, 0.02))
		mb.hexa(Transform3D.IDENTITY, [at + Vector3(side * 0.10 - 0.07, 0.065, -0.235), at + Vector3(side * 0.10 + 0.07, 0.065, -0.215),
				at + Vector3(side * 0.10 + 0.07, 0.065, -0.10), at + Vector3(side * 0.10 - 0.07, 0.065, -0.10)],
				[at + Vector3(side * 0.10 - 0.06, 0.105, -0.20), at + Vector3(side * 0.10 + 0.06, 0.105, -0.19),
				at + Vector3(side * 0.10 + 0.06, 0.105, -0.10), at + Vector3(side * 0.10 - 0.06, 0.105, -0.10)], skin.darkened(0.22)) # arcade
		# Oreilles : longues, de côté, la pointe qui retombe ; des deux faces.
		var root := at + Vector3(side * 0.20, 0.02, 0.0)
		var bend := at + Vector3(side * 0.40, 0.09, 0.07)
		var tip := at + Vector3(side * 0.56, -0.06, 0.12)
		for face: Array in [[root + Vector3(0, 0.09, 0), root + Vector3(0, -0.07, 0), bend + Vector3(0, 0.03, 0), bend + Vector3(0, -0.09, 0)]]:
			for pair: Array in [[face[0], face[1], face[2]], [face[1], face[3], face[2]], [face[2], face[3], tip]]:
				mb.tri(pair[0], pair[1], pair[2], skin.darkened(0.05))
				mb.tri(pair[0], pair[2], pair[1], skin.lerp(Color(0.62, 0.34, 0.30), 0.45))
	# Nez : une lame qui plonge.
	var tip := at + Vector3(0, -0.075, -0.40)
	var ridge := at + Vector3(0, 0.05, -0.20)
	for side: float in [-1.0, 1.0]:
		var wing := at + Vector3(side * 0.05, -0.06, -0.20)
		if side > 0.0:
			mb.tri(ridge, tip, wing, skin.lightened(0.07))
		else:
			mb.tri(ridge, wing, tip, skin.lightened(0.02))
		mb.tri(wing, tip, at + Vector3(0, -0.06, -0.20), skin.darkened(0.2))
		mb.tri(wing, at + Vector3(0, -0.06, -0.20), tip, skin.darkened(0.2))
	match _hat:
		"rag": # un chiffon noué
			BodyMesh.loft(mb, Transform3D(Basis.IDENTITY, at), [[0.075, 0.232, 0.205, 0.0], [0.145, 0.205, 0.185, 0.0], [0.20, 0.10, 0.10, 0.02]], _tunic)
			mb.box(Transform3D(Basis(Vector3.RIGHT, 0.5), at + Vector3(0.05, 0.08, 0.18)), Vector3(-0.03, -0.24, 0), Vector3(0.03, 0.02, 0.03), _tunic.darkened(0.2))
		"pot": # une marmite cabossée en guise de casque
			mb.cone(Transform3D(Basis(Vector3.BACK, 0.12), at + Vector3(0, 0.07, 0)), Vector3.ZERO, 0.25, 0.20, 0.17, 9, LootView.IRON.darkened(0.45))
			mb.cone(Transform3D(Basis(Vector3.BACK, 0.12), at + Vector3(0, 0.055, 0)), Vector3.ZERO, 0.275, 0.265, 0.03, 9, LootView.IRON.darkened(0.3))
		"bones": # couronne d'os
			BodyMesh.loft(mb, Transform3D(Basis.IDENTITY, at), [[0.09, 0.225, 0.20, 0.0], [0.14, 0.215, 0.19, 0.0]], HIDE)
			for k in 7:
				var a := k * TAU / 7.0
				mb.cone(Transform3D(Basis(Vector3(cos(a), 0, sin(a)).cross(Vector3.UP), -0.3), at + Vector3(cos(a) * 0.20, 0.12, sin(a) * 0.18)),
						Vector3.ZERO, 0.03, 0.0, 0.22 if k % 2 == 0 else 0.14, 4, BONE)
		_: # crête de poils
			for k in 4:
				mb.cone(Transform3D(Basis(Vector3.RIGHT, 0.3 + 0.25 * k), at + Vector3(0, 0.155 - 0.02 * k, -0.06 + 0.07 * k)), Vector3.ZERO,
						0.035, 0.0, 0.14, 4, Color(0.12, 0.10, 0.09))
