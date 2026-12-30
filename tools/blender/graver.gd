extends SceneTree
## Range les modèles et textures de Blender (assets/style, ignoré par le jeu) en ressources que
## Godot lit sans import : assets/decor/*.res. À relancer après chaque script Python.
## godot --headless --path . -s tools/blender/graver.gd [-- --seulement=perso,autels --depuis=<dossier>]

const Hinges := preload("res://src/view/hinges.gd")
const SoftJoints := preload("res://src/view/soft_joints.gd")
const BossFlex := preload("res://src/view/boss_flex.gd")
const BeastFlex := preload("res://src/view/beast_flex.gd")
const Breeds := preload("res://src/creatures/breeds.gd")
const FineMesh := preload("res://tools/blender/maille_fine.gd")
const Decor := preload("res://src/view/decor.gd")
const PackedMesh := preload("res://src/view/packed_mesh.gd")

const FROM := "res://assets/style/"
const TO := "res://assets/decor/"
const PICTURES := "res://assets/decor/images/"
const LARGE := 1024 ## côté à partir duquel une image est compressée (points)
const MODELS := ["nature"]
## Corps, vêtements et armes : une seule surface par pièce, avec des formes allégées pour le lointain.
## « betes » n'est qu'une bête à l'essai, le temps d'une photo (tools/concepts/ia/betes/photos.sh).
const DRESSED := ["betes", "monstres", "gobelins", "perso", "autels",
		# Les trois trolls (tools/concepts/ia/troll/integrer.py), chacun avec sa massue.
		"troll_mousse", "troll_epaves", "troll_clochers", "massue_mousse", "massue_epaves", "massue_clochers",
		# Les boss 22 à 25 (tools/concepts/ia/integrer_boss.py) et les épées des trois chevaliers.
		"sorcier_menhirs", "sorcier_corbeau", "chevalier_gisant", "chevalier_ronces", "chevalier_epees",
		"golem_obsidienne", "dragon_roi", "dragon_aurores", "dragon_colline",
		"epee_gisant", "epee_ronces", "epee_neuvieme",
		"butin", "reliques", # leur butin (tools/concepts/ia/butin/ : armes.py et reliques.py)
		"outils", "postes"] # les gens de métier, ce qu'ils tiennent et leur poste (tools/concepts/ia/habitants/outils.py)
## Familles très détaillées, rangées pour peser le moins possible dans le jeu (le zip Mac est près
## de la limite de GitHub) : maille allégée (_halved), sommets sur 16 bits et côté réduit de leur
## image, rangée en WebP.
const HEAVY := {"troll_mousse": 512, "troll_epaves": 512, "troll_clochers": 512,
		"massue_mousse": 320, "massue_epaves": 320, "massue_clochers": 320}
## Les races de bêtes (src/creatures/breeds.gd) et le côté de leur image : mailles déjà légères,
## rangées par maille_fine.gd, image en WebP (decor.gd la déplie). Leurs sources, trop lourdes pour
## le dépôt, sont refaites par tools/concepts/ia/betes (finir.sh puis integrer.py) et lues avec « --depuis ».
const FINE := {"lapin_garenne": 256, "renard_bruyeres": 384, "cerf_futaies": 512, "sanglier_solitaire": 512,
		"brebis_1": 512, "brebis_2": 512, "brebis_3": 512, "chien_1": 512, "chien_2": 512, "chien_3": 512, # integrer_betes.py
		"loup_gris": 512, "loup_enchaine": 512, "ours_balafre": 640, "ours_pierres": 640,
		"chauve_rousse": 512, "chauve_vampire": 512, "chauve_veilleuse": 512,
		"araignee_roches": 512, "araignee_verre": 512, "mere_oeufs": 640, "mere_voilee": 640, "mere_champignons": 640,
		"poney_colporteur": 704, "poney_mine": 704, "cheval_labours": 768, "cheval_raid": 768,
		"coursier_jarl": 768, "coursier_cimes": 768, "destrier_braise": 768, "destrier_parade": 768}
