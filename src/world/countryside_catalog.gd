extends RefCounted
## La campagne : bosquets (arbres géants, marais aux lucioles, pierres levées) et fermes.
## Tout ce qui se règle est ici ; countryside.gd pose, view/countryside_view.gd dessine.
## Une ferme est aussi l'entrée « farm » de PlaceCatalog (maisons, moutons, coffre).

## count : bosquets visés ; radius (m) ; zones : bande « inland » ; relief : dénivelé toléré
## (m) sur le disque ; road : distance minimale aux chemins (m) au cœur ; flatten : sol nivelé.
const GROVES := {
	"swamp": {"count": 2, "radius": 40.0, "zones": [0.09, 0.62], "relief": 11.0, "road": 6.0,
			"flatten": true, "ground": Color(0.21, 0.27, 0.15), "clears": ["oak", "pine", "palm", "rock"]},
	"giants": {"count": 2, "radius": 55.0, "zones": [0.18, 0.62], "relief": 16.0, "road": 0.0,
			"flatten": false, "ground": Color(0.22, 0.33, 0.13), "clears": ["oak", "pine", "palm"]},
	"stones": {"count": 2, "radius": 55.0, "zones": [0.18, 0.62], "relief": 12.0, "road": 8.0,
			"flatten": false, "ground": Color(0.56, 0.37, 0.14), "clears": ["oak", "pine", "palm"]},
}
## Le premier bosquet de chaque sorte se contente d'un sol plus accidenté si rien d'autre ne convient : le dénivelé
## toléré (relief) est multiplié par chacun de ces facteurs, tour à tour.
const EASES := [1.0, 1.4, 1.8]
## Plantations, un essai tous les « gap » mètres entre les parts « from » et « to » du rayon :
## « chance » de planter, « kinds » tirés au hasard, « scale » mini et maxi.
const PLANTS := {
	"giants": [
		{"kinds": ["giant"], "gap": 19.0, "chance": 0.85, "from": 0.0, "to": 0.85, "scale": [0.85, 1.15]},
		{"kinds": ["oak", "oak", "birch"], "gap": 10.0, "chance": 0.34, "from": 0.0, "to": 1.0, "scale": [0.6, 0.9]},
	],
	"swamp": [
		{"kinds": ["snag"], "gap": 8.0, "chance": 0.6, "from": 0.0, "to": 0.82, "scale": [0.85, 1.35]},
		{"kinds": ["pine"], "gap": 7.0, "chance": 0.55, "from": 0.8, "to": 1.0, "scale": [0.8, 1.2]},
	],
	"stones": [
		{"kinds": ["maple", "maple", "maple", "birch", "pine"], "gap": 8.5, "chance": 0.62,
				"from": 0.27, "to": 1.0, "scale": [0.8, 1.2]},
	],
}
## Marais : mares là où le bruit dépasse « threshold », creusées de « depth » sous le sol nivelé,
## eau à « surface » sous lui. Passerelle en arc, herbes hautes pour s'accroupir, lucioles.
const SWAMP := {"depth": 0.65, "surface": 0.22, "period": 19.0, "threshold": 0.0, "reach": 0.8,
		# « half » : demi-largeur en travers et demi-longueur le long de l'arc d'un tronçon
		# (ils se chevauchent un peu) ; « edge » : bord en pente (45°) pour y monter depuis l'eau ; « bottom » et « top » autour de sa position ; « boards » planches.
		"planks": {"radius": 17.0, "step": 1.7, "arc": 3.6, "half": Vector2(1.05, 0.95),
				"bottom": -0.05, "top": 0.08, "boards": 3, "gap": 0.07, "edge": 0.7},
		"tufts": 46, "fireflies": 70, "firefly_height": [0.5, 2.6]}
## Cercle de pierres : « stones » pierres à « ring » mètres du cristal.
const CIRCLE := {"stones": 9, "ring": 8.5, "crystal_scale": 1.25}

## Fermes. radius : sol nivelé ; skirt : talus autour ; relief : dénivelé toléré avant de niveler.
const FARM := {"radius": 34.0, "skirt": 18.0, "relief": 9.0, "zones": [0.10, 0.52], "by_the_sea": 1}
## Plan d'une ferme (repère du lieu : la façade des maisons regarde +z).
const HAYSTACKS := [Vector2(-20, -13), Vector2(21, -12), Vector2(1, -21)]
## Champs : [centre, culture] ; chacun fait FIELD_SIZE.
const FIELDS := [[Vector2(-13, 2), "wheat"]]
const FIELD_SIZE := Vector3(18, 0.3, 12)
## Clôtures (sans collision : on les enjambe), en lignes brisées.
const FENCES := [
	# L'enclos à moutons, ouvert d'un côté.
	[Vector2(5, 7), Vector2(5, -6), Vector2(23, -6), Vector2(23, 11), Vector2(5, 11), Vector2(5, 10)],
	# L'allée entre les deux vergers.
	[Vector2(-3, 14), Vector2(-3, 30)],
	[Vector2(3, 14), Vector2(3, 30)],
]
## Les deux battants de l'enclos, ouverts vers la cour : [leur gond, vers où ils s'ouvrent] (décor sans collision aussi).
const GATES := [[Vector2(5, 10), Vector2(-0.94, 0.34)], [Vector2(5, 7), Vector2(-0.94, -0.34)]]
const ORCHARD := {"rows": [17.0, 25.0], "columns": [-20.0, -13.0, -7.0, 7.0, 13.0, 20.0]}
