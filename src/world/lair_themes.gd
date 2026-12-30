extends RefCounted
## L'allure des repaires (lair_catalog.gd « theme ») et des grottes (cave_catalog.gd « theme ») : les modèles qui dessinent
## leurs objets, et les ouvrages dressés dans la salle. Que des données, et de quoi les placer. Une allure de plus : une
## ligne dans THEMES, ses modèles dans assets/decor/objets (tools/concepts/ia/isoles/repaires_du_jeu.py).
##
## props   : sorte (PlaceCatalog.PROPS) -> ses modèles, tirés selon sa teinte, étirés à sa taille.
## low     : les mêmes, pour ce qui est moins haut que cette part de la taille du catalogue.
## bosses  : ne dresse la scène que pour ces versions du boss (les autres ont leur salle à elles, lair_room_settings.gd).
## scene   : [modèle, distance au milieu (m), angle depuis l'entrée (degrés), demi-tour en plus (degrés)] ; un modèle
##           regarde le milieu ; posé au milieu avec l'angle 180, il regarde l'entrée.
## fire    : le modèle des feux. fires : leurs places, si la scène en demande d'autres que le catalogue ; à ciel ouvert,
##           RING_FIRES.
## frame, porch, ahead : dans une grotte, l'étai des galeries, l'ouvrage de chaque entrée, et de combien il s'avance (m).

const IslandData := preload("res://src/world/island_data.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")

