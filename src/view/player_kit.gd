extends RefCounted
## Ce que porte une apparence (src/game/cosmetics.gd), pièce par pièce, selon son armure et ses bottes. Les pièces sont faites par
## tools/concepts/ia/armes/jeu_joueur.py et integrer_joueur.py, une image par modèle : <modèle>_<pièce>. Trois ateliers (« make » des
## tables) : brumes, bourgs, greves ; tout va avec tout. body_rig.gd les monte sur les os. Apparence seule.

const Cosmetics := preload("res://src/game/cosmetics.gd")
const Body := preload("res://src/view/body_parts.gd")

const SHAPE := {"homme": "h", "femme": "f"} ## une silhouette, dans le nom des pièces
## Ce que chaque sorte d'image laisse teindre (clés de Body.BASE) : les autres couleurs n'en font pas une matière de plus.
const DYED := {"habit": ["tunic", "trim", "skin"], "visage": ["skin", "hair"], "poils": ["hair", "trim"], "perso": ["skin", "hair"],
		"coiffe": ["tunic", "trim", "hood"], "pelerine": ["tunic", "trim", "hood"]}
## Du crâne d'homme, sur lequel coiffures et capuchons sont taillés, à celui d'une femme : échelle, sa largeur pour un visage des
## bourgs, milieu et décalage (m).
const SKULL := {"scale": Vector3(0.943, 0.9756, 0.963), "bourgs": 0.927, "middle": Vector3(-0.0018, 1.7575, 0.0383),
		"shift": Vector3(0.0001, -0.0039, -0.0012)}
## Jusqu'où va le dos là où s'appuie le sac (m) : celui de l'habit, de la pèlerine (« coiffe » : un homme) ou d'une armure. Chaque sac
## est taillé pour la pèlerine d'homme de son atelier.
const BACKS := {"habit_brumes_h": 0.129, "habit_brumes_f": 0.117, "habit_bourgs_h": 0.133, "habit_bourgs_f": 0.117, "habit_greves_h": 0.140,
		"habit_greves_f": 0.133, "coiffe_brumes": 0.161, "coiffe_bourgs": 0.161, "coiffe_greves": 0.171, "pelerine_brumes": 0.148,
		"pelerine_bourgs": 0.149, "pelerine_greves": 0.150, "armure": 0.155}
const BAG_ENDS := {"brumes": 0.335, "bourgs": 0.288, "greves": 0.341} ## jusqu'où va chaque sac, porté sur la pèlerine de son atelier (m)
const BACK_ROOM := 0.05 ## du sac à l'arme rangée dans le dos (m)
## Ce qui rentre sous l'équipement (tight, body_bend.gdshaderinc) : de combien vers l'axe (m), entre quelles hauteurs dans le repère de
## la pièce, et de combien le col s'abaisse. hips : par niveau d'armure, jusqu'où elle descend, et assez pour que la bourse de la
## ceinture disparaisse ; hooded : le col, sous une pèlerine ; thigh, shin et shaft (la tige d'une botte) : sous des jambières ; boot :
## sous cette tige. Une cuisse et son tibia rentrent d'autant : le genou reste cousu.
const UNDER := {"torso": Vector4(0.038, 0.84, 1.48, 0.015), "hips": [Vector4(0.055, 0.70, 9.0, 0.0), Vector4(0.055, 0.62, 9.0, 0.0),
		Vector4(0.055, 0.59, 9.0, 0.0)], "fore": Vector4(0.020, -0.225, -0.03, 0.0), "thigh": Vector4(0.022, -0.60, -0.08, 0.0),
		"shin": Vector4(0.022, -0.60, 0.20, 0.0), "shaft": Vector4(0.014, -0.265, 9.0, 0.0), "boot": Vector4(0.016, -0.60, -0.08, 0.0),
		"hooded": Vector4(0.030, 1.38, 9.0, 0.020)}
const CLOSED := 3 ## dès ce niveau, le casque se ferme sur la barbe
## Où se coud l'écu : son milieu, dans le repère de la pièce, et sa demi-taille (m).
const CREST := {"habit": Vector2(0.0, 1.11), "armure": Vector2(0.0, 1.17), "coiffe": Vector2(0.0, 1.16), "half": Vector2(0.085, 0.10)}


## Le modèle de son habit, du cou aux pieds.
static func habit(look: Dictionary) -> String:
	return "habit_%s_%s" % [Cosmetics.GARBS[look.garb].make, SHAPE[look.body]]


