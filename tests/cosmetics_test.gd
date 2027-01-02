extends "res://tests/creatures_test.gd"
## Personnalisation : données, fichier, serveur, affichage et écran de choix.
## godot --headless --path . -s tests/cosmetics_test.gd -- --seed=1

const Cosmetics := preload("res://src/game/cosmetics.gd")
const LocalLink := preload("res://src/net/local_link.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const ResidentView := preload("res://src/view/resident_view.gd")
const CosmeticMesh := preload("res://src/view/cosmetic_mesh.gd")
const Wardrobe := preload("res://src/ui/wardrobe.gd")
const Body := preload("res://src/view/body_parts.gd")
const Kit := preload("res://src/view/player_kit.gd")

const FILE := "user://apparence_essai.json"
const LIMBS := ["torse", "bassin", "bras_d", "avant_bras_d", "cuisse_d", "tibia_d", "pied_d", "poing", "poing_g"]


func _tests() -> void:
	_test_data()
	_test_pieces()
	_test_shields()
	_test_readable()
	_test_file()
	_test_network()
	_test_views()
	_test_wardrobe()
	_test_locked()


func _test_shields() -> void:
	for key: String in Cosmetics.CRESTS:
		for level in [1, 2, 3]:
			var mesh := CosmeticMesh.shield(level, key)
			if not Cosmetics.CRESTS[key].has("shapes"):
				_check(mesh.get_surface_count() == 1, "sans blason, le bouclier garde ses ornements")
				continue
			var plate: PackedVector3Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
			var index: PackedInt32Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX]
			var front: float = -CosmeticMesh.ON_SHIELD[level - 1].out
			var hidden := 0
			for i in index:
				if plate[i].z < front:
					hidden += 1
			_check(hidden == 0 and not index.is_empty(), "bouclier %d, %s : rien devant le blason" % [level, key])


func _test_data() -> void:
	var base := Cosmetics.default_look()
	_check(Cosmetics.decode(Cosmetics.encode(base)) == base, "aller-retour du texte")
	for bad: Variant in ["", "x/y/z", "azur", 12, null, {"a": 1}, "azur/".repeat(60)]:
		var look := Cosmetics.decode(bad)
		_check(Cosmetics.clean(look) == look and look.size() == Cosmetics.SLOTS.size(), "apparence assainie : %s" % [bad])
	var partial := base.duplicate()
	partial.merge({"outfit": "azur", "horse": "noire"}, true)
	_check(Cosmetics.decode("azur/inconnu/noire") == partial, "seul l'inconnu reprend la base")
	_check(Cosmetics.encode(_filled()).length() < Cosmetics.MAX_CODE, "le texte le plus long tient")
	var shown: Array = Cosmetics.COLUMNS[0] + Cosmetics.COLUMNS[1]
	shown.sort()
	var keys := Cosmetics.SLOTS.map(func(slot: Dictionary) -> String: return slot.key)
	keys.sort()
	_check(shown == keys, "chaque choix a sa place à l'écran, et une seule : %s" % [shown])
	var team := Cosmetics.decode(Cosmetics.team_dress("azur/tour/noire/femme/brune/nue/tresses/roux/aucune/neige",
			"ivoire/lune/grise/homme/claire/chaperon/courts/noir/pleine/nuit"))
	_check(team.outfit == "ivoire" and team.hood == "nuit" and team.body == "femme" and team.hair == "tresses",
			"tenue d'équipe : les couleurs changent, pas la personne")
	for key: String in Cosmetics.OUTFITS:
		_check(Cosmetics.PATTERNS.has(Cosmetics.OUTFITS[key].pattern), "motif inconnu : %s" % key)
	for name: String in Cosmetics.PATTERNS:
		for shape: Array in Cosmetics.PATTERNS[name]:
			_check(not Geometry2D.triangulate_polygon(PackedVector2Array(shape)).is_empty(), "motif %s" % name)
	for key: String in Cosmetics.CRESTS:
		for shape: Array in Cosmetics.CRESTS[key].get("shapes", []):
			_check(not Geometry2D.triangulate_polygon(PackedVector2Array(shape)).is_empty(), "blason %s" % key)
		_check((_sewn(Kit.paint(Body.piece(Kit.habit(base) + "_torse"), {}, "torso", "uni", key)) == null) == not Cosmetics.CRESTS[key].has("shapes"),
				"image du blason %s" % key)
	var seen := {}
	for id in range(1, 51):
		var look := Cosmetics.random_look(7, id)
		_check(look == Cosmetics.random_look(7, id) and Cosmetics.clean(look) == look, "bot %d" % id)
		seen[look.outfit] = true
	_check(seen.size() >= 6, "tenues des bots trop peu variées : %d" % seen.size())


