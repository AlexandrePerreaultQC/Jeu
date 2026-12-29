extends RefCounted
## Les bottes des silhouettes lointaines (fighter_view.gd) ; de près : body_parts.gd.
## Une entrée de STYLES par niveau.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")

## color : la couleur moyenne de la botte vue de près ; top : hauteur de la tige (depuis le genou) ; cap : bout ferré ;
## wings : ailerons à la cheville.
const STYLES: Array[Dictionary] = [
	{"color": Color(0.25, 0.20, 0.15), "top": -0.13, "cap": false, "wings": false},
	{"color": Color(0.28, 0.27, 0.26), "top": -0.13, "cap": true, "wings": false},
	{"color": Color(0.30, 0.31, 0.30), "top": -0.13, "cap": true, "wings": true},
]

## Ajoute une botte (repère du genou : semelle à -0,41, pointe vers -Z).
static func add(mb: MeshBuilder, xf: Transform3D, level: int) -> void:
	if level <= 0:
		return
	var style: Dictionary = STYLES[mini(level, STYLES.size()) - 1]
	var color: Color = style.color
	var dark := color.darkened(0.35)
	var top: float = style.top
	mb.box(xf, Vector3(-0.108, -0.415, -0.195), Vector3(0.108, -0.33, 0.11), color) # pied
	mb.box(xf, Vector3(-0.112, -0.33, -0.095), Vector3(0.112, top, 0.115), color) # tige
	mb.box(xf, Vector3(-0.122, top - 0.035, -0.105), Vector3(0.122, top + 0.015, 0.125), dark)
	mb.box(xf, Vector3(-0.115, -0.425, -0.2), Vector3(0.115, -0.40, 0.115), dark) # semelle
	if style.cap:
		mb.box(xf, Vector3(-0.113, -0.40, -0.205), Vector3(0.113, -0.325, -0.14), dark)
	if style.wings:
		for side: float in [-1.0, 1.0]:
			for k in 3:
				mb.box(xf, Vector3(side * 0.13 - 0.018, -0.30 + k * 0.055, 0.02),
						Vector3(side * 0.13 + 0.018, -0.265 + k * 0.055, 0.14 + k * 0.05),
						Color(0.97, 0.96, 0.90))
