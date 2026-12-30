extends RefCounted
## Lumières du soir et de la nuit : horaires, couleurs, tailles et places. Que des données ;
## light_plan.gd les répartit sur l'île, lights_view.gd les dessine. Les nombres et les
## portées qui dépendent du PC sont dans display_settings.gd. Voir docs/lumieres.md.
##
## Heures « du soir » : de 12 à 36, pour qu'une veillée qui passe minuit reste en un seul
## morceau (25.0 = 1 h du matin, 30.0 = 6 h).

const FADE := 0.25          ## heures pour qu'une lumière monte ou s'éteigne

## Fenêtres des maisons de village. share : part des maisons habitées, par niveau de village ;
## pane_share : part des fenêtres éclairées dans une maison qui veille ; late_share : part des
## maisons qui laissent une chandelle jusqu'à l'aube. Les sortes de « always » veillent
## toutes, fenêtres comprises, et tard (la taverne).
const WINDOWS := {
	"share": {1: 0.55, 2: 0.65, 3: 0.75}, "pane_share": 0.8,
	"on": [18.4, 20.6], "off": [22.5, 26.0], "late_share": 0.25, "late_off": [29.3, 29.9],
	"always": ["tavern", "tavern_house"], "always_on": 18.2, "always_off": 29.5,
	"colors": [Color(1.0, 0.62, 0.22), Color(1.0, 0.72, 0.34), Color(0.98, 0.52, 0.18)],
	"strength": 0.85,
	# De près, la vitre s'efface : [part de l'éclat, distance pleine part, distance plein éclat].
	"near": [0.18, 15.0, 55.0],
}

## Torches des remparts et des portes, lanternes, feux : allumés du soir à l'aube.
const NIGHTFIRE := {"on": [18.6, 19.1], "off": [29.9, 30.2]}

## Halos : rayon (m), couleur (l'alpha règle la force), flicker (amplitude du vacillement).
const HALOS := {
	"window": {"radius": 1.5, "color": Color(1.0, 0.60, 0.22, 0.26), "flicker": 0.03},
	"lantern": {"radius": 0.9, "color": Color(1.0, 0.70, 0.30, 0.55), "flicker": 0.08},
	"torch": {"radius": 1.5, "color": Color(1.0, 0.54, 0.18, 0.60), "flicker": 0.16},
	"hearth": {"radius": 0.9, "color": Color(1.0, 0.50, 0.16, 0.35), "flicker": 0.14},
	"camp": {"radius": 2.4, "color": Color(1.0, 0.48, 0.14, 0.50), "flicker": 0.18},
	# Lieux d'un seul tenant (site_model.gd), objets et meubles au modèle choisi (prop_model.gd) : chaque lanterne a sa
	# taille et sa couleur.
	"site": {"radius": 1.0, "color": Color(1.0, 0.63, 0.29, 0.62), "flicker": 0.06},
}

## Lueur posée au sol (ou au plancher) sous un feu.
const POOLS := {
	"torch": {"radius": 2.6, "color": Color(1.0, 0.52, 0.18, 0.22), "flicker": 0.12},
	"hearth": {"radius": 2.0, "color": Color(1.0, 0.50, 0.16, 0.20), "flicker": 0.12},
	"camp": {"radius": 5.0, "color": Color(1.0, 0.48, 0.14, 0.30), "flicker": 0.15},
	"site": {"radius": 3.0, "color": Color(1.0, 0.63, 0.29, 0.30), "flicker": 0.06},
}

## Vraies lumières dehors (torches, braseros et réverbères, à la couleur de leur feu) : couleur, portée (m), force.
const OMNI := {"color": Color(1.0, 0.60, 0.26), "range": 10.0, "energy": 1.6, "flicker": 0.14}

## Torches sur les murs, par sorte de bâtiment. Chaque place : x en part de la demi-longueur,
## y en mètres au-dessus du pied du mur, face 1 (dehors) ou -1 (dedans).
const WALL_TORCHES := {
	"castle_gate": [[-0.59, 3.2, 1], [0.59, 3.2, 1], [-0.59, 3.2, -1], [0.59, 3.2, -1]],
	"castle_wall": [[-0.79, 4.5, 1], [0.21, 4.5, 1], [-0.625, 4.5, -1], [0.375, 4.5, -1]], # entre ses nervures, à côté des fenêtres et des bannières
}
## Remparts des bourgs : de chaque côté d'un passage, et au milieu d'un pan sur « every ».
const TOWN_WALL := {"gate_x": 0.82, "height": 2.7, "every": 3}

## Réverbères autour du puits (décor seul, comme les clôtures) : leur nombre dans une ville (town_catalog.gd) et dans un
## village, les distances au puits essayées (m), les directions, et la place libre qu'il leur faut autour, loin du milieu
## d'un chemin. Les villages de la côte ont déjà les lanternes de leur modèle.
const STREET_LAMPS := {"town": 4, "village": 2, "reach": [4.6, 5.6, 6.8, 8.2], "turns": 16, "room": 0.7, "road": 2.6}

## Braseros des repaires (décor seul, sans collision) : part du rayon de la salle, angles en
## degrés depuis l'orientation du repaire, hauteur de la flamme (m).
const LAIR_FIRES := {"at": 0.74, "angles": [65.0, 185.0, 305.0], "flame": 0.72}