## Chaque choix a toutes ses pièces, pour les deux silhouettes, tête nue, sous un capuchon et sous chaque casque.
func _test_pieces() -> void:
	var missing := {}
	var need := func(name: String, why: String) -> void:
		if name != "" and not Body.has_piece(name):
			missing[name] = why
	for body: String in Cosmetics.BODIES:
		var base := Cosmetics.default_look()
		base.body = body
		var looks: Array[Dictionary] = []
		for key: String in ["face", "garb", "bag", "hair"]:
			for value: String in Cosmetics.slot_of(key).table:
				looks.append(base.merged({key: value}, true))
		for face: String in Cosmetics.FACES:
			for beard: String in Cosmetics.BEARDS:
				looks.append(base.merged({"face": face, "beard": beard}, true))
		for people: String in Cosmetics.PEOPLES:
			looks.append(base.merged({"people": people}, true))
		for one in looks:
			need.call(Kit.head(one), "tête")
			for limb: String in LIMBS:
				need.call("%s_%s" % [Kit.habit(one), limb], "habit")
			for head: String in Cosmetics.HEADS:
				var look: Dictionary = one.merged({"head": head}, true)
				for armor in Body.LEVELS + 1:
					var worn := Kit.worn(look, armor)
					for place: String in worn:
						need.call(worn[place], place)
					var hooded: bool = armor == 0 and Cosmetics.HEADS[head].has("make")
					_check((worn.hood != "") == hooded and (worn.cape != "") == hooded, "capuchon et pèlerine vont ensemble, jamais sous un casque")
					_check(worn.bag != "", "le sac reste toujours au dos")
					_check(Kit.back(look, armor) > 0.25 and Kit.back(look, armor) < 0.45, "l'arme rangée pend derrière le sac")
	_check(missing.is_empty(), "pièces absentes : %s" % missing)


## L'image du blason cousu sur cette matière, ou null.
func _sewn(paint: Material) -> Texture2D:
	return (paint as ShaderMaterial).get_shader_parameter("crest")


## Le choix le plus long de chaque table.
func _filled() -> Dictionary:
	var look := {}
	for slot in Cosmetics.SLOTS:
		for key: String in slot.table:
			if not look.has(slot.key) or key.length() > (look[slot.key] as String).length():
				look[slot.key] = key
	return look


## Une tenue ne doit se confondre ni avec un habitant ni avec l'allié, ni se fondre dans
## le décor.
func _test_readable() -> void:
	var gap := func(a: Color, b: Color) -> float:
		return Vector3(a.r - b.r, a.g - b.g, a.b - b.b).length()
	var worn := {} # modèle d'habitant -> la couleur de son buste
	for kind: String in Folk.LOOKS:
		for line: Dictionary in Folk.of(kind):
			worn[line.model] = _chest_color(line.model)
	for key: String in Cosmetics.OUTFITS:
		var tunic: Color = Cosmetics.OUTFITS[key].tunic
		_check(gap.call(tunic, Rules.ALLY_COLOR) > 0.4, "%s trop proche du rose de l'allié" % key)
		_check(tunic.s >= 0.55 or tunic.v >= 0.8, "%s trop terne" % key)
		for model: String in worn:
			_check(gap.call(tunic, worn[model]) > 0.1, "%s trop proche de %s" % [key, model])


