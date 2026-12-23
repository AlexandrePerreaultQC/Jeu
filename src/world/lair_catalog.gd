extends RefCounted
## Repaires des mini-boss : la forme de chaque lieu et où le bâtir. Que des données ;
## lair_plan.gd les bâtit, lair_mesh.gd les dessine. Le boss lui-même : creature_catalog.gd
## (KINDS) et ses attaques : creatures/boss_catalog.gd.
##
## zone : bande « inland » (0 rivage, 1 centre). radius : rayon de la salle (m), jusqu'au
## milieu de l'enceinte. ring : segments de l'enceinte : sorte (PlaceCatalog.PROPS), nombre,
## taille (longueur, hauteur, épaisseur) et « gaps » : indices laissés ouverts (entrées).
## cover : [sorte, distance au centre, angle en degrés, taille] : où s'abriter dans la salle.
## outer : blocs au-delà de l'enceinte [sorte, nombre, distance en plus, taille].

const LAIRS := {
	"troll_cave": {
		"name": "Caverne du troll", "boss": "troll", "zone": [0.30, 0.75], "radius": 19.0,
		"ring": {"kind": "crag", "count": 20, "size": Vector3(7.0, 8.0, 6.0), "gaps": [0, 1, 10, 11]},
		"cover": [["boulder", 8.0, 45.0, Vector3(2.6, 3.2, 2.6)], ["boulder", 8.5, 135.0, Vector3(2.4, 2.8, 2.4)],
				["boulder", 8.0, 225.0, Vector3(2.6, 3.0, 2.6)], ["boulder", 8.5, 315.0, Vector3(2.4, 3.4, 2.4)]],
		"outer": ["crag", 12, 5.0, Vector3(7.0, 11.0, 6.0)],
		# Sol de roche nue, et voûte de rocher ouverte au milieu (hauteurs en mètres) :
		# inner : rayon de l'ouverture ; height : dessous de la voûte, au-dessus des têtes ;
		# arch : de combien elle monte au-dessus des entrées.
		"floor": Color(0.23, 0.20, 0.19),
		"roof": {"inner": 8.5, "height": 7.2, "thick": 1.6, "arch": 0.8},
	},
	"standing_stones": {
		"name": "Cercle des pierres levées", "boss": "sorcerer", "zone": [0.45, 0.85], "radius": 17.0,
		"ring": {"kind": "menhir", "count": 12, "size": Vector3(2.4, 6.5, 1.6), "gaps": []},
		"cover": [["menhir", 7.5, 30.0, Vector3(2.0, 4.0, 1.4)], ["menhir", 7.5, 150.0, Vector3(2.0, 4.0, 1.4)],
				["menhir", 7.5, 270.0, Vector3(2.0, 4.0, 1.4)]],
		"outer": [],
	},
	"cursed_field": {
		"name": "Champ du chevalier maudit", "boss": "cursed_knight", "zone": [0.25, 0.65], "radius": 19.0,
		"ring": {"kind": "ruinwall", "count": 18, "size": Vector3(6.4, 3.0, 1.2), "gaps": [0, 4, 5, 9, 13, 14]},
		"cover": [["grave", 7.0, 20.0, Vector3(1.4, 2.2, 0.6)], ["grave", 9.5, 100.0, Vector3(1.4, 2.2, 0.6)],
				["grave", 7.0, 170.0, Vector3(1.4, 2.2, 0.6)], ["grave", 9.5, 250.0, Vector3(1.4, 2.2, 0.6)],
				["grave", 7.5, 320.0, Vector3(1.4, 2.2, 0.6)]],
		"outer": [],
	},
}

## Distances minimales (m) entre le bord d'un repaire et le reste.
const GAP := {"village": 40.0, "road": 8.0, "river": 10.0, "spawn": 90.0, "castle": 230.0,
		"place": 40.0, "lair": 220.0}
const CENTRE := [240.0, 720.0]  ## distance du centre de l'île où chercher (la brume finale)
const CANDIDATES := 4000
const KEEP := 30                ## places convenables comparées : la plus plate gagne
const MAX_RELIEF := 9.0         ## dénivelé toléré avant aplanissement (m)
const BLEND := 16.0             ## largeur du raccord au terrain voisin (m)
