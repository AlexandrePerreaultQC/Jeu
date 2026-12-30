extends RefCounted
## Les corps peints : leurs pièces, rangées par graver.gd dans assets/decor/corps, et la matière qui les peint, dans les couleurs
## d'une tenue pour un joueur. Chaque pièce dit dans quelle image elle est peinte (painted_in). Apparence seule.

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
## Les pièces d'équipement faites pour la droite, dont la gauche est toujours le miroir (fin de leur nom).
const PAIRED: Array[String] = ["_epaule", "_canon", "_tassette", "_jambiere", "_tige", "_pied", "_ailes_bras"]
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
const AS_PAINTED := Color(1.0 / 1.85, 1.0 / 1.85, 1.0 / 1.85) ## teinture qui laisse l'image telle quelle (body.gdshader)
const MOTIF_SIZE := 256 ## côté de l'image d'un motif, en points
const CREST_SIZE := Vector2i(160, 192) ## image d'un blason, en points
const CREST_EDGE := Color(0.08, 0.06, 0.05)
const CREST_FIELD := 0.87 ## le champ de l'écu, dans son bord

static var _cache := {}


static func piece(name: String, size := 1.0) -> ArrayMesh:
	if name == "":
		return null
	var key := name if size == 1.0 else "%s x%s" % [name, size]
	if not _cache.has(key): # gardée : sinon relue du disque dès que plus personne ne la porte
		var file: Resource = load(FOLDER % name)
		_cache[key] = file if file is ArrayMesh else PackedMesh.build(PackedMesh.resized(PackedMesh.spread(file), size))
	return _cache[key]


## La pièce d'un membre. owner : début du nom des pièces de son modèle ; name : « bras_d », « poing_g »… Une pièce gauche absente
## est le miroir de la droite.
static func limb(owner: String, name: String) -> ArrayMesh:
	if not LEFT.has(name) or has_piece(owner + name):
		return piece(owner + name)
	if ENDS.has(name) and has_piece(owner + ENDS[name]):
		return null
	return mirrored(owner + LEFT[name])


## Le miroir d'une pièce de droite.
static func mirrored(right: String) -> ArrayMesh:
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
		if PAIRED.any(func(end: String) -> bool: return right.ends_with(end)):
			out.append(MIRROR + right)
	return out


static func has_piece(name: String) -> bool:
	return _cache.get(name) != null or ResourceLoader.exists(FOLDER % name)


## L'image dans laquelle une pièce est peinte.
static func painted_in(mesh: ArrayMesh) -> String:
	return mesh.surface_get_name(0)


## La matière de ce qui a sa propre image. colors : clés de BASE (les autres gardent leur valeur) ; pattern : clé de Cosmetics.PATTERNS.
static func own_paint(colors: Dictionary, picture: String, pattern := "uni") -> ShaderMaterial:
	return _painted(colors, pattern, picture)


## La matière d'une pièce du joueur (player_kit.gd). sewn : le blason qui y est cousu, {} sans : « crest », sa clé dans
## Cosmetics.CRESTS ; « way », -1 devant, 1 dans le dos ; « at », son milieu et sa demi-taille (m) ; « over », voir body_paint.gdshaderinc.
static func worn_paint(colors: Dictionary, picture: String, pattern := "uni", sewn := {}) -> ShaderMaterial:
	return _painted(colors, pattern, picture, true, sewn)


## La matière d'une personne (src/creatures/folk.gd) : tout est peint, son image suit l'affichage.
static func folk_paint(model: String) -> ShaderMaterial:
	return _painted({}, "uni", model, true)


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


static func _painted(colors: Dictionary, pattern: String, picture: String, person := false, sewn := {}) -> ShaderMaterial:
	var all := BASE.duplicate()
	all.merge(colors, true)
	var key := "%s/%s/%s/%s" % [all.values().map(func(c: Color) -> String: return c.to_html(false)), pattern, picture, sewn.get("crest", "")]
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
		if not sewn.is_empty():
			material.set_shader_parameter("crest", crest_picture(sewn.crest))
			for part: String in ["way", "at", "over"]:
				material.set_shader_parameter("crest_" + part, sewn[part])
		_cache[key] = material
	return _cache[key]


## Les couleurs d'une apparence de cosmetics.gd : tenue, capuchon, peau et cheveux.
static func look_colors(look: Dictionary) -> Dictionary:
	var colors := outfit_colors(Cosmetics.OUTFITS[look.outfit])
	colors.hood = Cosmetics.HOODS[look.hood].get("color", colors.hood)
	colors.skin = Cosmetics.skin_color(look)
	colors.hair = Cosmetics.HAIR_COLORS[look.hair_color].color
	return colors