## La couleur moyenne du buste d'un habitant, telle que son image la peint.
func _chest_color(model: String) -> Color:
	var arrays := Body.piece(model + "_torse").surface_get_arrays(0)
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var picture: Image = (Body.folk_paint(model).get_shader_parameter("skin") as Texture2D).get_image()
	if picture.is_compressed():
		picture.decompress()
	var size := Vector2(picture.get_size() - Vector2i.ONE)
	var sum := Color(0, 0, 0, 0)
	for t in range(0, index.size(), 3):
		var area := (at[index[t + 1]] - at[index[t]]).cross(at[index[t + 2]] - at[index[t]]).length()
		var spot := ((uv[index[t]] + uv[index[t + 1]] + uv[index[t + 2]]) / 3.0).clamp(Vector2.ZERO, Vector2.ONE)
		sum += Color(picture.get_pixelv(Vector2i(spot * size)), 1.0) * area
	return sum / sum.a


func _test_file() -> void:
	var look := Cosmetics.clean({"outfit": "lagon", "crest": "lune", "horse": "grise", "body": "femme"})
	Cosmetics.save_look(look, FILE)
	_check(Cosmetics.load_look(FILE) == look, "relu : %s" % [Cosmetics.load_look(FILE)])
	for bad: String in ["", "{", "[1]", "{\"outfit\": 3, \"crest\": \"zzz\"}"]:
		var file := FileAccess.open(FILE, FileAccess.WRITE)
		file.store_string(bad)
		file.close()
		_check(Cosmetics.load_look(FILE) == Cosmetics.default_look(), "fichier abîmé : %s" % bad)
	DirAccess.remove_absolute(FILE)
	_check(Cosmetics.load_look(FILE) == Cosmetics.default_look(), "fichier absent")
	var first := Cosmetics.first_look(FILE)
	_check(first == Cosmetics.allowed(first), "premier personnage : rien de verrouillé")
	_check(Cosmetics.first_look(FILE) == first, "premier personnage gardé")
	Cosmetics.save_look(look, FILE)
	_check(Cosmetics.first_look(FILE) == look, "un choix déjà fait reste")
	DirAccess.remove_absolute(FILE)


func _test_network() -> void:
	var server := MatchServer.new()
	server.start(_data, 5, 2, "duo")
	var draw := server.sim.rng.state
	var mine := {1: Cosmetics.encode(Cosmetics.decode("azur/tour/noire/femme/brune/nue/tresses/roux")),
			2: Cosmetics.encode(Cosmetics.decode("ivoire/lune/grise"))}
	var clients: Array = []
	for id in [1, 2]:
		var client := MatchClient.new()
		client.setup(LocalLink.new(server, id), _data)
		client.my_look = mine[id]
		clients.append(client)
	for turn in 3:
		for client in clients:
			client.update(0.1)
	for client in clients:
		_check(client.looks.size() == server.sim.fighters.size(), "apparence de tous reçue")
		_check(client.looks[1] == mine[1] and client.looks[2] == mine[2],
				"choix des joueurs transmis : %s, %s" % [client.looks[1], client.looks[2]])
		_check(client.looks[3] == Cosmetics.encode(Cosmetics.random_look(5, 3)), "tenue d'un bot")
	server.receive(1, {"k": "look", "v": "or/aucun/noire"})
	_check(server.looks[1] == mine[1], "l'apparence change en pleine partie")
	for bad: Variant in [{"k": "look"}, {"k": "look", "v": 3}, {"k": "look", "v": "x".repeat(5000)}]:
		server.receive(2, bad)
	_check(server.looks[2] == mine[2] and server.sim.rng.state == draw,
			"message invalide, ou hasard de la partie touché")


