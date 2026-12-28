extends RefCounted
## La personnalisation : le personnage (silhouette, peau, cheveux, barbe), les tenues, les
## blasons et les robes de cheval. Rien que de l'apparence, aucun effet sur la partie. Aucun
## nœud : le serveur s'en sert pour vérifier et transmettre.
## Ajouter un choix = ajouter une entrée (docs/personnalisation.md).
##
## Une apparence est un Dictionary de clés, une par entrée de SLOTS ; elle voyage et se garde
## sous la forme d'un court texte « tenue/blason/robe/silhouette/… » (encode, decode).
## La première entrée de chaque table est le choix de base.

const LocalFile := preload("res://src/game/local_file.gd")

## tunic : couleur vue de loin (tunique et bonnet) ; trim : parements (poignets, bande du
## bonnet, motif) ; pattern : clé de PATTERNS ; hood : couleur du chaperon et de la pèlerine,
## celle de la tunique par défaut. La forme du bonnet ne change jamais : c'est
## elle qui distingue un joueur d'un habitant. Couleurs vives : ni camouflage, ni le rose
## de l'allié, ni les tenues des habitants.
const OUTFITS := {
	"grenat": {"name": "Grenat", "tunic": Color(0.55, 0.16, 0.13), "trim": Color(0.93, 0.78, 0.38), "pattern": "uni",
			"hood": Color(0.15, 0.37, 0.40)},
	"azur": {"name": "Azur", "tunic": Color(0.16, 0.38, 0.78), "trim": Color(0.93, 0.92, 0.85), "pattern": "pal"},
	"soleil": {"name": "Bouton d'or", "tunic": Color(0.90, 0.68, 0.14), "trim": Color(0.24, 0.14, 0.34), "pattern": "fasce"},
	"violette": {"name": "Violette", "tunic": Color(0.46, 0.22, 0.62), "trim": Color(0.95, 0.80, 0.25), "pattern": "chevron"},
	"lagon": {"name": "Lagon", "tunic": Color(0.08, 0.60, 0.62), "trim": Color(0.96, 0.55, 0.14), "pattern": "parti"},
	"ivoire": {"name": "Ivoire", "tunic": Color(0.90, 0.89, 0.82), "trim": Color(0.72, 0.12, 0.10), "pattern": "sautoir"},
	"ambre": {"name": "Ambre", "tunic": Color(0.88, 0.44, 0.08), "trim": Color(0.14, 0.20, 0.42), "pattern": "pal"},
	"ecarlate": {"name": "Écarlate", "tunic": Color(0.88, 0.14, 0.10), "trim": Color(0.96, 0.94, 0.88), "pattern": "fasce"},
	"ciel": {"name": "Ciel", "tunic": Color(0.40, 0.72, 0.94), "trim": Color(0.12, 0.18, 0.44), "pattern": "chevron"},
}

## Motifs sur la tunique : des polygones, u de -1 à 1 (largeur), v de 0 à 1 (de la ceinture
## aux épaules). Une armure les recouvre ; les parements, eux, restent visibles.
const PATTERNS := {
	"uni": [],
	"pal": [[Vector2(-0.28, 0.0), Vector2(0.28, 0.0), Vector2(0.28, 1.0), Vector2(-0.28, 1.0)]],
	"fasce": [[Vector2(-1.0, 0.36), Vector2(1.0, 0.36), Vector2(1.0, 0.66), Vector2(-1.0, 0.66)]],
	"parti": [[Vector2(0.0, 0.0), Vector2(1.0, 0.0), Vector2(1.0, 1.0), Vector2(0.0, 1.0)]],
	"chevron": [[Vector2(-1.0, 0.18), Vector2(0.0, 0.62), Vector2(1.0, 0.18), Vector2(1.0, 0.46),
			Vector2(0.0, 0.90), Vector2(-1.0, 0.46)]],
	"sautoir": [
		[Vector2(-1.0, 0.0), Vector2(-0.6, 0.0), Vector2(1.0, 1.0), Vector2(0.6, 1.0)],
		[Vector2(0.6, 0.0), Vector2(1.0, 0.0), Vector2(-0.6, 1.0), Vector2(-1.0, 1.0)]],
}