## Les gens (src/creatures/folk.gd) et le côté de leur image, puis de celle de ce qu'ils tiennent :
## rangés comme les races. Leurs membres plient en douceur (soft_joints.gd). Sources refaites par
## tools/concepts/ia/pnj et tools/concepts/ia/habitants, puis tools/concepts/ia/gens.py.
const FOLK := {"pauvre_pecheur": 768, "pauvre_fagots": 768, "pauvre_veteran": 768, "musicien_vielle": 768,
		"musicien_harpe": 768, "musicien_luth": 768, "habitue_bucheron": 768, "habitue_tricheuse": 768, "habitue_pipe": 768,
		"fermier_semeur": 768, "artisan_pierre": 768, "artisan_souliers": 768, "bourgeois_notaire": 768,
		"bourgeois_armatrice": 768, "bourgeois_elegant": 768, "colporteur_oiseleur": 768, "colporteur_herboriste": 768,
		"marchand_epices": 768, "marchand_fourrures": 768, "marchand_soies": 768,
		"milicien_sergent": 768, "milicien_recrue": 768,
		"soldat_sentinelle": 768, "soldat_arbaletrier": 768,
		"garde_braises": 768, "garde_routier": 768, "seigneur_noir": 768, "bandit_embusque": 768, "bandit_gibet": 768,
		"chef_ronce": 768, "chef_suaire": 768, "naufrageur_feux": 768, "naufrageur_cloche": 768, "naufrageur_requins": 768,
		"maitre_baudroie": 768, "maitre_baleinier": 768, "gobelin_houppe": 768, "gobelin_couteaux": 768,
		"gobelin_champignons": 768, "gobelin_fourchettes": 768, "roi_casserole": 768, "vieille_amanite": 768}
## Les pièces du joueur, qui se choisissent dans « Personnaliser » (src/game/cosmetics.gd), ses armures et ses bottes : leur image et
## son côté. Rangées comme les gens ; leur fiche (.json) dit aussi quelles matières se teignent (_zone). Refaites par
## tools/concepts/ia/armes/jeu_joueur.py et e67 à e72, puis integrer_joueur.py.
const PLAYER := {"habit_brumes_h": 768, "habit_brumes_f": 768, "habit_bourgs_h": 768, "habit_bourgs_f": 768,
		"habit_greves_h": 768, "habit_greves_f": 768,
		"visage_brumes_h": 512, "visage_brumes_f": 512, "visage_bourgs_h": 512, "visage_bourgs_f": 512,
		"visage_greves_h": 512, "visage_greves_f": 512,
		"poils_brumes": 768, "poils_bourgs": 768, "poils_greves": 768,
		"coiffe_brumes": 768, "coiffe_bourgs": 768, "coiffe_greves": 768,
		"pelerine_brumes": 512, "pelerine_bourgs": 512, "pelerine_greves": 512,
		"armure_1": 768, "armure_2": 768, "armure_3": 768, "bottes_1": 384, "bottes_2": 384, "bottes_3": 384}
## Les armes de tous et le butin à ramasser, puis les coffres (tools/concepts/ia/armes/integrer.py), chaque famille sur une
## seule image : rangés comme les gens.
const ARMS := {"armes": 1536, "coffres": 1536}
## Les corps d'une seule pièce qui ne sont pas des gens (tools/concepts/ia/bateaux/mannequin_du_jeu.py) : rangés comme eux, mais
## leurs membres, cousus et liés aux jointures, restent d'un bloc.
const STUFFED := {"mannequin": 768}

