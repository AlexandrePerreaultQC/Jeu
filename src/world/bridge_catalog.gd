extends RefCounted
## Les ponts (choix d'Alexandre du 30 décembre 2026 : planches 119.1 à 119.3) : quel modèle va où, de combien il se bombe,
## et ce qui, sur ses côtés, arrête un corps ou une flèche. Aucun nœud de scène. Une sorte de plus : une ligne ici et son
## modèle (tools/concepts/ia/isoles/ponts_du_jeu.py).
##
## family : son modèle s'appelle « pont<longueur>_<famille> »
## floor  : bruit des pas (audio/surface.gd)
## lengths: longueurs dessinées (m) ; un pont prend la plus proche et l'étire
## rise   : hauteur du milieu au-dessus des bouts, en part de la demi-longueur (moins : il se creuse)
## solids : [où (part de la demi-longueur, écart à l'axe en m), taille] : montants des portails, tourelles, pieux

const IslandData := preload("res://src/world/island_data.gd")
const Styles := preload("res://src/world/island_styles.gd")

const SOLID := "bridge_post" ## sorte de PlaceCatalog.PROPS
const STEPS := 8             ## morceaux droits qui suivent la courbe d'un tablier, pour les collisions
const RAIL := 1.15           ## hauteur des garde-corps (m)
const DEPTH := 0.45          ## épaisseur du tablier (m)
const FOOT := -1.8           ## bas des piles des modèles (m, sous les bouts) ; plus bas, l'affichage les prolonge

const KINDS := {
	Styles.MIST: {"family": 1, "floor": "wood", "lengths": [18.0], "rise": 0.0, "solids": [
			[Vector2(-1, -3.24), Vector3(1.15, 3.3, 0.4)], [Vector2(-1, 3.24), Vector3(1.15, 3.3, 0.4)],
			[Vector2(1, -3.24), Vector3(1.15, 3.3, 0.4)], [Vector2(1, 3.24), Vector3(1.15, 3.3, 0.4)]]},
	Styles.GUILD: {"family": 2, "floor": "stone", "lengths": [13.0, 18.0, 24.0], "rise": 0.083, "solids": [
			[Vector2(-0.55, -3.66), Vector3(1.0, 2.6, 1.0)], [Vector2(0.55, 3.66), Vector3(1.0, 2.6, 1.0)]]},
	Styles.SEA: {"family": 3, "floor": "wood", "lengths": [18.0], "rise": -0.030, "solids": [
			[Vector2(-1, -3.5), Vector3(0.5, 3.0, 0.5)], [Vector2(-1, 3.5), Vector3(0.5, 3.0, 0.5)],
			[Vector2(1, -3.5), Vector3(0.5, 3.0, 0.5)], [Vector2(1, 3.5), Vector3(0.5, 3.0, 0.5)],
			[Vector2(-0.55, -3.36), Vector3(0.7, 2.3, 0.7)], [Vector2(-0.55, 3.36), Vector3(0.7, 2.3, 0.7)],
			[Vector2(0.55, -3.36), Vector3(0.7, 2.3, 0.7)], [Vector2(0.55, 3.36), Vector3(0.7, 2.3, 0.7)]]},
}


## Donne à chaque pont son style ; ceux de pierre (canaux, château) ont toujours celui des hauts bourgs. Aucun chemin ne
## passe un pont sur la plage même : le plus proche du rivage prend celui de la mer. Sans tirage.
static func dress(data: IslandData) -> void:
	var nearest := {}
	var least := INF
	for bridge in data.bridges:
		var stone: bool = bridge.get("stone", false)
		var style := Styles.at(data, bridge.pos.x, bridge.pos.z)
		bridge.style = style if KINDS.has(style) and not stone else Styles.GUILD
		var inland: float = data.inland[data.index_at(bridge.pos.x, bridge.pos.z)]
		if not stone and inland < least:
			least = inland
			nearest = bridge
	if not nearest.is_empty():
		nearest.style = Styles.SEA
	for bridge in data.bridges:
		bridge.rise = float(KINDS[bridge.style].rise) * float(bridge.length) * 0.5


## Hauteur du tablier au-dessus de ses bouts, à cette part de la demi-longueur (0 : le milieu, 1 ou -1 : un bout).
static func arch(rise: float, share: float) -> float:
	return rise * (1.0 - share * share)


## [modèle, étirement le long du pont].
static func model(bridge: Dictionary) -> Array:
	var kind: Dictionary = KINDS[bridge.style]
	var best: float = kind.lengths[0]
	for length: float in kind.lengths:
		if absf(length - bridge.length) < absf(best - bridge.length):
			best = length
	return ["pont%d_%d" % [int(best), kind.family], float(bridge.length) / best]


## Tous les modèles, pour les préparer et les essayer.
static func models() -> Array[String]:
	var out: Array[String] = []
	for style: int in KINDS:
		for length: float in KINDS[style].lengths:
			out.append("pont%d_%d" % [int(length), KINDS[style].family])
	return out


## Les blocs pleins de ce pont, dans son repère : [milieu du pied (x, z), taille].
static func solids(bridge: Dictionary) -> Array:
	return KINDS[bridge.style].solids.map(func(s: Array) -> Array:
		return [Vector2(s[0].x * float(bridge.length) * 0.5, s[0].y), s[1]])