## Écu (field) et meuble (ink) en polygones : x et y de -1 à 1, y vers le haut. Sans
## « shapes », pas d'écu.
const CRESTS := {
	"aucun": {"name": "Sans blason"},
	"tour": {"name": "La tour", "field": Color(0.12, 0.20, 0.48), "ink": Color(0.95, 0.93, 0.84), "shapes": [
		[Vector2(-0.45, -0.5), Vector2(0.45, -0.5), Vector2(0.35, 0.3), Vector2(-0.35, 0.3)],
		[Vector2(-0.55, 0.25), Vector2(0.55, 0.25), Vector2(0.55, 0.75), Vector2(0.28, 0.75),
				Vector2(0.28, 0.52), Vector2(0.14, 0.52), Vector2(0.14, 0.75), Vector2(-0.14, 0.75),
				Vector2(-0.14, 0.52), Vector2(-0.28, 0.52), Vector2(-0.28, 0.75), Vector2(-0.55, 0.75)]]},
	"croix": {"name": "La croix", "field": Color(0.93, 0.91, 0.84), "ink": Color(0.75, 0.10, 0.08), "shapes": [
		[Vector2(-0.2, -0.65), Vector2(0.2, -0.65), Vector2(0.2, 0.85), Vector2(-0.2, 0.85)],
		[Vector2(-0.8, 0.1), Vector2(0.8, 0.1), Vector2(0.8, 0.5), Vector2(-0.8, 0.5)]]},
	"soleil": {"name": "Le soleil", "field": Color(0.72, 0.12, 0.10), "ink": Color(1.0, 0.80, 0.18), "shapes": [
		[Vector2(0.0, 0.85), Vector2(0.2, 0.42), Vector2(0.65, 0.65), Vector2(0.45, 0.2), Vector2(0.85, 0.0),
				Vector2(0.45, -0.15), Vector2(0.45, -0.45), Vector2(0.17, -0.34), Vector2(0.0, -0.7),
				Vector2(-0.17, -0.34), Vector2(-0.45, -0.45), Vector2(-0.45, -0.15), Vector2(-0.85, 0.0),
				Vector2(-0.45, 0.2), Vector2(-0.65, 0.65), Vector2(-0.2, 0.42)]]},
	"lune": {"name": "Le croissant", "field": Color(0.10, 0.09, 0.14), "ink": Color(0.85, 0.90, 1.0), "shapes": [
		[Vector2(0.15, 0.85), Vector2(-0.4, 0.65), Vector2(-0.7, 0.15), Vector2(-0.55, -0.35),
				Vector2(-0.1, -0.65), Vector2(0.45, -0.55), Vector2(0.0, -0.3), Vector2(-0.22, 0.1),
				Vector2(-0.2, 0.5)]]},
	"chevrons": {"name": "Les chevrons", "field": Color(0.95, 0.72, 0.12), "ink": Color(0.12, 0.10, 0.10), "shapes": [
		[Vector2(-0.95, 0.05), Vector2(0.0, 0.6), Vector2(0.95, 0.05), Vector2(0.95, 0.4),
				Vector2(0.0, 0.95), Vector2(-0.95, 0.4)],
		[Vector2(-0.65, -0.4), Vector2(0.0, 0.0), Vector2(0.65, -0.4), Vector2(0.55, -0.55),
				Vector2(0.0, -0.3), Vector2(-0.55, -0.55)]]},
	"losange": {"name": "Le losange", "field": Color(0.05, 0.46, 0.46), "ink": Color(1.0, 0.94, 0.72), "shapes": [
		[Vector2(0.0, -0.75), Vector2(0.6, 0.1), Vector2(0.0, 0.85), Vector2(-0.6, 0.1)]]},
	"trident": {"name": "Le trident", "field": Color(0.88, 0.45, 0.08), "ink": Color(0.10, 0.13, 0.30), "shapes": [
		[Vector2(-0.12, -0.7), Vector2(0.12, -0.7), Vector2(0.12, 0.85), Vector2(-0.12, 0.85)],
		[Vector2(-0.65, 0.0), Vector2(0.65, 0.0), Vector2(0.65, 0.25), Vector2(-0.65, 0.25)],
		[Vector2(-0.65, 0.2), Vector2(-0.4, 0.2), Vector2(-0.4, 0.75), Vector2(-0.65, 0.75)],
		[Vector2(0.4, 0.2), Vector2(0.65, 0.2), Vector2(0.65, 0.75), Vector2(0.4, 0.75)]]},
	"sapin": {"name": "Le sapin", "field": Color(0.93, 0.91, 0.84), "ink": Color(0.08, 0.38, 0.18), "shapes": [
		[Vector2(0.0, 0.9), Vector2(-0.45, 0.3), Vector2(0.45, 0.3)],
		[Vector2(0.0, 0.55), Vector2(-0.7, -0.3), Vector2(0.7, -0.3)],
		[Vector2(-0.12, -0.65), Vector2(0.12, -0.65), Vector2(0.12, -0.3), Vector2(-0.12, -0.3)]]},
}

