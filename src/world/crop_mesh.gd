extends RefCounted
## Dessin d'une touffe de culture (crop_plan.gd) : tiges serrées, feuilles et épis.

const CropPlan := preload("res://src/world/crop_plan.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")

const NEAR := {"stalks": 7, "width": 0.045, "ears": true} ## 7 × 7 tiges
const FAR := {"stalks": 3, "width": 0.24, "ears": false}  ## moins de tiges, plus larges


static func near(kind: String, material: Material) -> ArrayMesh:
	return _mesh(CropPlan.CROPS[kind], NEAR, material)


static func far(kind: String, material: Material) -> ArrayMesh:
	return _mesh(CropPlan.CROPS[kind], FAR, material)


static func _mesh(crop: Dictionary, level: Dictionary, material: Material) -> ArrayMesh:
	var mb := MeshBuilder.new()
	var draw := RandomNumberGenerator.new()
	draw.seed = 47
	var side: int = level.stalks
	var step := CropPlan.GAP / side
	for ix in side:
		for iz in side:
			var foot := Vector3((ix + draw.randf()) * step - CropPlan.GAP * 0.5, -0.15,
					(iz + draw.randf()) * step - CropPlan.GAP * 0.5)
			_stalk(mb, draw, crop, level, foot)
	for i in mb.normals.size(): # éclairées comme le sol, d'un bloc
		mb.normals[i] = Vector3.UP
	return mb.mesh(material)


static func _stalk(mb: MeshBuilder, draw: RandomNumberGenerator, crop: Dictionary, level: Dictionary,
		foot: Vector3) -> void:
	var shade := draw.randf_range(0.82, 1.12)
	var stalk: Color = crop.stalk * shade
	var tip: Color = crop.tip * shade
	var turn := Basis(Vector3.UP, draw.randf() * TAU)
	var wide: Vector3 = turn.x * float(level.width)
	var lean := Vector3(draw.randf_range(-0.14, 0.14), 0, draw.randf_range(-0.14, 0.14))
	var ear: Vector2 = crop.ear
	var high: float = float(crop.height) * draw.randf_range(0.92, 1.08) + 0.15
	if not level.ears:
		var top := foot + lean + Vector3.UP * high
		mb.shaded_tri(foot - wide, foot + wide, top + wide, stalk, stalk, tip)
		mb.shaded_tri(foot - wide, top + wide, top - wide, stalk, tip, tip)
		return
	var neck := foot + lean + Vector3.UP * (high - ear.x)
	mb.shaded_tri(foot - wide, foot + wide, neck, stalk.darkened(0.25), stalk.darkened(0.25),
			stalk.lerp(tip, 0.6))
	# L'épi : deux losanges croisés, penchés du côté où la tige plie.
	var end := neck + Vector3.UP * ear.x + lean * 0.8
	var belly := neck.lerp(end, 0.4)
	for across: Vector3 in [turn.x * ear.y, turn.z * ear.y]:
		mb.shaded_tri(neck, belly + across, belly - across, stalk.lerp(tip, 0.6), tip, tip)
		mb.shaded_tri(belly - across, belly + across, end, tip, tip, tip.lightened(0.18))
	if draw.randf() < float(crop.leafy):
		var from := foot.lerp(neck, draw.randf_range(0.3, 0.75))
		var out := turn.z * draw.randf_range(0.25, 0.42)
		var leaf := stalk.lerp(tip, 0.3)
		mb.shaded_tri(from - Vector3.UP * 0.09, from + Vector3.UP * 0.09, from + out + Vector3.UP * 0.12,
				leaf.darkened(0.1), leaf, leaf.lightened(0.1))
