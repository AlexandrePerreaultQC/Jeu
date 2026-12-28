extends RefCounted
## Les corps peints : pièces faites dans Blender (tools/blender/corps.py et equipement.py),
## rangées par graver.gd dans assets/decor/corps, et la matière qui leur donne les couleurs
## d'une tenue. Les mêmes pour le joueur, les bots et les habitants. Apparence seule.

const Decor := preload("res://src/view/decor.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const BodyShader := preload("res://shaders/body.gdshader")
const PackedMesh := preload("res://src/view/packed_mesh.gd")
const Looks := preload("res://src/view/breed_looks.gd")
const FOLDER := "res://assets/decor/corps/%s.res"

## Articulations, dans le repère du modèle : épaule et hanche droites, taille, nuque ; puis coude
## et poignée de l'arme sous l'épaule, genou sous la hanche, cheville sous le genou.
const SHOULDER := Vector3(0.305, 1.375, 0.0)
const HIP := Vector3(0.115, 0.82, 0.0)
const KNEE := Vector3(0.0, -0.41, 0.0)
const HAND := Vector3(0.0, -0.53, -0.03)
const ELBOW := Vector3(0.0, -0.265, 0.0)
const ANKLE := Vector3(0.0, -0.335, 0.0)
const ANKLE_HEIGHT := 0.077 ## de la semelle à la cheville
const WAIST := Vector3(0.0, 0.93, 0.0)
const NECK := Vector3(0.0, 1.47, 0.01)
const LOWER := "_bas" ## fin du nom des bas de vêtement, qui suivent le bassin (graver.gd)
## Les pièces d'un membre gauche, et celle de droite dont elle est le miroir quand un modèle n'en a pas à lui.
const LEFT := {"bras_g": "bras_d", "avant_bras_g": "avant_bras_d", "cuisse_g": "cuisse_d", "tibia_g": "tibia_d",
		"pied_g": "pied_d", "poing_g": "poing"}
## Le bout d'un membre va avec lui : un membre gauche bien à lui, livré sans son bout, n'en a pas
## (main ouverte sculptée avec l'avant-bras, jambe de bois).
const ENDS := {"poing_g": "avant_bras_g", "pied_g": "tibia_g"}
const MIRROR := "miroir/" ## début du nom, dans _cache, d'une pièce gauche tirée de la droite

## Zones teintées, dans l'ordre des numéros de graver.gd (0 et 7 : couleurs peintes).
const TINTS: Array[String] = ["", "tunic", "trim", "cloth", "hood", "skin", "hair", ""]
const BASE := {"tunic": Color(0.55, 0.16, 0.13), "trim": Color(0.68, 0.54, 0.29), "cloth": Color(0.31, 0.29, 0.25),
		"hood": Color(0.15, 0.37, 0.40), "skin": Color(0.77, 0.56, 0.43), "hair": Color(0.33, 0.21, 0.12)}
## Les pièces peintes dans leur image à elles (perso.py).
const PERSON_PIECES: Array[String] = ["visage_f", "chev_longs", "chev_queue", "chev_tresses", "chev_crete",
		"pan_longs", "pan_queue", "pan_tresses", "visage_orc", "visage_orc_f", "visage_elfe", "visage_elfe_f", "barbe_courte", "barbe_longue", "moustache"]
const RUG := Color(0.55, 0.20, 0.14) ## tapis de selle ordinaire
const AS_PAINTED := Color(1.0 / 1.85, 1.0 / 1.85, 1.0 / 1.85) ## teinture qui laisse l'image telle quelle (body.gdshader)
const MOTIF_SIZE := 64 ## côté de l'image d'un motif, en points

static var _cache := {}


static func piece(name: String) -> ArrayMesh:
	if name == "":
		return null
	if not _cache.has(name): # gardée : sinon relue du disque dès que plus personne ne la porte
		var file: Resource = load(FOLDER % name)
		_cache[name] = file if file is ArrayMesh else PackedMesh.unpack(file)
	return _cache[name]


## La pièce d'un membre. owner : début du nom des pièces de son modèle (vide : le voyageur) ; name :
## « bras_d », « poing_g »… Une pièce gauche absente est le miroir de la droite.
static func limb(owner: String, name: String) -> ArrayMesh:
	if not LEFT.has(name) or has_piece(owner + name):
		return piece(owner + name)
	if ENDS.has(name) and has_piece(owner + ENDS[name]):
		return null
	var right: String = owner + LEFT[name]
	if not _cache.has(MIRROR + right):
		_cache[MIRROR + right] = PackedMesh.build(PackedMesh.mirrored(PackedMesh.spread(load(FOLDER % right))))
	return _cache[MIRROR + right]


## Déplie d'avance toutes les pièces, sur tous les cœurs : derrière l'écran de chargement (warmup.gd)
## plutôt qu'au milieu d'un combat.
static func prepare() -> void:
	var all := {}
	for file in ResourceLoader.list_directory(FOLDER.get_base_dir()):
		if file.get_extension() == "res":
			all[file.get_basename()] = true
	var names: Array[String] = [] # leurs clés dans _cache
	var files: Array[Resource] = []
	for name: String in all.keys() + _mirrors(all):
		if not _cache.has(name):
			names.append(name)
			files.append(load(FOLDER % name.trim_prefix(MIRROR)))
	if names.is_empty():
		return
	var parts: Array[Dictionary] = []
	parts.resize(names.size())
	var task := WorkerThreadPool.add_group_task(func(k: int) -> void:
		if files[k] is not ArrayMesh:
			parts[k] = PackedMesh.spread(files[k])
			if names[k].begins_with(MIRROR):
				parts[k] = PackedMesh.mirrored(parts[k]), names.size(), -1, true)
	WorkerThreadPool.wait_for_group_task_completion(task)
	for k in names.size():
		_cache[names[k]] = files[k] if files[k] is ArrayMesh else PackedMesh.build(parts[k])


## Les pièces gauches à tirer d'une droite parmi toutes ces pièces.
static func _mirrors(all: Dictionary) -> Array[String]:
	var out: Array[String] = []
	for right: String in all:
		for left: String in LEFT:
			var owner := right.trim_suffix("_" + LEFT[left]) + "_"
			if owner + LEFT[left] == right and not all.has(owner + left) \
					and not all.has(owner + ENDS.get(left, " ")) and not (MIRROR + right) in out:
				out.append(MIRROR + right)
	return out


static func has_piece(name: String) -> bool:
	return _cache.get(name) != null or ResourceLoader.exists(FOLDER % name)


## La matière d'une tenue. colors : clés de BASE (les autres gardent leur valeur) ; pattern :
## clé de Cosmetics.PATTERNS ; worn : pour l'équipement (equipement.py) au lieu du corps.
static func paint(colors: Dictionary, pattern := "uni", worn := false) -> ShaderMaterial:
	return _painted(colors, pattern, "equipement" if worn else "corps")


## La même chose pour ce qui a sa propre image : un modèle complet, une arme.
static func own_paint(colors: Dictionary, picture: String, pattern := "uni") -> ShaderMaterial:
	return _painted(colors, pattern, picture)


## La matière d'une personne (src/creatures/folk.gd) : tout est peint, son image suit l'affichage.
static func folk_paint(model: String) -> ShaderMaterial:
	return _painted({}, "uni", model, true)


## La matière d'une bête (betes.py) : robe, crins et tapis aux couleurs de sa forme.
static func beast_paint(shape: Dictionary) -> ShaderMaterial:
	return _painted({"tunic": shape.coat, "hair": shape.get("mane", shape.coat), "trim": shape.get("cloth", RUG)}, "uni", "betes")


## La matière d'une bête faite par le code, sans image : ses couleurs sont dans ses sommets (sheep_mesh.gd).
static func plain_paint() -> ShaderMaterial:
	if not _cache.has("plain"):
		var material := ShaderMaterial.new()
		material.shader = BodyShader
		material.set_shader_parameter("plain", true)
		_cache.plain = material
	return _cache.plain


## La matière d'une race (src/creatures/breeds.gd), à sa propre image. dye : une robe de
## cosmetics.gd ; ses couleurs remplacent celles de la robe et des crins peints, sans leurs nuances
## ni leurs marques.
static func breed_paint(model: String, dye := {}) -> ShaderMaterial:
	var look := Looks.of(model)
	var worn := dye.has("coat") and look.has("robe")
	var coat: Color = dye.coat if worn else AS_PAINTED
	var material := _painted({"tunic": coat, "cloth": coat, "hair": dye.mane if worn else AS_PAINTED}, "uni", model)
	if look.has("glow"):
		material.set_shader_parameter("glow", look.glow)
	if worn:
		material.set_shader_parameter("robe_mean", _vector(look.robe))
		material.set_shader_parameter("crins_mean", _vector(look.crins))
		material.set_shader_parameter("hoof", look.hoof)
	return material


static func _vector(color: Color) -> Vector3:
	return Vector3(color.r, color.g, color.b)


static func _painted(colors: Dictionary, pattern: String, picture: String, person := false) -> ShaderMaterial:
	var all := BASE.duplicate()
	all.merge(colors, true)
	var key := "%s/%s/%s" % [all.values().map(func(c: Color) -> String: return c.to_html(false)), pattern, picture]
	if not _cache.has(key):
		var material := ShaderMaterial.new()
		material.shader = BodyShader
		material.set_shader_parameter("skin", Decor.picture(picture, person))
		var tints := PackedVector3Array()
		for tint in TINTS:
			var c: Color = all.get(tint, Color.WHITE)
			tints.append(Vector3(c.r, c.g, c.b))
		material.set_shader_parameter("tints", tints)
		var shapes: Array = Cosmetics.PATTERNS[pattern]
		material.set_shader_parameter("patterned", not shapes.is_empty())
		if not shapes.is_empty():
			material.set_shader_parameter("motif", _motif(pattern))
		_cache[key] = material
	return _cache[key]


## La matière des pièces de la personnalisation (perso.py) : peau et cheveux.
static func person_paint(colors: Dictionary) -> ShaderMaterial:
	return _painted(colors, "uni", "perso")


## Les couleurs d'une apparence de cosmetics.gd : tenue, chaperon, peau et cheveux.
static func look_colors(look: Dictionary) -> Dictionary:
	var colors := outfit_colors(Cosmetics.OUTFITS[look.outfit])
	colors.hood = Cosmetics.HOODS[look.hood].get("color", colors.hood)
	colors.skin = Cosmetics.skin_color(look)
	colors.hair = Cosmetics.HAIR_COLORS[look.hair_color].color
	return colors


## Les couleurs d'une tenue de cosmetics.gd.
static func outfit_colors(outfit: Dictionary) -> Dictionary:
	return {"tunic": outfit.tunic, "trim": outfit.trim, "hood": outfit.get("hood", outfit.tunic)}


## Dessine un motif (polygones de Cosmetics.PATTERNS) dans une petite image.
static func _motif(pattern: String) -> ImageTexture:
	var key := "motif/" + pattern
	if not _cache.has(key):
		var image := Image.create(MOTIF_SIZE, MOTIF_SIZE, false, Image.FORMAT_L8)
		for y in MOTIF_SIZE:
			for x in MOTIF_SIZE:
				var p := Vector2((x + 0.5) / MOTIF_SIZE * 2.0 - 1.0, 1.0 - (y + 0.5) / MOTIF_SIZE)
				for shape: Array in Cosmetics.PATTERNS[pattern]:
					if Geometry2D.is_point_in_polygon(p, PackedVector2Array(shape)):
						image.set_pixel(x, y, Color.WHITE)
		_cache[key] = ImageTexture.create_from_image(image)
	return _cache[key]


## L'équipement porté : pièces par niveau (0 : aucune). Ajouter un niveau = une colonne.
const ARMOR := {
	"torso": ["", "armure_1", "armure_2", "armure_3"],
	"waist": ["", "", "armure_2_bas", "armure_3_bas"],
	"head": ["", "casque_1", "casque_2", "casque_3"],
	"arm": ["", "", "canon_2", "canon_3"],
	"shin": ["", "", "", "jambiere_3"],
}
const BOOTS: Array[String] = ["", "botte_1", "botte_2", "botte_3"]


static func armor(part: String, level: int) -> ArrayMesh:
	return piece(ARMOR[part][clampi(level, 0, 3)])


## foot : le pied au lieu de la tige.
static func boot(level: int, foot := false) -> ArrayMesh:
	var name := BOOTS[clampi(level, 0, 3)]
	return piece("pied_" + name if foot and name != "" else name)