## Contour de l'écu.
const ESCUTCHEON: Array[Vector2] = [Vector2(-1.0, 1.0), Vector2(-1.0, 0.0), Vector2(-0.65, -0.6),
		Vector2(0.0, -1.0), Vector2(0.65, -0.6), Vector2(1.0, 0.0), Vector2(1.0, 1.0)]

## Robe portée par la monture qu'on chevauche : coat (poil), mane (crins), cloth (tapis et
## caparaçon). Une valeur absente laisse celle de la bête ; sa taille et son armure, qui
## disent sa qualité, ne changent jamais.
const COATS := {
	"naturelle": {"name": "Naturelle"},
	"alezan": {"name": "Alezan", "coat": Color(0.62, 0.30, 0.12), "mane": Color(0.93, 0.80, 0.55),
			"cloth": Color(0.13, 0.36, 0.55)},
	"noire": {"name": "Noire", "coat": Color(0.15, 0.12, 0.12), "mane": Color(0.06, 0.05, 0.05),
			"cloth": Color(0.75, 0.12, 0.10)},
	"blanche": {"name": "Blanche", "coat": Color(0.90, 0.88, 0.83), "mane": Color(0.97, 0.96, 0.92),
			"cloth": Color(0.42, 0.18, 0.55)},
	"grise": {"name": "Grise", "coat": Color(0.52, 0.53, 0.56), "mane": Color(0.20, 0.20, 0.23),
			"cloth": Color(0.90, 0.66, 0.12)},
	"isabelle": {"name": "Isabelle", "coat": Color(0.84, 0.66, 0.34), "mane": Color(0.16, 0.10, 0.07),
			"cloth": Color(0.10, 0.45, 0.45)},
}

## Le personnage. Les corps gardent la même taille et la même cible : la silhouette ne change
## que la forme. weight : poids dans le tirage d'un bot (1 sans la clé).
const BODIES := {
	"homme": {"name": "Homme"},
	"femme": {"name": "Femme"},
}

const SKINS := {
	"halee": {"name": "Hâlée", "color": Color(0.77, 0.56, 0.43)},
	"porcelaine": {"name": "Porcelaine", "color": Color(0.93, 0.76, 0.66)},
	"claire": {"name": "Claire", "color": Color(0.87, 0.67, 0.53)},
	"doree": {"name": "Dorée", "color": Color(0.70, 0.49, 0.30)},
	"brune": {"name": "Brune", "color": Color(0.50, 0.33, 0.23)},
	"ebene": {"name": "Ébène", "color": Color(0.30, 0.19, 0.14)},
}

## Sans casque : avec le chaperon pointu, ou tête nue.
const HEADS := {
	"chaperon": {"name": "Chaperon", "weight": 2},
	"nue": {"name": "Tête nue"},
}

## locks : mèches qui dépassent du chaperon ; bare : la coiffure tête nue ; hanging : ce qui
## pend encore sous un chaperon ou un casque. Des noms de pièces (body_parts.gd), "" sans.
const HAIRSTYLES := {
	"courts": {"name": "Courts", "locks": "meches", "bare": "cheveux", "hanging": ""},
	"longs": {"name": "Longs", "locks": "meches", "bare": "chev_longs", "hanging": "pan_longs"},
	"queue": {"name": "Queue de cheval", "locks": "meches", "bare": "chev_queue", "hanging": "pan_queue"},
	"tresses": {"name": "Tresses", "locks": "meches", "bare": "chev_tresses", "hanging": "pan_tresses"},
	"crete": {"name": "Crête", "locks": "", "bare": "chev_crete", "hanging": ""},
	"rase": {"name": "Crâne rasé", "locks": "", "bare": "", "hanging": ""},
}

