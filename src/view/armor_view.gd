extends RefCounted
## L'armure portée, ajoutée par-dessus le corps : la même pour le joueur, les bots et les
## autres. Une entrée de STYLES par niveau ; la couleur est celle de l'objet au sol
## (LootView.ARMOR_COLORS). Chaque pièce est une maille à poser sur son os.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const LootView := preload("res://src/view/loot_view.gd")

## pauldron : [demi-largeur, hauteur] des épaulières ; studs : clous ; tassets : plaques de
## hanche ; bracers : canons d'avant-bras ; greaves : jambières ; nasal, neck, cheeks :
## nez, couvre-nuque et joues du casque ; crest : hauteur du cimier (couleur du porteur).
const STYLES: Array[Dictionary] = [
	{"pauldron": [0.12, 0.11], "studs": true, "tassets": false, "bracers": false, "greaves": false,
			"nasal": false, "neck": false, "cheeks": false, "crest": 0.0},
	{"pauldron": [0.15, 0.15], "studs": false, "tassets": true, "bracers": true, "greaves": false,
			"nasal": true, "neck": true, "cheeks": false, "crest": 0.09},
	{"pauldron": [0.17, 0.18], "studs": false, "tassets": true, "bracers": true, "greaves": true,
			"nasal": true, "neck": true, "cheeks": true, "crest": 0.22},
]
const PARTS: Array[String] = ["torso", "head", "arm", "shin"]

static var _cache := {}


## Maille d'une pièce, null sans armure ou si ce niveau n'a pas la pièce. Repères : buste
## et tête dans celui du modèle, bras à l'épaule, jambière au genou.
static func mesh(part: String, level: int, accent: Color, shoulder_x := 0.36) -> ArrayMesh:
	if level <= 0:
		return null
	var key := "%s%d%s%.2f" % [part, mini(level, 3), accent.to_html(), shoulder_x]
	if not _cache.has(key):
		var mb := MeshBuilder.new()
		add(mb, Transform3D.IDENTITY, part, level, accent, shoulder_x)
		_cache[key] = null if mb.is_empty() else mb.mesh(LootView.material())
	return _cache[key]


## La même pièce ajoutée à une maille en construction (silhouette lointaine).
static func add(mb: MeshBuilder, xf: Transform3D, part: String, level: int, accent: Color,
		shoulder_x := 0.36) -> void:
	if level <= 0:
		return
	var lv := mini(level, 3)
	var style: Dictionary = STYLES[lv - 1]
	var color: Color = LootView.ARMOR_COLORS[lv - 1]
	var dark := color.darkened(0.3)
	match part:
		"torso":
			_torso(mb, xf, style, color, dark, shoulder_x)
		"head":
			_head(mb, xf, style, color, dark, accent)
		"arm":
			if style.bracers:
				mb.box(xf, Vector3(-0.092, -0.45, -0.102), Vector3(0.092, -0.25, 0.102), color)
				mb.box(xf, Vector3(-0.1, -0.29, -0.11), Vector3(0.1, -0.25, 0.11), dark)
		"shin":
			if style.greaves:
				mb.box(xf, Vector3(-0.125, -0.34, -0.205), Vector3(0.125, -0.08, -0.04), color)
				mb.box(xf, Vector3(-0.09, -0.08, -0.175), Vector3(0.09, 0.06, -0.09), dark)


static func _torso(mb: MeshBuilder, xf: Transform3D, style: Dictionary, color: Color,
		dark: Color, shoulder_x: float) -> void:
	# Plastron et dossière, évasés vers les épaules.
	mb.hexa(xf, [Vector3(-0.27, 0.93, -0.185), Vector3(0.27, 0.93, -0.185), Vector3(0.27, 0.93, 0.185), Vector3(-0.27, 0.93, 0.185)],
			[Vector3(-0.305, 1.44, -0.2), Vector3(0.305, 1.44, -0.2), Vector3(0.305, 1.44, 0.2), Vector3(-0.305, 1.44, 0.2)], color)
	mb.box(xf, Vector3(-0.28, 0.90, -0.2), Vector3(0.28, 0.96, 0.2), dark)
	mb.box(xf, Vector3(-0.2, 1.41, -0.19), Vector3(0.2, 1.47, 0.19), dark) # col
	mb.box(xf, Vector3(-0.025, 0.96, -0.215), Vector3(0.025, 1.40, 0.215), dark) # arête
	if style.studs:
		for x: float in [-0.19, 0.19]:
			for y: float in [1.06, 1.2, 1.34]:
				mb.box(xf, Vector3(x - 0.022, y - 0.022, -0.22), Vector3(x + 0.022, y + 0.022, 0.22), LootView.IRON)
	var half: float = style.pauldron[0]
	var high: float = style.pauldron[1]
	for side: float in [-1.0, 1.0]:
		var x := side * (shoulder_x + 0.01)
		# Épaulière à pans : large en bas, étroite en haut.
		mb.hexa(xf, [Vector3(x - half, 1.36, -0.17), Vector3(x + half, 1.36, -0.17), Vector3(x + half, 1.36, 0.17), Vector3(x - half, 1.36, 0.17)],
				[Vector3(x - half * 0.6, 1.36 + high, -0.1), Vector3(x + half * 0.6, 1.36 + high, -0.1),
				Vector3(x + half * 0.6, 1.36 + high, 0.1), Vector3(x - half * 0.6, 1.36 + high, 0.1)], color)
		mb.box(xf, Vector3(x - half - 0.01, 1.33, -0.18), Vector3(x + half + 0.01, 1.37, 0.18), dark)
		if style.tassets:
			mb.box(xf, Vector3(side * 0.29 - 0.055, 0.66, -0.17), Vector3(side * 0.29 + 0.055, 0.88, 0.17), color)
			mb.box(xf, Vector3(side * 0.29 - 0.06, 0.66, -0.175), Vector3(side * 0.29 + 0.06, 0.70, 0.175), dark)


## Casque : il couvre aussi le capuchon du joueur, sans cacher les yeux.
static func _head(mb: MeshBuilder, xf: Transform3D, style: Dictionary, color: Color, dark: Color,
		accent: Color) -> void:
	mb.box(xf, Vector3(-0.2, 1.69, -0.19), Vector3(0.2, 1.75, 0.225), dark)
	mb.hexa(xf, [Vector3(-0.19, 1.75, -0.18), Vector3(0.19, 1.75, -0.18), Vector3(0.19, 1.75, 0.215), Vector3(-0.19, 1.75, 0.215)],
			[Vector3(-0.09, 1.9, -0.09), Vector3(0.09, 1.9, -0.09), Vector3(0.09, 1.9, 0.11), Vector3(-0.09, 1.9, 0.11)], color)
	if style.nasal:
		mb.box(xf, Vector3(-0.025, 1.56, -0.205), Vector3(0.025, 1.73, -0.18), color)
	if style.neck:
		mb.box(xf, Vector3(-0.2, 1.50, 0.14), Vector3(0.2, 1.70, 0.235), color)
		mb.box(xf, Vector3(-0.205, 1.50, 0.14), Vector3(0.205, 1.54, 0.24), dark)
	if style.cheeks:
		for side: float in [-1.0, 1.0]:
			mb.box(xf, Vector3(side * 0.18 - 0.02, 1.50, -0.14), Vector3(side * 0.18 + 0.02, 1.70, 0.14), color)
	var crest: float = style.crest
	if crest > 0.0:
		mb.box(xf, Vector3(-0.03, 1.88, -0.12), Vector3(0.03, 1.9 + crest, 0.16), accent)
