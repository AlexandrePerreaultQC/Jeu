extends RefCounted
## Maillage et collisions des escaliers, parapets et planchers d'un plan de DeckPlan.

const DeckPlan := preload("res://src/world/deck_plan.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const CrateMesh := preload("res://src/world/crate_mesh.gd")

const LOOKS := {
	"stone": Color(0.60, 0.57, 0.52),
	"wood": Color(0.40, 0.26, 0.14),
	"plank": Color(0.55, 0.39, 0.24),
}
const TREAD := 0.06 ## dalle claire au bord de chaque marche, pour la voir


## furnished : un modèle dessine déjà l'étage et son escalier (view/prop_looks.gd, HOUSES) ; il ne reste que les caisses.
static func build(mb: MeshBuilder, xf: Transform3D, plan: Dictionary, stone: Color = LOOKS.stone, furnished := false) -> void:
	for part: Dictionary in plan.floors + plan.rails:
		if part.draw != "" and part.draw != DeckPlan.MADE and not furnished:
			var box: AABB = part.box
			mb.box(xf, box.position, box.end, stone if part.draw == "stone" else LOOKS[part.draw])
	for ramp: Dictionary in plan.ramps:
		if ramp.draw == "" or ramp.draw == DeckPlan.MADE or (furnished and ramp.draw != "crate"):
			continue
		if ramp.draw == "crate":
			CrateMesh.build(mb, xf, ramp)
			continue
		var color: Color = stone if ramp.draw == "stone" else LOOKS[ramp.draw]
		for step in DeckPlan.steps(ramp):
			var top := step.end.y
			mb.box(xf, step.position, Vector3(step.end.x, top - TREAD, step.end.z), color.darkened(0.12))
			mb.box(xf, Vector3(step.position.x, top - TREAD, step.position.z - 0.03),
					Vector3(step.end.x, top, step.end.z + 0.03), color.lightened(0.18))


## [forme, place dans le repère du bâtiment] de chaque collision. Les volées sont des plans
## inclinés lisses : on les monte sans sauter.
static func solids(plan: Dictionary) -> Array:
	var out := []
	for part: Dictionary in plan.floors + plan.rails:
		var box: AABB = part.box
		# Les planchers sans épaisseur et ceux déjà portés par un mur n'ont rien à ajouter.
		if box.size.y <= 0.0 or not part.get("solid", part.draw != ""):
			continue
		var shape := BoxShape3D.new()
		shape.size = box.size
		out.append([shape, Transform3D(Basis.IDENTITY, box.get_center())])
	for ramp: Dictionary in plan.ramps:
		var wedge := ConvexPolygonShape3D.new()
		var points := PackedVector3Array()
		for z: float in [ramp.z0, ramp.z1]:
			points.append(Vector3(ramp.x0, ramp.base, z))
			points.append(Vector3(ramp.x1, ramp.base, z))
			points.append(Vector3(ramp.x0, ramp.y0, z))
			points.append(Vector3(ramp.x1, ramp.y1, z))
		wedge.points = points
		out.append([wedge, Transform3D.IDENTITY])
	return out