const HAIR_COLORS := {
	"chatain": {"name": "Châtain", "color": Color(0.33, 0.21, 0.12)},
	"noir": {"name": "Noirs", "color": Color(0.11, 0.09, 0.09)},
	"blond": {"name": "Blonds", "color": Color(0.85, 0.66, 0.30)},
	"roux": {"name": "Roux", "color": Color(0.68, 0.26, 0.08)},
	"cendre": {"name": "Cendrés", "color": Color(0.50, 0.46, 0.42)},
	"blanc": {"name": "Blancs", "color": Color(0.90, 0.88, 0.84)},
	"bleu": {"name": "Bleu nuit", "color": Color(0.14, 0.20, 0.48)},
}

const BEARDS := {
	"aucune": {"name": "Sans barbe", "piece": "", "weight": 4},
	"courte": {"name": "Barbe courte", "piece": "barbe_courte"},
	"pleine": {"name": "Barbe pleine", "piece": "barbe"},
	"longue": {"name": "Longue barbe", "piece": "barbe_longue"},
	"moustache": {"name": "Moustache", "piece": "moustache"},
}

## Couleur du chaperon et de la pèlerine ; sans « color », celle de la tenue.
const HOODS := {
	"assorti": {"name": "Assorti à la tenue", "weight": 4},
	"nuit": {"name": "Nuit", "color": Color(0.10, 0.11, 0.18)},
	"foret": {"name": "Forêt", "color": Color(0.12, 0.34, 0.18)},
	"bordeaux": {"name": "Bordeaux", "color": Color(0.38, 0.08, 0.12)},
	"sarcelle": {"name": "Sarcelle", "color": Color(0.15, 0.37, 0.40)},
	"ocre": {"name": "Ocre", "color": Color(0.70, 0.46, 0.14)},
	"neige": {"name": "Neige", "color": Color(0.90, 0.90, 0.88)},
}

## Les peuples. « locked » : pas encore offert (ni à l'écran, ni aux bots, et le serveur le
## refuse) ; « unlock » : le nom qu'un déblocage ou un achat donnera plus tard (allowed).
## heads : la tête de chaque silhouette ; torso : retouche du buste de l'homme (graver.gd) ;
## arms : épaisseur des bras ; skins : ses teints à la place de ceux de SKINS (mêmes clés).
## Même taille et même cible pour tous.
const PEOPLES := {
	"humain": {"name": "Humain", "heads": {"homme": "tete", "femme": "visage_f"}},
	"orc": {"name": "Orc", "locked": true, "unlock": "peuple_orc",
			"heads": {"homme": "visage_orc", "femme": "visage_orc_f"}, "torso": "_o", "arms": Vector3(1.22, 1.0, 1.2),
			"skins": {"halee": Color(0.38, 0.50, 0.22), "porcelaine": Color(0.62, 0.72, 0.46),
					"claire": Color(0.50, 0.62, 0.32), "doree": Color(0.55, 0.50, 0.20),
					"brune": Color(0.27, 0.36, 0.17), "ebene": Color(0.28, 0.31, 0.29)}},
	"elfe": {"name": "Elfe", "locked": true, "unlock": "peuple_elfe",
			"heads": {"homme": "visage_elfe", "femme": "visage_elfe_f"}, "arms": Vector3(0.9, 1.0, 0.92),
			"skins": {"halee": Color(0.82, 0.64, 0.46), "porcelaine": Color(0.94, 0.82, 0.76),
					"claire": Color(0.90, 0.74, 0.60), "doree": Color(0.86, 0.66, 0.34),
					"brune": Color(0.46, 0.34, 0.30), "ebene": Color(0.34, 0.30, 0.44)}},
}

