extends RefCounted
## Animaux et habitants : tout ce qui se règle, sans aucun code. Mode d'emploi : docs/creatures.md.

## temper, le caractère :
##   shy     fuit tout combattant qui approche ;
##   defend  laisse tranquille, mais charge qui vient à moins de `close` ou le frappe ;
##   hunter  attaque ce qu'il remarque ;
##   meek    habitant paisible : fuit les coups et les hors-la-loi ;
##   guard   habitant en armes : n'attaque que les hors-la-loi et qui le frappe.
## pace : facteur des vitesses de marche et de course. notice : distance (m) où il remarque.
## leash : distance de chez lui où il abandonne. roam : promenade autour de chez lui.
## strength : facteur des dégâts de son arme. girth : rayon en plus d'un corps humain.
## tall : hauteur du corps. grace : secondes à portée avant son premier coup.
## drops : [sorte d'objet, objet, quantité, chance].
const KINDS := {
	"rabbit": {"name": "un lapin", "temper": "shy", "hp": 8.0, "pace": 1.12, "notice": 13.0,
			"roam": 14.0, "leash": 90.0, "tall": 0.4, "girth": 0.0,
			"drops": [["food", "", 10, 1.0]]},
	"deer": {"name": "un cerf", "temper": "shy", "hp": 40.0, "pace": 1.2, "notice": 26.0,
			"roam": 25.0, "leash": 160.0, "tall": 1.5, "girth": 0.25,
			"drops": [["food", "", 25, 1.0], ["food", "", 25, 0.5]]},
	"boar": {"name": "un sanglier", "temper": "defend", "hp": 75.0, "pace": 1.0, "notice": 16.0,
			"close": 6.0, "weapon": "tusks", "strength": 1.0, "grace": 0.3,
			"roam": 16.0, "leash": 35.0, "tall": 0.95, "girth": 0.25,
			"drops": [["food", "", 25, 1.0]]},
	"wolf": {"name": "un loup", "temper": "hunter", "hp": 50.0, "pace": 1.05, "notice": 20.0,
			"weapon": "fangs", "strength": 1.0, "grace": 0.4,
			"roam": 25.0, "leash": 65.0, "tall": 0.95, "girth": 0.2,
			"drops": [["food", "", 10, 0.6]]},
	"bear": {"name": "un ours", "temper": "hunter", "hp": 190.0, "pace": 0.98, "notice": 15.0,
			"weapon": "claws", "strength": 1.0, "grace": 0.5,
			"roam": 20.0, "leash": 50.0, "tall": 1.4, "girth": 0.55,
			"drops": [["food", "", 40, 1.0], ["food", "", 40, 1.0]]},

	"pauper": {"name": "un pauvre", "temper": "meek", "resident": true, "hp": 45.0, "pace": 0.85,
			"notice": 14.0, "roam": 12.0, "leash": 70.0,
			"drops": [["bandage", "", 1, 0.4]],
			"look": {"tunic": Color(0.42, 0.36, 0.28), "hat": "none"}},
	"farmer": {"name": "un fermier", "temper": "meek", "resident": true, "hp": 60.0, "pace": 0.9,
			"notice": 14.0, "roam": 16.0, "leash": 70.0,
			"drops": [["food", "", 25, 0.8], ["bandage", "", 1, 0.3]],
			"look": {"tunic": Color(0.47, 0.56, 0.30), "hat": "straw"}},
	"militia": {"name": "un milicien", "temper": "guard", "resident": true, "hp": 80.0, "pace": 0.92,
			"notice": 28.0, "weapon": "spear", "armor": 1, "strength": 0.6, "grace": 0.5, "block": 0.25,
			"roam": 22.0, "leash": 90.0,
			"drops": [["weapon", "spear", 0, 0.7], ["armor", "", 1, 0.5], ["bandage", "", 1, 0.5]],
			"look": {"tunic": Color(0.38, 0.42, 0.48), "hat": "kettle"}},
	"merchant": {"name": "un riche marchand", "temper": "meek", "resident": true, "hp": 70.0, "pace": 0.85,
			"notice": 16.0, "roam": 14.0, "leash": 60.0,
			"drops": [["armor", "", 2, 0.5], ["bandage", "", 2, 1.0], ["arrows", "", 10, 0.6]],
			"look": {"tunic": Color(0.48, 0.13, 0.42), "hat": "velvet"}},
	"soldier": {"name": "un soldat", "temper": "guard", "resident": true, "hp": 100.0, "pace": 0.95,
			"notice": 34.0, "weapon": "sword", "armor": 2, "shield": 1, "strength": 0.75, "grace": 0.4,
			"block": 0.45, "roam": 28.0, "leash": 110.0,
			"drops": [["weapon", "sword", 0, 0.7], ["armor", "", 2, 0.5], ["shield", "", 1, 0.5],
					["bandage", "", 1, 0.6]],
			"look": {"tunic": Color(0.13, 0.24, 0.47), "hat": "kettle"}},
}

## Animaux : nombre de groupes sur l'île, taille d'un groupe, et bande de distance au
## rivage (0 : plage, 1 : centre ; la côte finit à 0,27 et l'arrière-pays à 0,55).
const WILDLIFE: Array[Dictionary] = [
	{"kind": "rabbit", "groups": 16, "size": [1, 3], "from": 0.04, "to": 0.40},
	{"kind": "deer", "groups": 9, "size": [2, 3], "from": 0.08, "to": 0.48},
	{"kind": "boar", "groups": 12, "size": [1, 2], "from": 0.27, "to": 0.60},
	{"kind": "wolf", "groups": 7, "size": [2, 3], "from": 0.50, "to": 1.0},
	{"kind": "bear", "groups": 7, "size": [1, 1], "from": 0.58, "to": 1.0},
]
const WILD_VILLAGE_GAP := 25.0   ## écart entre un animal et un village
const WILD_SPAWN_GAP := 60.0     ## écart entre une bête dangereuse et un départ

## Habitants d'un village, selon son niveau (1 : côte, 3 : près du château).
const VILLAGERS := {
	1: {"pauper": 2, "farmer": 3},
	2: {"farmer": 2, "pauper": 1, "militia": 3},
	3: {"merchant": 3, "soldier": 5},
}
const INDOORS := 0.4            ## part des habitants paisibles qui se tiennent chez eux

const NIGHT_NOTICE := 0.7       ## de nuit, les chasseurs remarquent d'autant plus loin
const SNEAK_NOTICE := 0.55      ## part de `notice` contre qui marche au lieu de courir
const HELP_RADIUS := 32.0       ## les semblables à cette distance viennent en renfort

## Crimes : ce qu'il faut pour être vu, et par qui.
const WITNESS_SIGHT := 16.0     ## vol vu par un habitant à cette distance
const ASSAULT_SIGHT := 28.0     ## coup porté à un habitant
const WITNESS_ANGLE := 100.0    ## demi-angle de vue, en degrés
const WITNESS_NEAR := 3.0       ## plus près, il remarque même de dos

## Hors-la-loi : les gardes le cherchent, même sans le voir, et le suivent plus loin.
const ALARM_RADIUS := 90.0      ## au moment du crime, les gardes à cette distance accourent
const SEEK_RADIUS := 60.0       ## ensuite, un garde part à sa recherche dès cette distance
const SEEK_LEASH := 2.0         ## facteur de `leash` pendant cette recherche


static func is_resident(kind: String) -> bool:
	return KINDS[kind].get("resident", false)


## « Un loup » : pour commencer une phrase.
static func title(kind: String) -> String:
	var text: String = KINDS[kind].name
	return text.substr(0, 1).to_upper() + text.substr(1)