## Les couleurs d'une tenue de cosmetics.gd.
static func outfit_colors(outfit: Dictionary) -> Dictionary:
	return {"tunic": outfit.tunic, "trim": outfit.trim, "hood": outfit.get("hood", outfit.tunic)}


## Un motif (Cosmetics.PATTERNS : x de -1 à 1, y de 0 à 1), blanc sur noir. Comme les blasons, dessiné en double, puis réduit.
static func _motif(pattern: String) -> ImageTexture:
	var key := "motif/" + pattern
	if not _cache.has(key):
		var image := Image.create(MOTIF_SIZE * 2, MOTIF_SIZE * 2, false, Image.FORMAT_L8)
		for shape: Array in Cosmetics.PATTERNS[pattern]:
			_fill(image, shape.map(func(p: Vector2) -> Vector2: return Vector2(p.x, p.y * 2.0 - 1.0)), 1.0, Color.WHITE)
		image.resize(MOTIF_SIZE, MOTIF_SIZE, Image.INTERPOLATE_BILINEAR)
		_cache[key] = ImageTexture.create_from_image(image)
	return _cache[key]


## Un blason (Cosmetics.CRESTS, sauf « Sans blason »), écu compris, sur fond transparent, aux bords lisses.
static func crest_picture(crest: String) -> ImageTexture:
	var key := "blason/" + crest
	if not _cache.has(key):
		var entry: Dictionary = Cosmetics.CRESTS[crest]
		var image := Image.create(CREST_SIZE.x * 2, CREST_SIZE.y * 2, false, Image.FORMAT_RGBA8)
		image.fill(Color(CREST_EDGE, 0.0))
		_fill(image, Cosmetics.ESCUTCHEON, 1.0, CREST_EDGE)
		_fill(image, Cosmetics.ESCUTCHEON, CREST_FIELD, entry.field)
		for shape: Array in entry.shapes:
			_fill(image, shape, CREST_FIELD * 0.86, entry.ink)
		image.resize(CREST_SIZE.x, CREST_SIZE.y, Image.INTERPOLATE_BILINEAR)
		image.generate_mipmaps()
		_cache[key] = ImageTexture.create_from_image(image)
	return _cache[key]


## Remplit un polygone (points de -1 à 1, y vers le haut, réduit de grow) ligne par ligne.
static func _fill(image: Image, shape: Array, grow: float, color: Color) -> void:
	var half := Vector2(image.get_size()) * 0.5
	var points := shape.map(func(p: Vector2) -> Vector2: return half + Vector2(p.x, -p.y) * half * grow)
	for y in image.get_height():
		var cuts := PackedFloat32Array()
		for k in points.size():
			var a: Vector2 = points[k]
			var b: Vector2 = points[(k + 1) % points.size()]
			if (a.y <= y + 0.5) != (b.y <= y + 0.5):
				cuts.append(lerpf(a.x, b.x, (y + 0.5 - a.y) / (b.y - a.y)))
		cuts.sort()
		for k in range(0, cuts.size() - 1, 2):
			image.fill_rect(Rect2i(roundi(cuts[k]), y, roundi(cuts[k + 1]) - roundi(cuts[k]), 1), color)


## L'équipement porté : sa place sur le corps (body_rig.gd) -> la fin du nom de sa pièce ; son modèle est « armure_2 », « bottes_1 »…
## selon son niveau, qui est aussi le nom de son image. Une pièce qu'un niveau n'a pas ne se porte pas.
const ARMOR := {"torso": "_torse", "waist": "_bas", "head": "_tete", "shoulder": "_epaule", "arm": "_canon", "thigh": "_tassette",
		"shin": "_jambiere"}
const BOOTS := {"boot": "_tige", "foot": "_pied"}
const LEVELS := 3


## left : la pièce du côté gauche.
static func armor(part: String, level: int, left := false) -> ArrayMesh:
	return _geared("armure_%d" % mini(level, LEVELS) + str(ARMOR[part]), left) if level > 0 else null


static func boot(part: String, level: int, left := false) -> ArrayMesh:
	return _geared("bottes_%d" % mini(level, LEVELS) + str(BOOTS[part]), left) if level > 0 else null


static func _geared(name: String, left: bool) -> ArrayMesh:
	if not has_piece(name):
		return null
	return mirrored(name) if left else piece(name)