## Les choix, dans l'ordre du texte : clé, titre, table. « person » : rangé avec le personnage
## à l'écran, et jamais imposé par une tenue d'équipe.
const SLOTS: Array[Dictionary] = [
	{"key": "outfit", "title": "Tenue", "table": OUTFITS},
	{"key": "crest", "title": "Blason", "table": CRESTS},
	{"key": "horse", "title": "Robe du cheval", "table": COATS},
	{"key": "body", "title": "Silhouette", "table": BODIES, "person": true},
	{"key": "skin", "title": "Peau", "table": SKINS, "person": true},
	{"key": "head", "title": "Tête", "table": HEADS, "person": true},
	{"key": "hair", "title": "Coiffure", "table": HAIRSTYLES, "person": true},
	{"key": "hair_color", "title": "Cheveux", "table": HAIR_COLORS, "person": true},
	{"key": "beard", "title": "Barbe", "table": BEARDS, "person": true},
	{"key": "hood", "title": "Cape et chaperon", "table": HOODS},
	{"key": "people", "title": "Peuple", "table": PEOPLES, "person": true}, # à la fin : les anciens textes restent bons
]

const PATH := "user://apparence.json"
const MAX_BYTES := 1024
const MAX_CODE := 200 ## longueur d'un texte d'apparence reçu


static func default_look() -> Dictionary:
	var look := {}
	for slot in SLOTS:
		look[slot.key] = (slot.table as Dictionary).keys()[0]
	return look


## Tout ce qui est absent ou inconnu reprend la valeur de base.
static func clean(look: Variant) -> Dictionary:
	var out := default_look()
	if typeof(look) == TYPE_DICTIONARY:
		for slot in SLOTS:
			var value: Variant = (look as Dictionary).get(slot.key)
			if typeof(value) == TYPE_STRING and (slot.table as Dictionary).has(value):
				out[slot.key] = value
	return out


static func encode(look: Dictionary) -> String:
	var whole := clean(look)
	return "/".join(SLOTS.map(func(slot: Dictionary) -> String: return whole[slot.key]))


static func decode(code: Variant) -> Dictionary:
	var look := {}
	if typeof(code) == TYPE_STRING and (code as String).length() <= MAX_CODE:
		var parts := (code as String).split("/")
		for i in mini(parts.size(), SLOTS.size()):
			look[SLOTS[i].key] = parts[i]
	return clean(look)


## Les clés offertes d'une table : les choix libres, et ceux qu'on possède (owned : des noms
## « unlock »).
static func offered(table: Dictionary, owned: Array = []) -> Array:
	return table.keys().filter(func(k: String) -> bool:
			return not table[k].get("locked", false) or table[k].get("unlock", "") in owned)


## L'apparence sans ce qui n'est pas possédé. À appliquer à tout choix qui vient d'un
## joueur (fichier, message reçu) ; l'affichage, lui, sait montrer chaque entrée.
static func allowed(look: Variant, owned: Array = []) -> Dictionary:
	var out := clean(look)
	for slot in SLOTS:
		if out[slot.key] not in offered(slot.table, owned):
			out[slot.key] = (slot.table as Dictionary).keys()[0]
	return out


static func skin_color(look: Dictionary) -> Color:
	var theirs: Dictionary = PEOPLES[look.people].get("skins", {})
	return theirs.get(look.skin, SKINS[look.skin].color)


## La tenue d'équipe : les couleurs de « source », le personnage de « own » (textes).
static func team_dress(own: String, source: String) -> String:
	var mine := decode(own)
	var theirs := decode(source)
	for slot in SLOTS:
		if not slot.get("person", false):
			mine[slot.key] = theirs[slot.key]
	return encode(mine)


## L'apparence d'un bot : elle ne dépend que de la partie et de son numéro, sans toucher au
## hasard de la partie. Les femmes ne portent pas de barbe au tirage.
static func random_look(match_seed: int, id: int) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([match_seed, id, "apparence"])
	var look := {}
	for slot in SLOTS:
		var table: Dictionary = slot.table
		var keys: Array = offered(table)
		var weights := keys.map(func(k: String) -> int: return table[k].get("weight", 1))
		var roll := rng.randi_range(1, weights.reduce(func(a: int, b: int) -> int: return a + b, 0))
		var k := 0
		while roll > weights[k]:
			roll -= weights[k]
			k += 1
		look[slot.key] = keys[k]
	if look.body == "femme":
		look.beard = "aucune"
	return look


static func load_look(path := PATH) -> Dictionary:
	return allowed(LocalFile.read(path, MAX_BYTES))


static func save_look(look: Dictionary, path := PATH) -> void:
	LocalFile.write(path, clean(look))