## Sa tête nue. Un peuple verrouillé garde ses anciennes têtes (perso.py).
static func head(look: Dictionary) -> String:
	var folk: Dictionary = Cosmetics.PEOPLES[look.people]
	return folk.heads[look.body] if folk.has("heads") else "visage_%s_%s_tete" % [Cosmetics.FACES[look.face].make, SHAPE[look.body]]


## Ce qu'il porte par-dessus : place -> nom de la pièce, "" sans. hair : sous un capuchon, ses mèches ; sous un casque, ce qui en pend.
static func worn(look: Dictionary, armor: int) -> Dictionary:
	var cowl: Dictionary = Cosmetics.HEADS[look.head]
	var hooded := armor <= 0 and cowl.has("make")
	var out := {"hair": _hair(look, armor > 0, hooded), "beard": _beard(look, hooded) if armor < CLOSED else "", "hood": "", "cape": "", "wings": "",
			"bag": "coiffe_%s_sac" % Cosmetics.BAGS[look.bag].make}
	if hooded:
		out.hood = "coiffe_%s_tete_capuchon" % cowl.make
		out.cape = ("coiffe_%s_torse_pelerine" if look.body == "homme" else "pelerine_%s_torse") % cowl.make
	elif armor <= 0:
		out.wings = _if_made(habit(look) + "_ailes_bras")
	return out


static func _hair(look: Dictionary, helmet: bool, hooded: bool) -> String:
	var style: Dictionary = Cosmetics.HAIRSTYLES[look.hair]
	if not style.has("piece"):
		return ""
	var owner := "poils_%s_tete_" % style.make
	if hooded:
		return owner + "meches_" + str(SHAPE[look.body]) if style.get("fringe", true) else ""
	var name: String = owner + str(style.piece)
	if look.body == "femme" and Body.has_piece(name + "_f"): # des nattes qui passent devant sa poitrine
		name += "_f"
	return _if_made(name + "_pend") if helmet else name


static func _beard(look: Dictionary, hooded: bool) -> String:
	var kind: String = Cosmetics.BEARDS[look.beard].piece
	if kind == "":
		return ""
	var name := "poils_%s_tete_barbe_%s" % [Cosmetics.FACES[look.face].make, kind] + ("_f" if look.body == "femme" else "")
	return name + "_cap" if hooded and Body.has_piece(name + "_cap") else name


static func _if_made(name: String) -> String:
	return name if Body.has_piece(name) else ""


## La place d'une coiffure ou d'un capuchon sur sa tête.
static func skull(look: Dictionary) -> Transform3D:
	if look.body != "femme":
		return Transform3D.IDENTITY
	var by: Vector3 = SKULL.scale
	by.x = SKULL.get(Cosmetics.FACES[look.face].make, by.x)
	return Transform3D(Basis.from_scale(by), SKULL.middle + SKULL.shift - by * SKULL.middle)


## De combien son sac s'enfonce vers son dos, qui n'a pas toujours une pèlerine d'homme (z, m).
static func bag_shift(look: Dictionary, armor: int) -> float:
	var under := habit(look)
	if armor > 0:
		under = "armure"
	elif Cosmetics.HEADS[look.head].has("make"):
		under = ("coiffe_" if look.body == "homme" else "pelerine_") + str(Cosmetics.HEADS[look.head].make)
	return float(BACKS[under]) - float(BACKS["coiffe_" + str(Cosmetics.BAGS[look.bag].make)])


## La profondeur où pend ce qu'il range dans son dos (combat_anim.gd, back_z).
static func back(look: Dictionary, armor: int) -> float:
	return float(BAG_ENDS[Cosmetics.BAGS[look.bag].make]) + bag_shift(look, armor) + BACK_ROOM


## La matière d'une pièce. place : « torso », « plate » (le plastron) et « bag » portent le blason (crest), « torso »
## et « cape » le motif.
static func paint(mesh: ArrayMesh, colors: Dictionary, place := "", pattern := "uni", crest := "aucun") -> ShaderMaterial:
	var picture := Body.painted_in(mesh)
	var sort := picture.get_slice("_", 0)
	var dyes := {}
	for part: String in DYED.get(sort, []):
		if colors.has(part):
			dyes[part] = colors[part]
	var sewn := {}
	if place in ["torso", "plate", "bag"] and Cosmetics.CRESTS[crest].has("shapes"):
		var at: Vector2 = CREST[sort]
		sewn = {"crest": crest, "way": 1.0 if place == "bag" else -1.0, "over": place != "torso",
				"at": Vector4(at.x, at.y, CREST.half.x, CREST.half.y)}
	return Body.worn_paint(dyes, picture, pattern if place in ["torso", "cape"] else "uni", sewn)