const THEMES := {
	# Le cercle des anciens : les sorciers.
	"ancients": {
		"props": {"menhir": ["menhir_1", "menhir_serpent_1"], "bones": ["os_2"], "deadtree": ["arbre_mort_1"]},
		"low": {"share": 0.5, "menhir": ["menhir_rompu_1"]},
		"scene": [["dalle_1", 0.0, 180.0, 0.0], ["porte_anciens_1", 12.5, 125.0, 0.0], ["porte_serpents_1", 12.5, 245.0, 0.0]],
		"fire": "vasque_1",
	},
	# La nécropole : les chevaliers maudits.
	"necropolis": {
		"props": {"ruinwall": ["mur_rompu_2"], "mound": ["gisant_2"], "grave": ["stele_2", "stele_haute_2"], "relic": ["relique_2"],
				"bones": ["os_2"], "deadtree": ["arbre_mort_2"]},
		"scene": [["parvis_2", 0.0, 180.0, 0.0], ["rotonde_2", 0.0, 245.0, 0.0], ["gardien_2", 12.4, 215.0, 0.0],
				["gardien_2", 12.4, 245.0, 0.0], ["gardien_2", 12.4, 275.0, 0.0]],
		"fire": "vasque_2",
	},
	# La carcasse du colosse : le troll.
	"colossus": {
		"props": {"boulder": ["poing_3", "roche_3"], "bones": ["os_3"], "deadtree": ["arbre_mort_3"]},
		"bosses": ["troll"],
		"scene": [["cage_3", 0.0, 180.0, 0.0], ["crane_3", 13.4, 180.0, 0.0]],
		"fire": "vasque_3", "fires": [[12.0, 9.0], [-3.0, -11.0], [31.0, 5.5]],
	},
	# Les grottes.
	"mine": {"props": {"boulder": ["tremie_1", "fourneau_1"]}, "frame": "cadre_1", "porch": "portail_1", "ahead": 1.2},
	"temple": {"props": {"boulder": ["sphere_2", "souche_2"]}, "frame": "doubleau_2", "porch": "facade_2", "ahead": 0.4},
	"crystals": {"props": {"boulder": ["cristal_3"]}, "frame": "cotes_3", "porch": "gueule_3", "ahead": 0.0},
}
## Les feux d'un repaire à ciel ouvert : à cette part du rayon de la salle, à ces angles de l'entrée.
const RING_FIRES := {"at": 0.74, "angles": [65.0, 185.0, 305.0]}
const FIRE_FOOT := 1.1 ## m : le rayon de sol plat qu'il faut à un feu
const FIRE_STEP := 0.25 ## m : le dénivelé toléré sous lui
## Ce que la simulation connaît de chaque ouvrage : [x, z, taille, tour en degrés], vers +z ce qu'il regarde.
const SOLID := "lair_post"
const RIB := Vector3(1.9, 2.0, 0.9) ## le pied d'une côte
const SOLIDS := {
	"porte_anciens_1": [[-2.35, 0.0, Vector3(2.5, 5.8, 1.7), 0.0], [2.15, 0.0, Vector3(2.5, 5.8, 1.7), 0.0]],
	"porte_serpents_1": [[-2.05, 0.0, Vector3(2.6, 5.4, 1.7), 0.0], [2.2, 0.0, Vector3(2.4, 5.4, 1.7), 0.0]],
	"rotonde_2": [[-3.36, -12.56, Vector3(2.3, 4.6, 2.3), 15.0], [3.36, -12.56, Vector3(2.3, 4.6, 2.3), -15.0],
			[-9.19, -9.19, Vector3(2.3, 4.6, 2.3), 45.0], [9.19, -9.19, Vector3(2.3, 4.6, 2.3), -45.0]],
	"gardien_2": [[0.0, 0.0, Vector3(2.8, 4.5, 2.2), 0.0]],
	"cage_3": [[-13.0, -9.0, RIB, 0.0], [13.0, -9.0, RIB, 0.0], [-13.0, -6.9, RIB, 0.0], [13.0, -6.9, RIB, 0.0],
			[-14.0, -4.8, RIB, 0.0], [14.0, -4.8, RIB, 0.0], [-14.5, -2.6, RIB, 0.0], [14.5, -2.6, RIB, 0.0],
			[-14.5, -0.5, RIB, 0.0], [14.5, -0.5, RIB, 0.0], [-14.35, 1.7, RIB, 0.0], [-13.9, 3.8, RIB, 0.0],
			[13.9, 3.8, RIB, 0.0], [-13.25, 5.95, RIB, 0.0], [13.25, 5.95, RIB, 0.0]],
	"crane_3": [[0.3, 0.0, Vector3(4.8, 4.5, 5.0), 0.0]],
	"vasque_1": [[0.0, 0.0, Vector3(1.0, 1.2, 1.0), 0.0]],
	"vasque_2": [[0.0, 0.0, Vector3(0.9, 1.4, 0.9), 0.0]],
	"vasque_3": [[0.0, 0.0, Vector3(1.0, 1.25, 1.0), 0.0]],
}


## Le modèle de cet objet d'un repaire et son étirement, [] s'il garde la forme commune.
static func prop(b: Dictionary) -> Array:
	var theme: Dictionary = THEMES.get(b.get("theme", ""), {})
	var full: Vector3 = PlaceCatalog.PROPS[b.kind].size
	var models: Array = theme.get("props", {}).get(b.kind, [])
	var low: Dictionary = theme.get("low", {})
	if low.has(b.kind) and b.size.y < full.y * float(low.share):
		models = low[b.kind]
	return [models[mini(int(float(b.tint) * models.size()), models.size() - 1)], (b.size as Vector3) / full] if not models.is_empty() else []


## Les ouvrages dressés dans ce repaire : [modèle, sa place dans l'île].
static func scene(lair: Dictionary) -> Array[Array]:
	var out: Array[Array] = []
	if not staged(lair):
		return out
	for piece: Array in THEMES[lair.spec.theme].scene:
		var angle := float(lair.rot) + deg_to_rad(piece[2])
		var p: Vector2 = lair.pos + Vector2.from_angle(angle) * float(piece[1])
		out.append([piece[0], Transform3D(Basis(Vector3.UP, PI * 1.5 - angle + deg_to_rad(piece[3])), Vector3(p.x, lair.y, p.y))])
	return out


