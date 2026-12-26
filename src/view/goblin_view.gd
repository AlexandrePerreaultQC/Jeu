extends "res://src/view/resident_view.gd"
## Un gobelin : les gestes d'un combattant sur un corps à lui, petit et voûté : grosse tête
## basse, longues oreilles tombantes, nez en lame, bras trop longs et pieds nus. Peint comme
## les autres (tools/blender/gobelins.py). Sa tenue (creature_catalog.gd « look ») : skin,
## tunic, hat (« none », « rag », « pot », « bones »).

const ATLAS := "gobelins"
## Ses bras sont plus longs : le coude sous l'épaule, la poignée sous le coude.
const ELBOW := Vector3(0.0, -0.28, 0.0)
const GRIP := Vector3(0.0, -0.33, -0.02)
## Coiffures du catalogue ; « extras » : ce qui vient avec, sur le buste (le chef).
const HEADGEAR := {
	"none": {"hat": "gobelin_crete", "extras": []},
	"rag": {"hat": "gobelin_chiffon", "extras": []},
	"pot": {"hat": "gobelin_marmite", "extras": []},
	"bones": {"hat": "gobelin_couronne", "extras": ["gobelin_chef"]},
}
## Silhouette du lointain : hauteurs et demi-largeurs du corps, position de la tête.
const FAR_BODY: Array = [[0.62, 0.22, 0.19, 0.0], [0.90, 0.26, 0.23, -0.03], [1.30, 0.27, 0.17, 0.03], [1.48, 0.11, 0.09, 0.0]]
const FAR_HEAD := Vector3(0.0, 1.49, -0.12)


func _kit() -> Dictionary:
	var worn: Dictionary = HEADGEAR[_hat]
	var extras: Array = worn.extras.duplicate()
	if _quiver:
		extras.append("carquois")
	return {"torso": "gobelin_torse", "torso_armored": "gobelin_torse", "head": "gobelin_tete",
			"head_armored": "gobelin_tete", "hat": worn.hat, "extras": extras, "atlas": ATLAS,
			"elbow": ELBOW, "hand": GRIP, "left_fist": false}


func _build() -> void:
	_colors["skin"] = Catalog.KINDS[_kind].look.skin
	super._build()


## Son armure compte au jeu mais ne se dessine pas : aucune pièce n'est à sa taille.
func _set_armor(level: int) -> void:
	armor = level
	_rig.wear(0, 0)
	_far.mesh = _dress("far", _add_far)


func _add_far(mb: MeshBuilder) -> void:
	var skin: Color = Catalog.KINDS[_kind].look.skin
	BodyMesh.loft(mb, Transform3D.IDENTITY, FAR_BODY, _tunic)
	mb.blob(FAR_HEAD, Vector3(0.23, 0.18, 0.21), skin)
	for side: float in [-1.0, 1.0]:
		mb.tri(FAR_HEAD + Vector3(side * 0.18, 0.09, 0), FAR_HEAD + Vector3(side * 0.56, -0.06, 0.1),
				FAR_HEAD + Vector3(side * 0.18, -0.07, 0), skin)
		mb.tri(FAR_HEAD + Vector3(side * 0.18, 0.09, 0), FAR_HEAD + Vector3(side * 0.18, -0.07, 0),
				FAR_HEAD + Vector3(side * 0.56, -0.06, 0.1), skin)
		mb.box(Transform3D.IDENTITY, Vector3(side * 0.115 - 0.07, 0.0, -0.08), Vector3(side * 0.115 + 0.07, 0.72, 0.07), skin.darkened(0.15))
		mb.box(Transform3D.IDENTITY, Vector3(side * 0.34 - 0.055, 0.74, -0.06), Vector3(side * 0.34 + 0.055, 1.40, 0.06), skin)