## Les poules, les oiseaux et les poissons (src/view/small_beasts.gd), refaits par tools/concepts/ia/fermiers_betes/integrer_betes.py :
## le côté de l'image de chaque sorte, en trois variantes. Leurs formes lointaines sont des pièces à part ; leurs sommets portent déjà
## leur partie et son pli.
const SMALL_BEASTS := {"poule": 384, "mouette": 256, "corneille": 256, "moineau": 256, "pigeon": 256, "poisson": 256}
const VARIANTS := 3
const HELD_SIDE := 256 ## une arme (« <modèle>_arme ») ou un bouclier (« <modèle>_ecu »)
const FINE_QUALITY := 0.85 ## du WebP
## Les boss 22 à 25, les épées des chevaliers et leur butin : rangés comme les races, mais déjà allégés
## par tools/concepts/ia/alleger.py et sans formes lointaines, car on n'en voit qu'un à la fois.
const BOSSES := {"sorcier_menhirs": 896, "sorcier_corbeau": 896, "chevalier_gisant": 896, "chevalier_ronces": 896,
		"chevalier_epees": 896, "golem_obsidienne": 896, "dragon_roi": 896, "dragon_aurores": 896, "dragon_colline": 896,
		"epee_gisant": 512, "epee_ronces": 512, "epee_neuvieme": 512, "butin": 896, "reliques": 896}
const BOSS_QUALITY := 0.6
const SMALL := {"monstres": 512, "outils": 256, "postes": 512} ## petites images : il ne reste que le rocher lancé dans « monstres »
## Matière de Blender -> numéro de zone, écrit dans le rouge des sommets (body_parts.gd, TINTS).
## Les matières « metal… » brillent ; toutes les autres gardent leur couleur peinte ; « lueur… » éclaire.
const ZONES := {"tunique": 1, "galon": 2, "braies": 3, "chaperon": 4, "peau": 5, "cheveux": 6, "metal": 7, "lueur": 8,
		"robe": 1, "tapis": 2, "sabot": 3, "crins": 6}
const HAIR_ZONE := 6
## Pièces du joueur où le motif de la tenue se dessine (vert des sommets) : l'habit et la pèlerine.
const PATTERNED := "_torse"
## Modèles sans image : leurs sommets portent leur creux et leur usure (autels.py).
const CARVED := ["autels"]
const LOD_ANGLES := Vector2(60.0, 25.0) ## réunion et coupure des normales, en degrés
const HEAVY_ANGLE := 90.0 ## réunion des normales quand on allège une maille très détaillée
const HEAVY_NORMAL := 1.0 / 32.0 ## pas d'arrondi de ses normales
const HEAVY_UV := 1.0 / 2048.0 ## et de ses points dans l'image
const HEAVY_FACE := AABB(Vector3(-0.25, 1.28, -0.65), Vector3(0.5, 0.47, 0.4)) ## visage des trolls, dans leurs pièces « _corps »
## Pièces et images qui ne servent plus, par le début de leur nom : le troll et les monstres des grottes
## d'origine, remplacés par les trois trolls et par les races (FINE) ; les gobelins et les tenues que des
## modèles complets ont remplacés (FOLK) ; le butin de boss refait dans « reliques » ; le carquois refait dans « armes » ;
## l'ancien joueur, ses coiffures et son équipement, refaits en pièces à choisir (PLAYER).
const DROPPED: Array[String] = ["troll_corps", "troll_bras", "troll_jambe", "sorcier_corps", "sorcier_bras",
		"sorcier_jambe", "chevalier_corps", "chevalier_bras", "chevalier_jambe", "chauve_souris_", "araignee_",
		"gobelin", "tenue_", "heaume", "capuche", "chapeau_paille", "chapeau_plume", "chapel", "coiffe", "bonnet",
		"beret", "tete_barbe", "lame_sangsue", "lame_givre", "bouclier_3", "carquois",
		"corps", "equipement", "barbe_", "chev_", "moustache", "pan_", "visage_f"]