## Ce repaire a-t-il sa scène, pour le boss qui l'habite cette partie ?
static func staged(lair: Dictionary) -> bool:
	var theme: Dictionary = THEMES[lair.spec.theme]
	return lair.boss in theme.get("bosses", [lair.boss])


## Où brûlent les feux d'un repaire, posés au sol. Dans une caverne, là où il n'est pas plat sous l'un d'eux (parois de la
## galerie), il est ramené vers l'axe.
static func fires(data: IslandData, lair: Dictionary) -> PackedVector3Array:
	if not lair.spec.has("fires"): # à ciel ouvert
		return ring_fires(lair)
	var out := PackedVector3Array()
	var dir := Vector2.from_angle(lair.rot)
	for at: Array in _hall_fires(lair):
		var p := Vector2.ZERO
		var low := 0.0
		for k in 9:
			p = lair.pos + dir * float(at[0]) + dir.orthogonal() * float(at[1]) * (1.0 - k * 0.1)
			low = data.low_ground(p.x, p.y, FIRE_FOOT)
			if data.height_at(p.x, p.y) - low <= FIRE_STEP:
				break
		out.append(Vector3(p.x, low, p.y))
	return out


## [vers l'entrée, en travers] (m).
static func _hall_fires(lair: Dictionary) -> Array:
	if staged(lair):
		return THEMES[lair.spec.theme].get("fires", lair.spec.fires)
	# Une salle à thème (lair_room_settings.gd) a ses propres lueurs : ne restent que les feux de la galerie.
	return lair.spec.fires.filter(func(at: Array) -> bool: return Vector2(at[0], at[1]).length() > float(lair.radius) + 2.0)


## Celles d'un repaire à ciel ouvert.
static func ring_fires(lair: Dictionary) -> PackedVector3Array:
	var out := PackedVector3Array()
	for degrees: float in RING_FIRES.angles:
		var p: Vector2 = lair.pos + Vector2.from_angle(float(lair.rot) + deg_to_rad(degrees)) * float(lair.radius) * float(RING_FIRES.at)
		out.append(Vector3(p.x, lair.y, p.y))
	return out


static func fire(lair: Dictionary) -> String:
	return THEMES[lair.spec.theme].fire


## Les blocs pleins d'un ouvrage posé là, pour IslandData.buildings.
static func solids(model: String, xf: Transform3D) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for box: Array in SOLIDS.get(model, []):
		out.append({"kind": SOLID, "pos": xf * Vector3(box[0], 0.0, box[1]), "rot": xf.basis.get_euler().y + deg_to_rad(box[3]),
				"size": box[2], "tint": 0.5, "lair": true})
	return out


## L'ouvrage de cette entrée, tourné vers dehors.
static func porch(theme: String, at: Vector3, out: Vector2) -> Array:
	return [THEMES[theme].porch, Transform3D(Basis(Vector3.UP, PI * 0.5 - out.angle()),
			at + Vector3(out.x, 0.0, out.y) * float(THEMES[theme].ahead))]


## Un étai en travers de cette galerie.
static func frame(theme: String, at: Vector3, along: Vector2) -> Array:
	return [THEMES[theme].frame, Transform3D(Basis(Vector3.UP, PI * 0.5 - along.angle()), at)]


## Tous les modèles de ces allures, sans doublon.
static func models() -> Array[String]:
	var out: Array[String] = []
	for theme: Dictionary in THEMES.values():
		var names: Array = [theme.get("fire", ""), theme.get("frame", ""), theme.get("porch", "")]
		for kind: String in theme.props:
			names.append_array(theme.props[kind])
		for kind: String in theme.get("low", {}):
			if kind != "share":
				names.append_array(theme.low[kind])
		for piece: Array in theme.get("scene", []):
			names.append(piece[0])
		for name: String in names:
			if name != "" and not name in out:
				out.append(name)
	return out