func _test_views() -> void:
	var view := FighterView.new()
	root.add_child(view)
	view.setup({"id": 3, "look": "azur/tour/noire", "armor": 0})
	var rig: Node3D = view._rig
	var tower := _sewn(view._torso.material_override)
	_check(tower != null and view._tunic == Cosmetics.OUTFITS.azur.tunic, "tenue et blason portés")
	_check(_sewn(rig.over.bag[0].material_override) == tower, "le même blason sur le sac")
	view.apply({"armor": 2})
	var plate: MeshInstance3D = rig.gear.torso[0]
	_check(plate.mesh == Body.armor("torso", 2) and _sewn(plate.material_override) == tower,
			"avec l'armure, le blason passe devant le plastron")
	# L'armure reste visible : le blason est bien plus petit que le plastron.
	_check(2.0 * (plate.material_override.get_shader_parameter("crest_at") as Vector4).z < 0.3, "blason trop large")
	view.set_look("azur/tour/noire", true)
	_check(view._tunic == Cosmetics.OUTFITS.azur.tunic and view._trim == Cosmetics.OUTFITS.azur.trim,
			"l'allié porte la tenue qu'il a choisie")
	view.set_look("azur/tour/noire/femme/ebene/nue/tresses/blond/aucune/neige/humain/greves/bourgs/panier")
	view.apply({"armor": 0})
	_check(rig.head.mesh == Body.piece("visage_greves_f_tete") and rig.over.hood[0].mesh == null and rig.over.cape[0].mesh == null
			and rig.over.hair[0].mesh == Body.piece("poils_brumes_tete_tresses_f") and rig.torso.mesh == Body.piece("habit_bourgs_f_torse")
			and rig.over.bag[0].mesh == Body.piece("coiffe_greves_sac"), "silhouette, visage, tête nue, coiffure, habit et sac portés")
	_check(rig.over.wings[0].mesh != null and rig.over.wings[0].mesh != rig.over.wings[1].mesh, "ses ailes d'épaule, une de chaque côté")
	view.apply({"armor": 2})
	_check(rig.over.hair[0].mesh == Body.piece("poils_brumes_tete_tresses_f_pend") and rig.over.wings[0].mesh == null,
			"sous le casque, seul le bout des tresses dépasse")
	view.set_look("azur/tour/noire/homme/claire/chaperon/rase/noir/longue")
	view.apply({"armor": 0})
	_check(rig.over.hood[0].mesh == Body.piece("coiffe_brumes_tete_capuchon") and rig.over.cape[0].mesh == Body.piece("coiffe_brumes_torse_pelerine")
			and rig.over.hair[0].mesh == null and rig.over.beard[0].mesh == Body.piece("poils_brumes_tete_barbe_longue_cap")
			and rig.head.mesh == Body.piece("visage_brumes_h_tete"), "capuchon sur crâne rasé, longue barbe")
	view.apply({"armor": 3})
	_check(rig.over.beard[0].mesh == null and rig.over.hood[0].mesh == null, "un casque fermé cache la barbe et remplace le capuchon")
	view.apply({"armor": 0})
	view.set_look("soleil/aucun/noire")
	_check(view._tunic == Cosmetics.OUTFITS.soleil.tunic and _sewn(view._torso.material_override) == null, "changement de tenue")
	view.free()
	var farmer := ResidentView.new()
	root.add_child(farmer)
	farmer.setup({"id": 9, "kind": "farmer", "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0,
			"weapon": "fists", "armor": 0})
	_check(_sewn(farmer._torso.material_override) == null and farmer._trim == farmer._tunic, "habitant sans blason ni parement")
	# Il se tourne un peu vers qui lui parle, puis s'arrête là : il ne tourne pas sur lui-même.
	for frame in 600:
		farmer.look_toward(Vector3(3.0, 0.0, 0.5))
		farmer._process(1.0 / 144.0)
	_check(absf(farmer.rotation.y) <= ResidentView.BODY_TURN + 0.01,
			"habitant qui regarde quelqu'un : tourné de %.2f rad" % farmer.rotation.y)
	farmer.free()
	var horse := AnimalView.new()
	root.add_child(horse)
	horse.setup({"id": 2, "kind": "warhorse", "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0})
	var natural: Mesh = horse._meshes[0].mesh
	horse.set_coat("blanche")
	var dyed: Mesh = horse._meshes[0].mesh
	_check(dyed != natural and dyed.surface_get_material(0) != natural.surface_get_material(0), "robe changée")
	_check(dyed.surface_get_arrays(0)[Mesh.ARRAY_VERTEX] == natural.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
			and dyed.surface_get_material(0).get_shader_parameter("skin")
			== natural.surface_get_material(0).get_shader_parameter("skin"), "armure gardée : mêmes plaques, même peinture")
	horse.set_coat("naturelle")
	_check(horse._meshes[0].mesh == natural, "robe rendue")
	horse.free()


## Les peuples verrouillés : jamais offerts ni acceptés d'un joueur, mais prêts à être montrés.
func _test_locked() -> void:
	var orc := Cosmetics.default_look()
	orc.people = "orc"
	var code := Cosmetics.encode(orc)
	_check(Cosmetics.offered(Cosmetics.PEOPLES) == ["humain"], "seul l'humain est offert")
	_check(Cosmetics.allowed(orc).people == "humain" and Cosmetics.allowed(orc, ["peuple_orc"]).people == "orc",
			"un orc seulement une fois débloqué")
	_check(Cosmetics.decode(code).people == "orc", "l'affichage saura le montrer")
	Cosmetics.save_look(orc, FILE)
	_check(Cosmetics.load_look(FILE).people == "humain", "fichier retouché à la main")
	DirAccess.remove_absolute(FILE)
	var server := MatchServer.new()
	server.start(_data, 5, 2, "duo")
	server.receive(1, {"k": "look", "v": code})
	_check(Cosmetics.decode(server.looks[1]).people == "humain", "le serveur refuse un orc")
	for id in range(1, 201):
		_check(Cosmetics.random_look(7, id).people == "humain", "aucun bot orc ou elfe")
	var view := FighterView.new()
	root.add_child(view)
	view.setup({"id": 3, "look": code, "armor": 0})
	_check(view._rig.head.mesh == Body.piece("visage_orc") and view._rig.torso.mesh == Body.piece("habit_brumes_h_torse"),
			"un orc débloqué se montre")
	view.free()
	var holder := Node.new()
	root.add_child(holder)
	var wardrobe := Wardrobe.new()
	holder.add_child(wardrobe)
	wardrobe.open(orc)
	wardrobe.cycle("people", 1)
	_check(wardrobe.look.people == "humain" and not wardrobe._names.people.get_parent().get_parent().visible,
			"rien à l'écran tant que c'est verrouillé")
	holder.free()


func _test_wardrobe() -> void:
	var holder := Node.new()
	root.add_child(holder)
	var wardrobe := Wardrobe.new()
	holder.add_child(wardrobe)
	var heard: Array = []
	wardrobe.changed.connect(func(look: Dictionary) -> void: heard.append(look))
	wardrobe.open({})
	for slot in Cosmetics.SLOTS:
		for i in Cosmetics.offered(slot.table).size():
			wardrobe.cycle(slot.key, 1)
		wardrobe.cycle(slot.key, -1)
		_check(wardrobe.look[slot.key] == Cosmetics.offered(slot.table)[-1], "tour de %s" % slot.key)
	_check(heard.size() > 0 and heard[-1] == wardrobe.look, "choix annoncé")
	wardrobe.close()
	_check(not wardrobe.visible, "écran fermé")
	holder.free()
