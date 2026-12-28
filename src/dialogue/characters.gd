extends RefCounted
## Chaque habitant a un prénom, un caractère et une voix, toujours les mêmes pour une île :
## tout découle du numéro de l'île et du sien (aucun hasard global, rien sur le réseau).

## Prénoms et registre de voix (facteur de hauteur). Un nombre premier de noms évite que
## deux voisins se ressemblent.
const NAMES: Array[String] = [
	"Gauthier", "Aldric", "Berthe", "Colin", "Mahaut", "Perrin", "Guillemette", "Odon",
	"Aubin", "Ysabeau", "Renaud", "Thibaut", "Alix", "Hugon", "Perrette", "Ancel",
	"Margot", "Baudoin", "Jehan", "Sybille", "Rolf", "Amaury", "Blanche", "Gervais",
	"Isembart", "Clémence", "Lambert", "Raoul", "Aliénor", "Fulbert", "Ysolde", "Martin",
	"Enguerrand", "Jacotte", "Bertrand", "Arnoul", "Héloïse", "Robin", "Foulques", "Denise",
	"Evrard", "Gautelle", "Simon", "Aymeric", "Oriane", "Huguet", "Bérenger", "Flore",
	"Tancrède", "Macé", "Ermeline", "Gilles", "Anselme", "Nicole", "Josselin", "Guérin",
	"Mathurine", "Lubin", "Ogier", "Pernelle", "Yvon",
]
const HIGH_NAMES: Array[String] = [
	"Berthe", "Mahaut", "Guillemette", "Ysabeau", "Alix", "Perrette", "Margot", "Sybille",
	"Blanche", "Clémence", "Aliénor", "Ysolde", "Jacotte", "Héloïse", "Denise", "Gautelle",
	"Oriane", "Flore", "Ermeline", "Nicole", "Mathurine", "Pernelle",
]
const HIGH_VOICE := 1.45

## Caractère -> nom, hauteur de la voix, débit, mélodie (part de hauteur qui varie d'une
## syllabe à l'autre, voice.gd) et entrain (part des occasions de parler qu'il saisit).
const TRAITS := {
	"jovial": {"name": "jovial", "pitch": 1.08, "pace": 1.08, "lilt": 0.11, "talk": 0.8},
	"gruff": {"name": "bourru", "pitch": 0.82, "pace": 0.86, "lilt": 0.04, "talk": 0.45},
	"timid": {"name": "craintif", "pitch": 1.14, "pace": 1.02, "lilt": 0.07, "talk": 0.4},
	"chatty": {"name": "bavard", "pitch": 1.02, "pace": 1.2, "lilt": 0.09, "talk": 1.0},
	"pious": {"name": "pieux", "pitch": 0.96, "pace": 0.9, "lilt": 0.05, "talk": 0.6},
	"proud": {"name": "fier", "pitch": 0.9, "pace": 0.93, "lilt": 0.08, "talk": 0.6},
}


## {name, feminine, trait, pitch, talk}. looks : l'apparence de cette personne (creatures/folk.gd) :
## son prénom et sa voix s'y accordent ; sans apparence, le prénom décide.
static func of(island_seed: int, id: int, looks := {}) -> Dictionary:
	var names := NAMES if looks.is_empty() else names_for(looks.get("feminine", false))
	# Des numéros qui se suivent (un même village) reçoivent des prénoms différents.
	var name := names[posmod(hash([island_seed, "noms"]) + id * 7, names.size())]
	var h := hash([island_seed, id, "caractere"])
	var keys: Array = TRAITS.keys()
	var key: String = keys[posmod(h, keys.size())]
	var trait_data: Dictionary = TRAITS[key]
	var pitch: float = trait_data.pitch * (0.92 + 0.16 * float(posmod(h >> 8, 101)) / 100.0)
	var feminine := name in HIGH_NAMES
	if feminine:
		pitch *= HIGH_VOICE
	return {"name": name, "feminine": feminine, "trait": key, "pitch": pitch, "talk": trait_data.talk}


## Les prénoms de femmes, ou ceux d'hommes.
static func names_for(feminine: bool) -> Array[String]:
	var out: Array[String] = []
	for name in NAMES:
		if (name in HIGH_NAMES) == feminine:
			out.append(name)
	return out
