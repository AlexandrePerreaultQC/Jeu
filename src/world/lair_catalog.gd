extends RefCounted
## Repaires des mini-boss : la forme de chaque lieu et où le bâtir. Que des données ;
## lair_plan.gd les bâtit, lair_mesh.gd les dessine. Le boss lui-même : creature_catalog.gd
## (KINDS) et ses attaques : creatures/boss_catalog.gd.
##
## bosses : les versions du boss qui peuvent y vivre ; une seule par île (boss_versions.gd).
## zone : bande « inland » (0 rivage, 1 centre). radius : rayon de la salle (m), jusqu'au
## milieu de l'enceinte. ring : segments de l'enceinte : sorte (PlaceCatalog.PROPS), nombre,
## taille (longueur, hauteur, épaisseur) et « gaps » : indices laissés ouverts (entrées).
## massif (facultatif) : le repaire est creusé dans une montagne élevée pour lui.
## cover : [sorte, distance au centre, angle en degrés, taille] : où s'abriter dans la salle.
## outer : blocs au-delà de l'enceinte [sorte, nombre, distance en plus, taille].
## ragged (dans ring, facultatif) : enceinte écroulée plutôt que ronde : chaque segment
## s'écarte de « in » à « out » m, glisse le long du cercle (shift, part d'un pas), change de
## taille (scale) et manque avec la chance « missing ».
## theme : son allure (lair_themes.gd) : les modèles de ses objets, sa scène, ses feux.
## around : les abords (lair_surroundings.gd) : sol abîmé (ground, strength) plein à « near »
## m du centre et fondu à « far » ; « core » : marge nue autour de la salle ; dead : part des
## arbres ôtés qui restent morts ; clues : restes semés.

