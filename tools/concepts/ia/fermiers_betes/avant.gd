extends RefCounted
## Ce que le jeu montrait avant les bêtes 134 à 136, pour la colonne « aujourd'hui dans le jeu » des planches (photo.gd) : des boîtes.
## Le jeu ne s'en sert plus.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")

const HEN_COLORS: Array[Color] = [Color(0.92, 0.90, 0.84), Color(0.62, 0.36, 0.18), Color(0.22, 0.20, 0.20)]
const DOG_COLORS: Array[Color] = [Color(0.55, 0.40, 0.24), Color(0.20, 0.17, 0.15), Color(0.72, 0.62, 0.45)]
const FISH := {"size": 0.46, "color": Color(0.16, 0.22, 0.22), "belly": Color(0.72, 0.76, 0.78)}
const BIRDS := {
	"gull": {"size": 0.56, "span": 1.35, "body": Color(0.95, 0.95, 0.93), "wing": Color(0.66, 0.70, 0.76), "tip": 0.25,
			"beak": Color(0.95, 0.70, 0.12), "legs": Color(0.90, 0.55, 0.20)},
	"crow": {"size": 0.46, "span": 1.05, "body": Color(0.08, 0.08, 0.10), "wing": Color(0.12, 0.12, 0.16), "tip": 0.6,
			"beak": Color(0.22, 0.20, 0.19), "legs": Color(0.20, 0.17, 0.15)},
	"sparrow": {"size": 0.24, "span": 0.50, "body": Color(0.56, 0.40, 0.24), "wing": Color(0.42, 0.28, 0.17), "tip": 0.6,
			"beak": Color(0.30, 0.22, 0.14), "legs": Color(0.62, 0.45, 0.34)},
	"pigeon": {"size": 0.36, "span": 0.80, "body": Color(0.50, 0.54, 0.64), "wing": Color(0.66, 0.68, 0.76), "tip": 0.35,
			"beak": Color(0.85, 0.80, 0.74), "legs": Color(0.82, 0.35, 0.34)},
}


static func paint() -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.vertex_color_is_srgb = true
	material.roughness = 1.0
	return material


static func fish_mesh() -> ArrayMesh:
	var mb := MeshBuilder.new()
	var back: Color = FISH.color
	var belly: Color = FISH.belly
	var nose := Vector3(0, 0, -0.5)
	var tail := Vector3(0, 0, 0.28)
	var up := Vector3(0, 0.13, -0.08)
	var down := Vector3(0, -0.11, -0.08)
	for side: float in [-1.0, 1.0]:
		var flank := Vector3(side * 0.09, 0, -0.1)
		mb.tri(nose, up, flank, back)
		mb.tri(flank, up, tail, back)
		mb.tri(nose, flank, down, belly)
		mb.tri(flank, tail, down, belly)
	mb.tri(tail, Vector3(0, 0.14, 0.52), Vector3(0, -0.14, 0.52), back)
	var material := paint()
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mb.mesh(material)


## Un oiseau posé, longueur 1, pattes à l'origine, tête vers -z, ailes repliées.
static func body_mesh(entry: Dictionary, material: Material) -> ArrayMesh:
	var mb := MeshBuilder.new()
	var id := Transform3D.IDENTITY
	var coat: Color = entry.body
	var wing: Color = entry.wing
	mb.hexa(id, [Vector3(-0.11, 0.24, -0.24), Vector3(0.11, 0.24, -0.24), Vector3(0.06, 0.32, 0.28), Vector3(-0.06, 0.32, 0.28)],
			[Vector3(-0.16, 0.52, -0.22), Vector3(0.16, 0.52, -0.22), Vector3(0.09, 0.46, 0.28), Vector3(-0.09, 0.46, 0.28)], coat)
	mb.box(id, Vector3(-0.11, 0.46, -0.40), Vector3(0.11, 0.70, -0.18), coat.lightened(0.05))
	mb.hexa(id, [Vector3(-0.05, 0.53, -0.40), Vector3(0.05, 0.53, -0.40), Vector3(0.012, 0.53, -0.56), Vector3(-0.012, 0.53, -0.56)],
			[Vector3(-0.05, 0.61, -0.40), Vector3(0.05, 0.61, -0.40), Vector3(0.012, 0.55, -0.56), Vector3(-0.012, 0.55, -0.56)], entry.beak)
	mb.hexa(id, [Vector3(-0.07, 0.35, 0.26), Vector3(0.07, 0.35, 0.26), Vector3(0.12, 0.38, 0.56), Vector3(-0.12, 0.38, 0.56)],
			[Vector3(-0.07, 0.43, 0.26), Vector3(0.07, 0.43, 0.26), Vector3(0.12, 0.41, 0.56), Vector3(-0.12, 0.41, 0.56)], wing)
	for side: float in [-1.0, 1.0]:
		mb.box(id, Vector3(side * 0.15 - 0.03, 0.34, -0.14), Vector3(side * 0.15 + 0.03, 0.50, 0.30), wing)
		mb.box(id, Vector3(side * 0.12 - 0.025, 0.38, 0.28), Vector3(side * 0.12 + 0.025, 0.45, 0.46), wing.darkened(1.0 - float(entry.tip)))
		mb.box(id, Vector3(side * 0.07 - 0.018, 0.0, -0.02), Vector3(side * 0.07 + 0.018, 0.28, 0.02), entry.legs)
		mb.box(id, Vector3(side * 0.112 - 0.008, 0.58, -0.34), Vector3(side * 0.112 + 0.008, 0.63, -0.29), Color(0.05, 0.04, 0.04))
	return mb.mesh(material)


## Aile déployée d'un côté, longueur 1 ; le bout est plus sombre. La couleur de la sorte
## vient de l'instance.
static func wing_mesh(side: float, material: Material) -> ArrayMesh:
	var mb := MeshBuilder.new()
	var front := [Vector3(0, 0, -0.20), Vector3(0.62, 0, -0.24), Vector3(1.0, 0, 0.02)]
	var back := [Vector3(0, 0, 0.22), Vector3(0.62, 0, 0.14), Vector3(1.0, 0, 0.14)]
	var mirror := Vector3(side, 1, 1)
	for k in 2:
		var shade := Color.WHITE if k == 0 else Color(0.34, 0.34, 0.34)
		var a: Vector3 = front[k] * mirror
		var b: Vector3 = front[k + 1] * mirror
		var c: Vector3 = back[k + 1] * mirror
		var d: Vector3 = back[k] * mirror
		mb.quad(a, b, c, d, shade)
		mb.quad(d, c, b, a, shade)
	return mb.mesh(material)
