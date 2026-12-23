extends "res://src/view/fighter_view.gd"
## Un habitant : le corps d'un combattant, avec un chapeau et une tenue de métier qui le
## distinguent au premier coup d'œil des joueurs et des bots (bonnet pointu ou cimier).

const Catalog := preload("res://src/creatures/creature_catalog.gd")

const STRAW := Color(0.88, 0.74, 0.40)
const HAIR := Color(0.27, 0.17, 0.10)
const FUR := Color(0.88, 0.84, 0.76)

var _kind := ""


func setup(info: Dictionary) -> void:
	_kind = info.kind
	var dressed := info.duplicate()
	dressed["tunic"] = Catalog.KINDS[_kind].look.tunic
	super.setup(dressed)


func _set_armor(level: int) -> void:
	armor = level
	_torso.mesh = _dress("torso", func(mb: MeshBuilder) -> void: _add_outfit(mb, level))
	_head.mesh = _dress("head", _add_face)
	_set_limb_armor(level)
	_far.mesh = _dress("far", func(mb: MeshBuilder) -> void:
		_add_outfit(mb, level)
		_add_face(mb)
		for side: float in [-1.0, 1.0]:
			_add_leg(mb, Transform3D(Basis.IDENTITY, Vector3(side * 0.14, 0.82, 0)))
			_add_limb(mb, Transform3D(Basis.IDENTITY, Vector3(side * 0.37, 1.38, 0)), _tunic))


func _dress(part: String, fill: Callable) -> ArrayMesh:
	var key := "resident/%s/%s" % [_kind, part]
	if not _cache.has(key):
		var mb := MeshBuilder.new()
		fill.call(mb)
		_keep(key, mb)
	return _cache[key]


func _add_outfit(mb: MeshBuilder, level: int) -> void:
	var id := Transform3D.IDENTITY
	_add_torso(mb, _tunic, level)
	match _kind:
		"farmer": # tablier et bretelles
			mb.box(id, Vector3(-0.2, 0.68, -0.215), Vector3(0.2, 1.2, -0.15), Color(0.80, 0.74, 0.60))
			for side: float in [-1.0, 1.0]:
				mb.box(id, Vector3(side * 0.14 - 0.03, 1.15, -0.19), Vector3(side * 0.14 + 0.03, 1.47, 0.19), LEATHER)
		"pauper": # pièces cousues
			mb.box(id, Vector3(-0.2, 1.02, -0.18), Vector3(-0.04, 1.2, -0.14), Color(0.55, 0.49, 0.40))
			mb.box(id, Vector3(0.05, 0.70, -0.205), Vector3(0.22, 0.84, -0.15), Color(0.33, 0.29, 0.26))
		"merchant": # ventre, col de fourrure, chaîne et bourse
			mb.blob(Vector3(0, 1.02, -0.10), Vector3(0.27, 0.25, 0.2), _tunic.lightened(0.06))
			mb.box(id, Vector3(-0.33, 1.38, -0.21), Vector3(0.33, 1.5, 0.21), FUR)
			mb.box(id, Vector3(-0.05, 1.16, -0.315), Vector3(0.05, 1.27, -0.2), LootView.GOLD)
			mb.box(id, Vector3(0.24, 0.72, -0.12), Vector3(0.36, 0.9, 0.04), LootView.GOLD.darkened(0.3))
		"pedlar": # hotte chargée sur le dos
			mb.box(id, Vector3(-0.27, 0.85, 0.17), Vector3(0.27, 1.62, 0.48), LEATHER.lightened(0.15))
			mb.box(id, Vector3(-0.31, 1.62, 0.13), Vector3(0.31, 1.76, 0.52), STRAW)
			mb.box(id, Vector3(-0.24, 1.76, 0.2), Vector3(0.05, 1.92, 0.42), Color(0.62, 0.25, 0.18))
			mb.box(id, Vector3(0.24, 0.72, -0.12), Vector3(0.36, 0.9, 0.04), LootView.GOLD.darkened(0.3))
		"militia": # baudrier
			mb.hexa(id, [Vector3(-0.25, 0.92, -0.225), Vector3(-0.13, 0.92, -0.225), Vector3(-0.13, 0.92, -0.19), Vector3(-0.25, 0.92, -0.19)],
					[Vector3(0.13, 1.45, -0.225), Vector3(0.25, 1.45, -0.225), Vector3(0.25, 1.45, -0.19), Vector3(0.13, 1.45, -0.19)], LEATHER)
		"soldier": # tabard à croix claire
			for z: float in [-0.235, 0.205]:
				mb.box(id, Vector3(-0.19, 0.62, z), Vector3(0.19, 1.42, z + 0.03), _tunic)
			mb.box(id, Vector3(-0.035, 0.98, -0.245), Vector3(0.035, 1.36, -0.23), LootView.WHITE)
			mb.box(id, Vector3(-0.12, 1.17, -0.245), Vector3(0.12, 1.24, -0.23), LootView.WHITE)


func _add_face(mb: MeshBuilder) -> void:
	var id := Transform3D.IDENTITY
	mb.box(id, Vector3(-0.16, 1.45, -0.15), Vector3(0.16, 1.77, 0.15), SKIN)
	for side: float in [-1.0, 1.0]:
		mb.box(id, Vector3(side * 0.072 - 0.028, 1.62, -0.158), Vector3(side * 0.072 + 0.028, 1.66, -0.14), LEATHER)
	match Catalog.KINDS[_kind].look.hat:
		"straw":
			mb.cone(id, Vector3(0, 1.74, 0), 0.40, 0.36, 0.035, 10, STRAW)
			mb.cone(id, Vector3(0, 1.77, 0), 0.20, 0.14, 0.15, 8, STRAW.darkened(0.08))
			mb.cone(id, Vector3(0, 1.775, 0), 0.21, 0.20, 0.04, 8, LEATHER)
		"kettle": # chapeau de fer à large bord
			mb.cone(id, Vector3(0, 1.73, 0), 0.31, 0.24, 0.05, 10, LootView.IRON)
			mb.cone(id, Vector3(0, 1.78, 0), 0.21, 0.09, 0.17, 8, LootView.IRON.lightened(0.12))
			mb.box(id, Vector3(-0.17, 1.44, -0.05), Vector3(0.17, 1.76, 0.17), LEATHER)
		"velvet": # béret à plume
			mb.cone(id, Vector3(0, 1.76, 0.02), 0.25, 0.29, 0.06, 9, _tunic.darkened(0.25))
			mb.cone(id, Vector3(0, 1.82, 0.02), 0.29, 0.13, 0.07, 9, _tunic)
			mb.box(Transform3D(Basis(Vector3.RIGHT, 0.7), Vector3(0.2, 1.82, 0)), Vector3(-0.012, 0, -0.04), Vector3(0.012, 0.32, 0.04), LootView.GOLD)
		_: # tête nue
			mb.box(id, Vector3(-0.175, 1.70, -0.165), Vector3(0.175, 1.83, 0.175), HAIR)
			mb.box(id, Vector3(-0.175, 1.50, 0.06), Vector3(0.175, 1.72, 0.175), HAIR)
			mb.box(id, Vector3(-0.11, 1.45, -0.175), Vector3(0.11, 1.54, -0.14), HAIR)