const LAIRS := {
	"troll_cave": {
		"name": "Caverne du troll", "bosses": ["troll", "troll_epaves", "troll_clochers"], "zone": [0.30, 0.75], "radius": 21.0, "theme": "colossus",
		"ring": {"kind": "rockwall", "count": 22, "size": Vector3(7.0, 9.0, 5.0), "gaps": [21, 0, 1]},
		"cover": [["boulder", 9.0, 45.0, Vector3(2.6, 3.2, 2.6)], ["boulder", 9.5, 135.0, Vector3(2.4, 2.8, 2.4)],
				["boulder", 9.0, 225.0, Vector3(2.6, 3.0, 2.6)], ["boulder", 9.5, 315.0, Vector3(2.4, 3.4, 2.4)]],
		"outer": [],
		"floor": Color(0.20, 0.17, 0.16),
		"around": {"ground": Color(0.27, 0.21, 0.15), "strength": 0.9, "near": 48.0, "far": 105.0,
				"core": 2.0, "dead": 0.0, "clues": [
					{"kind": "bones", "count": 22, "from": 40.0, "to": 100.0, "arc": 80.0, "size": Vector3(1.6, 0.5, 1.6)},
					{"kind": "deadtree", "count": 9, "from": 55.0, "to": 100.0, "arc": 110.0, "size": Vector3(1.0, 5.0, 1.0)},
					{"kind": "cart", "count": 2, "from": 55.0, "to": 90.0, "arc": 50.0, "size": Vector3(2.6, 1.2, 1.4)},
				]},
		# La montagne creusée (massif.gd relève le terrain, cave_mesh.gd pose la voûte). Rayons
		# depuis le milieu de la salle : floor, sol plat ; rim, haut de la paroi ; crest, bord
		# de la falaise ; cliff, son pied (infranchissable à pied) ; foot, fin des éboulis.
		# height : hauteur de la crête au-dessus du sol ; back : de plus au fond ; talus : haut
		# des éboulis ; rugged : irrégularité. half et bank : demi-largeur plate de la gorge
		# d'entrée et pied de ses parois pleines ; approach : raccord au terrain au-delà du pied.
		# cap : rayon de la voûte ; ceiling : son dessous au milieu, drop : de combien il
		# descend au bord ; peak : sommet. tunnel : dessous de la galerie ; mouth : rayon de
		# la bouche dans la falaise. max_relief : dénivelé naturel toléré sous la montagne.
		"massif": {"floor": 23.0, "rim": 29.0, "crest": 35.0, "cliff": 45.0, "foot": 66.0,
				"height": 24.0, "back": 14.0, "talus": 4.0, "rugged": 0.26,
				"half": 6.5, "bank": 11.0, "approach": 16.0,
				"cap": 29.0, "ceiling": 15.0, "drop": 4.0, "peak": 48.0, "lean": 9.0,
				"tunnel": 9.5, "mouth": 41.0, "max_relief": 30.0,
				"trees": 90, "rocks": 26,
				# Torches des parois : [départ vers l'entrée, en travers, direction en degrés].
				"torches": [[0.0, 0.0, 85.0], [0.0, 0.0, -85.0], [0.0, 0.0, 155.0], [0.0, 0.0, -155.0],
						[31.0, 0.0, 90.0], [31.0, 0.0, -90.0]]},
		# Braseros qui brûlent jour et nuit : [vers l'entrée, en travers] (m).
		"fires": [[5.5, 14.5], [-15.5, 0.0], [5.5, -14.5], [31.0, 5.5]],
	},
	"standing_stones": {
		"name": "Cercle des pierres levées", "bosses": ["sorcerer", "sorcerer_raven"], "zone": [0.45, 0.85], "radius": 17.0, "theme": "ancients",
		"ring": {"kind": "menhir", "count": 12, "size": Vector3(2.4, 6.0, 1.6), "gaps": [],
				"ragged": {"in": 1.0, "out": 5.0, "shift": 0.4, "scale": [0.4, 1.35], "missing": 0.2}},
		"around": {"ground": Color(0.30, 0.27, 0.34), "strength": 0.85, "near": 14.0, "far": 62.0,
				"core": 1.0, "dead": 0.45, "clues": [
					{"kind": "menhir", "count": 9, "from": 25.0, "to": 58.0, "size": Vector3(1.0, 2.4, 0.8)},
					{"kind": "bones", "count": 12, "from": 15.0, "to": 45.0, "size": Vector3(1.3, 0.4, 1.3)},
					{"kind": "deadtree", "count": 8, "from": 23.0, "to": 55.0, "size": Vector3(1.0, 4.5, 1.0)},
				]},
		"cover": [["menhir", 7.5, 30.0, Vector3(2.0, 4.0, 1.4)], ["menhir", 7.5, 150.0, Vector3(2.0, 4.0, 1.4)],
				["menhir", 7.5, 270.0, Vector3(2.0, 4.0, 1.4)]],
		"outer": [],
	},
	"cursed_field": {
		"name": "Champ du chevalier maudit", "bosses": ["cursed_knight", "knight_thorns", "knight_swords"],
		"zone": [0.25, 0.65], "radius": 19.0, "theme": "necropolis",
		"ring": {"kind": "ruinwall", "count": 16, "size": Vector3(5.6, 2.8, 1.2), "gaps": [0, 4, 9, 13],
				"ragged": {"in": 0.5, "out": 6.0, "shift": 0.45, "scale": [0.8, 1.2], "missing": 0.35}},
		"around": {"ground": Color(0.38, 0.30, 0.17), "strength": 0.9, "near": 16.0, "far": 66.0,
				"core": 1.0, "dead": 0.35, "clues": [
					{"kind": "relic", "count": 22, "from": 12.0, "to": 55.0, "size": Vector3(0.6, 1.5, 0.6)},
					{"kind": "grave", "count": 10, "from": 23.0, "to": 55.0, "size": Vector3(1.1, 2.2, 0.5)},
					{"kind": "bones", "count": 10, "from": 14.0, "to": 45.0, "size": Vector3(1.4, 0.4, 1.4)},
					{"kind": "ruinwall", "count": 5, "from": 28.0, "to": 55.0, "size": Vector3(3.6, 2.4, 0.8)},
					{"kind": "cart", "count": 2, "from": 24.0, "to": 45.0, "size": Vector3(2.6, 1.2, 1.4)},
				]},
		"cover": [["mound", 0.0, 0.0, Vector3(1.8, 0.35, 2.8)], ["grave", 4.5, 180.0, Vector3(1.6, 2.4, 0.6)],
				["grave", 7.0, 20.0, Vector3(1.4, 2.2, 0.6)], ["grave", 9.5, 100.0, Vector3(1.4, 2.2, 0.6)],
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