var _fine := {} ## toutes les familles rangées par maille_fine.gd : FINE, FOLK et ce qu'ils tiennent, PLAYER, ARMS, STUFFED, SMALL_BEASTS
var _whole: Array[String] = [] ## parmi elles, celles de SMALL_BEASTS
var _only: PackedStringArray = [] ## vide : tout
var _from := FROM ## « --depuis » : lire les sources ailleurs que dans assets/style


func _initialize() -> void:
	_fine = FINE.merged(FOLK).merged(PLAYER).merged(ARMS).merged(STUFFED)
	for kind: String in SMALL_BEASTS:
		for k in VARIANTS:
			_whole.append("%s_%d" % [kind, k + 1])
			_fine[_whole[-1]] = SMALL_BEASTS[kind]
	for model: String in FOLK:
		for held: String in ["_arme", "_ecu"]:
			_fine[model + held] = HELD_SIDE
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seulement="):
			_only = arg.get_slice("=", 1).split(",")
		elif arg.begins_with("--depuis="):
			_from = arg.get_slice("=", 1).path_join("")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(PICTURES))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(TO + "corps"))
	for file: String in DirAccess.get_files_at(ProjectSettings.globalize_path(_from)):
		if file.ends_with(".png") and _wanted(file.get_basename()) and not _dropped(file.get_basename(), file):
			_texture(file.get_basename())
	# Seuls les scripts relancés sont rangés : les autres ressources restent telles quelles.
	for model: String in MODELS:
		if FileAccess.file_exists(_from + model + ".glb") and _wanted(model):
			_model(model)
	for model: String in DRESSED + _fine.keys():
		if FileAccess.file_exists(_from + model + ".glb") and _wanted(model):
			_dressed(model)
	quit()


func _wanted(name: String) -> bool:
	return _only.is_empty() or name in _only


## Cette pièce ou cette image ne sert plus ; family : le modèle d'où elle vient.
func _dropped(family: String, name: String) -> bool:
	return not _fine.has(family) and DROPPED.any(func(start: String) -> bool: return name.begins_with(start))


func _texture(name: String) -> void:
	var image := Image.load_from_file(ProjectSettings.globalize_path(_from + name + ".png"))
	var side: int = [HEAVY, _fine, BOSSES, SMALL].reduce(func(found: int, sides: Dictionary) -> int:
			return sides.get(name, found), 0)
	if side > 0:
		image.resize(side, side, Image.INTERPOLATE_LANCZOS)
	if side > 0 and side < LARGE:
		var quality := BOSS_QUALITY if BOSSES.has(name) else FINE_QUALITY
		print(name, " ", image.get_size(), " ", error_string(Decor.pack_picture(image, quality, PICTURES + name + ".res")))
		return
	# Les grandes images, photos ou peintes, restent compressées dans la carte graphique : six
	# fois moins de mémoire, sans différence visible. Les petites gardent chaque pixel.
	var error := OK
	if image.get_width() >= LARGE:
		image.generate_mipmaps()
		image.compress(Image.COMPRESS_S3TC)
		error = Decor.pack_blocks(image, PICTURES + name + ".res")
	else:
		error = Decor.pack_picture(image, Decor.EXACT, PICTURES + name + ".res")
	print(name, " ", image.get_size(), " ", error_string(error))


## Un fichier par objet ; le nom de chaque surface est celui de sa matière (decor.gd).
func _model(name: String) -> void:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	doc.append_from_file(ProjectSettings.globalize_path(_from + name + ".glb"), state)
	var scene := doc.generate_scene(state)
	for node: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh := ArrayMesh.new()
		for k in node.mesh.get_surface_count():
			var arrays: Array = node.mesh.surface_get_arrays(k)
			arrays[Mesh.ARRAY_TANGENT] = null
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			var material: Material = node.mesh.surface_get_material(k)
			mesh.surface_set_name(k, material.resource_name if material != null else name)
		var file := String(node.name)
		var tris := 0
		for k in mesh.get_surface_count():
			@warning_ignore("integer_division")
			tris += mesh.surface_get_array_index_len(k) / 3
		print(file, " ", tris, " ", error_string(ResourceSaver.save(mesh, TO + file + ".res", ResourceSaver.FLAG_COMPRESS)))
	scene.free()


