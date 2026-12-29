extends RefCounted
## Décor plein des bourgs et de la cour du château : ce qu'on y pose selon la richesse, et
## les distances à respecter. Chaque sorte est aussi une entrée de PlaceCatalog.PROPS (sa
## boîte de collision, x le long du mur) et un modèle par style de lieu dans view/prop_looks.gd.
##
## wall : sortes posées contre le dos ou les côtés des maisons, wall_count visées
## square : sortes posées sur la place, autour du puits (une de chaque entrée)

const VILLAGES := {
	1: {"wall": ["hay", "firewood", "barrels", "hay", "firewood"], "wall_count": 7,
			"square": ["cart"]},
	2: {"wall": ["barrels", "firewood", "crates", "hay", "barrels"], "wall_count": 10,
			"square": ["stall", "stall", "cart"]},
	3: {"wall": ["barrels", "crates", "barrels", "crates"], "wall_count": 12,
			"square": ["stall", "stall", "stall", "stall", "cart"]},
}
## Cour du château : contre la face intérieure des remparts, par côté.
const COURT := {"kinds": ["crates", "rack", "barrels", "hay", "cart"], "per_side": 4,
		"along": [13.0, 45.0]} ## distance au milieu du côté (le passage des portes reste libre)

const WALL_GAP := 0.12     ## du mur au décor
const PASSAGE := 1.4       ## largeur gardée libre entre un décor et tout autre bâtiment
const PORCH_SIDE := 1.2    ## de chaque côté d'une porte
const PORCH_EXTRA := 2.0   ## au-delà du devant de porte du générateur
const COURT_MOUTH := 6.0   ## dégagé au-delà du bord d\'une maison à ailes : la sortie de sa cour
const ROAD_GAP := 4.0      ## du milieu d'une route
const WELL_GAP := 4.5
const SQUARE := [5.5, 0.55] ## du puits : au moins (m), au plus (part du rayon du village)
const RAMPART_GAP := 10.0  ## des remparts des bourgs, pour leurs escaliers
const FLAT := 0.15         ## dénivelé toléré sous un décor
const TRIES := 40          ## essais par décor
