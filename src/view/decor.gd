extends RefCounted
## Le décor peint : modèles et textures faits dans Blender (tools/blender), rangés dans
## assets/decor par tools/blender/graver.gd. Une matière ou un modèle = une entrée ci-dessous.

const LeafShader := preload("res://shaders/leaves.gdshader")
const MODELS := "res://assets/decor/%s.res"
const PICTURES := "res://assets/decor/images/%s.res"

## Matières des arbres et des rochers (leaves.gdshader) : « skin » est l'image, le reste les
## réglages du shader (voir leaf_card.gdshaderinc). « puff » à 0 : surface pleine.
const LEAVES := {
	"ecorce": {"skin": "ecorce", "puff": 0.0},
	"roche": {"skin": "rocher", "puff": 0.0, "still": true},
	"chene": {"skin": "feuilles", "heart": Vector3(0, 4.2, 0), "through": Vector3(0.18, 0.22, 0.07)},
	"sapin": {"skin": "aiguilles", "heart": Vector3(0, 3.6, 0), "puff": 0.55, "through": Vector3(0.12, 0.18, 0.10)},
	# La campagne (countryside_view.gd) : les mêmes images, d'autres teintes.
	"chene_roux": {"skin": "feuilles", "heart": Vector3(0, 4.2, 0), "through": Vector3(0.24, 0.12, 0.04),
			"tint": Vector3(2.5, 0.78, 0.35)},
	"chene_jaune": {"skin": "feuilles", "heart": Vector3(0, 4.2, 0), "through": Vector3(0.28, 0.22, 0.05),
			"tint": Vector3(2.5, 1.55, 0.35)},
	"pommier": {"skin": "feuilles", "heart": Vector3(0, 2.9, 0), "through": Vector3(0.18, 0.22, 0.07)},
	"chene_geant": {"skin": "feuilles", "heart": Vector3(0, 19.0, 0), "depth_reach": 9.0,
			"through": Vector3(0.10, 0.15, 0.05), "tint": Vector3(0.70, 0.82, 0.68)},
	"palmier": {"skin": "palme", "heart": Vector3(1.3, 4.8, 0), "puff": 0.4, "through": Vector3(0.18, 0.24, 0.08)},
}
## Le buisson (bush_leaves.gdshader).
const BUSH := {"skin": "feuilles", "heart": Vector3(0, 0.5, 0), "depth_reach": 1.5, "puff": 0.8,
		"tint": Vector3(0.82, 0.92, 0.80), "through": Vector3(0.14, 0.18, 0.06)}
## Le cœur plein du buisson, sous les feuilles.
const BUSH_CORE := {"skin": "feuilles", "heart": Vector3(0, 0.5, 0), "depth_reach": 3.0, "solid": 1.0,
		"tint": Vector3(0.62, 0.72, 0.60)}
## Arbres du jeu -> modèle de près, à moyenne distance, et matière de leurs feuilles.
const TREES := {
	"oak": {"near": "chene", "far": "chene_loin", "leaf": "chene"},
	"pine": {"near": "sapin", "far": "sapin_loin", "leaf": "sapin"},
	"palm": {"near": "palmier", "far": "palmier", "leaf": "palmier"},
	"rock": {"near": "rocher", "far": "rocher", "leaf": "roche"},
}
## Images lues par les shaders du sol et des murs : réglage du shader -> image.
const GROUND := {"grass_skin": "herbe_sol", "earth_skin": "terre", "rock_skin": "roche",
		"stone_skin": "pierre", "noise_map": "bruit"}
const WALLS := {"wood": "bois", "stone": "pierre", "tiles": "tuiles", "plaster": "enduit", "straw": "chaume", "dirt": "terre"}
const BLADES := {"noise_map": "bruit"}


static func picture(name: String) -> Texture2D:
	return load(PICTURES % name)


## Donne à une matière les images et réglages d'une table ci-dessus.
static func dress(material: ShaderMaterial, table: Dictionary) -> void:
	for key: String in table:
		if key != "still":
			material.set_shader_parameter(key, picture(table[key]) if table[key] is String else table[key])


## Une copie du modèle, avec ses matières : nom de surface -> matière.
static func model(name: String, materials: Dictionary) -> ArrayMesh:
	var mesh: ArrayMesh = (load(MODELS % name) as ArrayMesh).duplicate()
	for k in mesh.get_surface_count():
		mesh.surface_set_material(k, materials.get(mesh.surface_get_name(k)))
	return mesh


## Toutes les matières d'arbres : nom de LEAVES -> matière.
static func leaves() -> Dictionary:
	var out := {}
	for name: String in LEAVES:
		var material := ShaderMaterial.new()
		material.shader = LeafShader
		dress(material, LEAVES[name])
		out[name] = material
	return out


## Un arbre ou un rocher ; materials : celles de leaves().
static func tree(kind: String, far: bool, materials: Dictionary) -> ArrayMesh:
	var entry: Dictionary = TREES[kind]
	var leaf: Material = materials[entry.leaf]
	return model(entry.far if far else entry.near, {"ecorce": materials.ecorce, "roche": materials.roche,
			"feuilles": leaf, "aiguilles": leaf, "palme": leaf})