func _scene(name: String) -> Node:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	doc.append_from_file(ProjectSettings.globalize_path(_from + name + ".glb"), state)
	return doc.generate_scene(state)


func _dressed(name: String) -> void:
	var scene := _scene(name)
	var card := ProjectSettings.globalize_path(_from + name + ".json")
	var joints := SoftJoints.joints_of(card)
	var dyed := _dyed(card) if PLAYER.has(name) else {}
	var soft := FOLK.has(name) or PLAYER.has(name) # des membres et des étoffes qui plient en douceur
	for node: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		var piece := String(node.name)
		if _dropped(name, piece):
			continue
		var tool := SurfaceTool.new()
		tool.begin(Mesh.PRIMITIVE_TRIANGLES)
		var corners := 0
		var mesh := node.mesh
		for k in mesh.get_surface_count():
			var arrays := mesh.surface_get_arrays(k)
			var zone := _zone(mesh.surface_get_material(k), dyed)
			if soft:
				arrays = SoftJoints.refined(arrays, piece.trim_prefix(name), mesh.surface_get_material(k).resource_name)
			var patterned := not dyed.is_empty() and piece.trim_prefix(name).begins_with(PATTERNED)
			var color := Color(zone / 8.0, 1.0 if patterned else 0.0, 0.0)
			if soft and SoftJoints.is_stiff(mesh.surface_get_material(k).resource_name):
				color.g = SoftJoints.STIFF_MARK
			var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var worn: PackedColorArray = arrays[Mesh.ARRAY_COLOR] if name in CARVED or name in _whole else PackedColorArray()
			# Coudes et genoux (hinges.gd) : poids de pliage dans le bleu et l'alpha.
			var bends := SoftJoints.weights(arrays, piece.trim_prefix(name), mesh.surface_get_material(k).resource_name, joints) \
					if soft else Hinges.weights(arrays, piece, mesh.surface_get_material(k).resource_name)
			var supple := BossFlex.weights(at, index, piece) # taille, tête et étoffes des boss, au même endroit
			# Ce que porte une queue de crins la suit (beast_flex.gd) : noté dans le vert.
			var trailing := BeastFlex.worn_on_tail(Breeds.kind_of(name), at, index) \
					if piece.ends_with(BossFlex.TORSO) and zone != HAIR_ZONE else PackedByteArray()
			for i in index:
				if not worn.is_empty():
					color = Color(color.r, worn[i].g, worn[i].b)
				if not trailing.is_empty():
					color.g = trailing[i]
				tool.set_color(BossFlex.painted(color, supple[i]) if not supple.is_empty() \
						else color if bends.is_empty() else Hinges.painted(color, bends[i]))
				tool.set_normal(arrays[Mesh.ARRAY_NORMAL][i])
				tool.set_uv(arrays[Mesh.ARRAY_TEX_UV][i])
				tool.add_vertex(at[i])
			corners += index.size()
		if corners > 0:
			_save(tool, piece, corners, name)
	scene.free()


