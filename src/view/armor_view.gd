extends RefCounted
## L'armure portée, ajoutée par-dessus le corps : la même pour le joueur, les bots et les
## autres. Une entrée de STYLES par niveau ; la couleur est celle de l'objet au sol
## (LootView.ARMOR_COLORS). Chaque pièce est une maille à poser sur son os.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const LootView := preload("res://src/view/loot_view.gd")
const BodyMesh := preload("res://src/view/body_mesh.gd")

## Formes, en tranches comme celles de body_mesh.gd : [hauteur, demi-largeur, demi-profondeur,
## décalage en z]. Le devant reste plat à 0,20 m : les blasons s'y posent.
const PLATE: Array = [[0.93, 0.262, 0.182, 0.0], [1.06, 0.278, 0.190, 0.0], [1.28, 0.312, 0.200, 0.0],
		[1.40, 0.305, 0.198, 0.0], [1.455, 0.262, 0.178, 0.0]]
const WAIST: Array = [[0.90, 0.275, 0.196, 0.0], [0.96, 0.270, 0.192, 0.0]]
const COLLAR: Array = [[1.42, 0.20, 0.182, 0.0], [1.485, 0.165, 0.150, 0.0]]
const TASSET: Array = [[0.655, 0.068, 0.172, 0.0], [0.77, 0.060, 0.176, 0.0], [0.89, 0.040, 0.150, 0.0]]
const BRACER: Array = [[-0.45, 0.074, 0.082, 0.0], [-0.33, 0.092, 0.102, 0.0], [-0.25, 0.096, 0.106, 0.0]]
const BRACER_RIM: Array = [[-0.285, 0.101, 0.111, 0.0], [-0.24, 0.106, 0.116, 0.0]]
const GREAVE: Array = [[-0.34, 0.104, 0.120, -0.002], [-0.20, 0.128, 0.146, -0.002], [-0.09, 0.118, 0.134, -0.002]]
const KNEE_CAP: Array = [[-0.10, 0.104, 0.080, -0.075], [-0.01, 0.112, 0.092, -0.080], [0.07, 0.060, 0.050, -0.070]]
const HELM: Array = [[1.74, 0.198, 0.200, 0.018], [1.81, 0.178, 0.182, 0.016], [1.875, 0.120, 0.125, 0.012],
		[1.905, 0.045, 0.050, 0.010]]
const HELM_RIM: Array = [[1.69, 0.208, 0.212, 0.018], [1.755, 0.204, 0.206, 0.018]]
const NAPE: Array = [[1.50, 0.215, 0.050, 0.205], [1.71, 0.196, 0.045, 0.178]]
const FLAT := 0.82   ## part plate du plastron avant le pan coupé
const SHADE := 0.22  ## ce que le métal fonce vers le bas de chaque pièce
const LAMES := 2     ## lames superposées de l'épaulière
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
				BodyMesh.loft(mb, xf, BRACER, color, true, false, BodyMesh.CHAMFER, SHADE)
				BodyMesh.loft(mb, xf, BRACER_RIM, dark)
		"shin":
			if style.greaves:
				BodyMesh.loft(mb, xf, GREAVE, color, true, true, BodyMesh.CHAMFER, SHADE)
				BodyMesh.loft(mb, xf, KNEE_CAP, color.lightened(0.12), true, true, BodyMesh.CHAMFER, SHADE)


static func _torso(mb: MeshBuilder, xf: Transform3D, style: Dictionary, color: Color,
		dark: Color, shoulder_x: float) -> void:
	# Plastron et dossière, bombés vers les épaules.
	BodyMesh.loft(mb, xf, PLATE, color, false, true, FLAT, SHADE)
	BodyMesh.loft(mb, xf, WAIST, dark, true, true, FLAT)
	BodyMesh.loft(mb, xf, COLLAR, dark, false, true)
	mb.box(xf, Vector3(-0.018, 0.96, -0.209), Vector3(0.018, 1.41, 0.209), dark) # arête
	if style.studs:
		for x: float in [-0.19, 0.19]:
			for y: float in [1.06, 1.2, 1.34]:
				mb.box(xf, Vector3(x - 0.022, y - 0.022, -0.22), Vector3(x + 0.022, y + 0.022, 0.22), LootView.IRON)
	var half: float = style.pauldron[0]
	var high: float = style.pauldron[1]
	for side: float in [-1.0, 1.0]:
		var x := side * (shoulder_x + 0.01)
		# Épaulière : des lames qui se chevauchent, bordées de sombre.
		for k in LAMES:
			var low := 1.35 - 0.055 * (LAMES - 1 - k)
			var grow := 1.0 - 0.10 * (LAMES - 1 - k)
			var top := 1.36 + high if k == LAMES - 1 else low + 0.09
			BodyMesh.loft(mb, Transform3D(xf.basis, xf * Vector3(x, 0, 0)), [[low, half * grow, 0.172 * grow, 0.0],
					[lerpf(low, top, 0.55), half * grow * 0.93, 0.155 * grow, 0.0], [top, half * 0.5, 0.085, 0.0]],
					color.lightened(0.07 * k), true, true, BodyMesh.CHAMFER, SHADE)
			BodyMesh.loft(mb, Transform3D(xf.basis, xf * Vector3(x, 0, 0)), [[low - 0.008, half * grow + 0.007, 0.179 * grow, 0.0],
					[low + 0.02, half * grow + 0.005, 0.177 * grow, 0.0]], dark, true, false)
		if style.tassets:
			var hip := Transform3D(xf.basis, xf * Vector3(side * 0.285, 0, 0))
			BodyMesh.loft(mb, hip, TASSET, color, true, true, BodyMesh.CHAMFER, SHADE)


## Casque : il couvre aussi le capuchon du joueur, sans cacher les yeux.
static func _head(mb: MeshBuilder, xf: Transform3D, style: Dictionary, color: Color, dark: Color,
		accent: Color) -> void:
	BodyMesh.loft(mb, xf, HELM_RIM, dark, true, true, 0.72)
	BodyMesh.loft(mb, xf, HELM, color, false, true, 0.68, SHADE)
	if style.nasal:
		mb.box(xf, Vector3(-0.025, 1.56, -0.205), Vector3(0.025, 1.73, -0.18), color)
	if style.neck:
		BodyMesh.loft(mb, xf, NAPE, color, true, false, 0.7, SHADE)
	if style.cheeks:
		for side: float in [-1.0, 1.0]:
			mb.box(xf, Vector3(side * 0.18 - 0.02, 1.50, -0.14), Vector3(side * 0.18 + 0.02, 1.70, 0.14), color)
	var crest: float = style.crest
	if crest > 0.0:
		# Cimier en brosse, plus haut devant, qui retombe vers la nuque.
		var up := 1.9 + crest
		mb.hexa(xf, [Vector3(-0.026, 1.83, -0.15), Vector3(0.026, 1.83, -0.15), Vector3(0.026, 1.80, 0.20), Vector3(-0.026, 1.80, 0.20)],
				[Vector3(-0.016, up, -0.13), Vector3(0.016, up, -0.13), Vector3(0.016, up - crest * 0.45, 0.24), Vector3(-0.016, up - crest * 0.45, 0.24)], accent)
