extends RefCounted
## Le décor peint : modèles et textures faits dans Blender (tools/blender), rangés dans
## assets/decor par tools/blender/graver.gd. Une matière ou un modèle = une entrée ci-dessous.

const LeafShader := preload("res://shaders/leaves.gdshader")
const Weave := preload("res://src/view/weave.gd")
const MODELS := "res://assets/decor/%s.res"
const PICTURES := "res://assets/decor/images/%s.res"
const WEBP := "webp" ## donnée d'une image rangée par pack_picture()
const BLOCKS := "blocs" ## d'une grande image rangée par pack_blocks()
const EXACT := 1.0 ## qualité d'une image rangée sans perte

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


static var _unfolded := {}       ## nom -> image dépliée
static var _people: Array[String] = [] ## parmi elles, celles des personnes
static var _people_part := 1.0
static var _lock := Mutex.new()


## person : l'image d'une personne (folk.gd), dont la taille suit l'affichage (size_people).
static func picture(name: String, person := false) -> Texture2D:
	var file: Resource = load(PICTURES % name)
	return file if file is Texture2D else _unfold(name, file, person)


## Part de leur côté que gardent les images des personnes, selon l'affichage (display_settings.gd,
## « people_pictures »). Celles déjà dépliées changent sur place : les matières gardent la même image.
static func size_people(part: float) -> void:
	_lock.lock()
	if part != _people_part:
		_people_part = part
		for name in _people:
			(_unfolded[name] as ImageTexture).set_image(_read(load(PICTURES % name), part))
	_lock.unlock()


## Range une image en WebP, sans ses versions réduites : _unfold les refait. quality : de 0 à 1 ; EXACT garde chaque
## point. Pour graver.gd.
static func pack_picture(image: Image, quality: float, path: String) -> Error:
	var file := Resource.new()
	file.set_meta(WEBP, image.save_webp_to_buffer(quality != EXACT, quality))
	return ResourceSaver.save(file, path)


## Rangée par pack_picture() avec EXACT ? Un WebP sans perte le dit dans son en-tête.
static func is_exact(file: Resource) -> bool:
	return file.has_meta(WEBP) and (file.get_meta(WEBP) as PackedByteArray).slice(12, 16).get_string_from_ascii() == "VP8L"


## Range une grande image que la carte graphique garde compressée (S3TC, avec ses versions réduites) : la même au
## point près, un quart plus légère que dans une ressource ordinaire.
static func pack_blocks(image: Image, path: String) -> Error:
	var bytes := image.get_data()
	var block := 8 if image.get_format() in [Image.FORMAT_DXT1, Image.FORMAT_RGTC_R] else 16 # octets d'un bloc de quatre points sur quatre
	var whole := bytes.compress(FileAccess.COMPRESSION_ZSTD)
	var ranked := Weave.apart(bytes, block).compress(FileAccess.COMPRESSION_ZSTD)
	var file := Resource.new()
	file.set_meta(BLOCKS, {"wide": image.get_width(), "high": image.get_height(), "format": image.get_format(), "size": bytes.size(),
			"ranks": block if ranked.size() < whole.size() else 0, "bytes": ranked if ranked.size() < whole.size() else whole})
	return ResourceSaver.save(file, path)


static func _unfold(name: String, file: Resource, person: bool) -> Texture2D:
	_lock.lock() # la carte se peint dans un autre fil
	if not _unfolded.has(name): # gardée : la déplier prend quelques millisecondes
		_unfolded[name] = ImageTexture.create_from_image(_read(file, _people_part if person else 1.0))
		if person:
			_people.append(name)
	var out: Texture2D = _unfolded[name]
	_lock.unlock()
	return out


static func _read(file: Resource, part: float) -> Image:
	if file.has_meta(BLOCKS):
		return _read_blocks(file.get_meta(BLOCKS))
	var image := Image.new()
	image.load_webp_from_buffer(file.get_meta(WEBP))
	if part < 1.0:
		image.resize(int(image.get_width() * part), int(image.get_height() * part), Image.INTERPOLATE_BILINEAR)
	image.generate_mipmaps()
	return image


static func _read_blocks(data: Dictionary) -> Image:
	var bytes: PackedByteArray = data.bytes.decompress(data.size, FileAccess.COMPRESSION_ZSTD)
	if data.ranks > 0:
		bytes = Weave.together(bytes, data.size / data.ranks, data.ranks)
	return Image.create_from_data(data.wide, data.high, true, data.format, bytes)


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