## Les trolls sont très détaillés : la première forme allégée que Godot tire de leur maille (à peu
## près la moitié des triangles) devient la maille elle-même, et les sommets sans emploi sont retirés.
## Le visage (HEAVY_FACE) reste entier, sinon les yeux se ferment et les dents tombent ; la couture
## ne s'ouvre pas, parce que Godot garde les bords d'une maille qu'il allège.
func _halved(arrays: Array, faced: bool) -> Array:
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var face := PackedInt32Array()
	var rest := PackedInt32Array()
	for t in range(0, index.size(), 3):
		if faced and HEAVY_FACE.has_point(at[index[t]]) and HEAVY_FACE.has_point(at[index[t + 1]]) \
				and HEAVY_FACE.has_point(at[index[t + 2]]):
			face.append_array(index.slice(t, t + 3))
		else:
			rest.append_array(index.slice(t, t + 3))
	var other := arrays.duplicate()
	other[Mesh.ARRAY_INDEX] = rest
	var light := ImporterMesh.new()
	light.add_surface(Mesh.PRIMITIVE_TRIANGLES, other)
	light.generate_lods(HEAVY_ANGLE, LOD_ANGLES.y, [])
	if light.get_surface_lod_count(0) == 0:
		return arrays
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var colors := PackedColorArray()
	var joined := PackedInt32Array()
	for part: Array in [[light.get_surface_arrays(0), light.get_surface_lod_indices(0, 0)], [arrays, face]]:
		var from: Array = part[0]
		var place := {}
		for i: int in part[1]:
			if not place.has(i):
				place[i] = vertices.size()
				vertices.append(from[Mesh.ARRAY_VERTEX][i])
				# Valeurs arrondies, invisible à l'œil : le zip les tasse bien mieux.
				normals.append((from[Mesh.ARRAY_NORMAL][i] as Vector3).snappedf(HEAVY_NORMAL).normalized())
				uvs.append((from[Mesh.ARRAY_TEX_UV][i] as Vector2).snappedf(HEAVY_UV))
				colors.append(from[Mesh.ARRAY_COLOR][i])
			joined.append(place[i])
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	out[Mesh.ARRAY_VERTEX] = vertices
	out[Mesh.ARRAY_NORMAL] = normals
	out[Mesh.ARRAY_TEX_UV] = uvs
	out[Mesh.ARRAY_COLOR] = colors
	out[Mesh.ARRAY_INDEX] = joined
	return out


func _save(st: SurfaceTool, file: String, corners: int, material: String) -> void:
	st.index()
	var arrays := st.commit_to_arrays()
	var path := TO + "corps/" + file + ".res"
	if _fine.has(material) or BOSSES.has(material):
		var fine := FineMesh.build(arrays, material, [] if BOSSES.has(material) or material in _whole else FineMesh.BEASTS if FINE.has(material) else FineMesh.PEOPLE)
		print(file, " ", FineMesh.counts(fine), " ", error_string(ResourceSaver.save(PackedMesh.pack(fine), path)))
		return
	if HEAVY.has(material):
		arrays = _halved(arrays, file.ends_with("_corps"))
		corners = arrays[Mesh.ARRAY_INDEX].size()
	var light := ImporterMesh.new()
	light.add_surface(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, null, material,
			Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES if HEAVY.has(material) else 0)
	if not HEAVY.has(material): # pas de formes lointaines pour les trolls : ils pèseraient dans le zip
		light.generate_lods(LOD_ANGLES.x, LOD_ANGLES.y, [])
	@warning_ignore("integer_division")
	print(file, " ", corners / 3, ", formes allégées : ", light.get_surface_lod_count(0), " ",
			error_string(ResourceSaver.save(PackedMesh.pack(light.get_mesh()), path)))


## dyed : les zones propres au modèle, qui passent avant celles de tous.
func _zone(material: Material, dyed := {}) -> int:
	for zones: Dictionary in [dyed, ZONES]:
		for key: String in zones:
			if material.resource_name.begins_with(key):
				return int(zones[key])
	return 0


## Les zones teintées d'une fiche : début du nom d'une matière -> numéro, du plus précis au plus vague.
func _dyed(path: String) -> Dictionary:
	var card: Variant = JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
	var zones: Dictionary = card.get("zones", {}) if card is Dictionary else {}
	var starts := zones.keys()
	starts.sort_custom(func(a: String, b: String) -> bool: return a.length() > b.length())
	var out := {}
	for start: String in starts:
		out[start] = zones[start]
	return out
