extends RefCounted
## La personnalisation : tenues, blasons et robes de cheval. Rien que de l'apparence, aucun
## effet sur la partie. Aucun nœud : le serveur s'en sert pour vérifier et transmettre.
## Ajouter une tenue, un blason ou une robe = ajouter une entrée (docs/personnalisation.md).
##
## Une apparence est un Dictionary {outfit, crest, horse} de clés ; elle voyage et se garde
## sous la forme d'un court texte « tenue/blason/robe » (encode, decode).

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

## Les trois choix, dans l'ordre du texte et de l'écran : clé, titre, table.
const SLOTS: Array[Dictionary] = [
	{"key": "outfit", "title": "Tenue", "table": OUTFITS},
	{"key": "crest", "title": "Blason", "table": CRESTS},
	{"key": "horse", "title": "Robe du cheval", "table": COATS},
]

const PATH := "user://apparence.json"
const MAX_BYTES := 1024
const MAX_CODE := 100 ## longueur d'un texte d'apparence reçu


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


## L'apparence d'un bot : elle ne dépend que de la partie et de son numéro, sans toucher au
## hasard de la partie.
static func random_look(match_seed: int, id: int) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([match_seed, id, "apparence"])
	var look := {}
	for slot in SLOTS:
		var keys: Array = (slot.table as Dictionary).keys()
		look[slot.key] = keys[rng.randi_range(0, keys.size() - 1)]
	return look


static func load_look(path := PATH) -> Dictionary:
	return clean(LocalFile.read(path, MAX_BYTES))


static func save_look(look: Dictionary, path := PATH) -> void:
	LocalFile.write(path, clean(look))
