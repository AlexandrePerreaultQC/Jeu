extends RefCounted
## Le convoi à attaquer : toutes ses valeurs. Qu'il ait lieu ou non et à quel moment se règle
## dans match_settings.gd (« convoy », « convoy_time ») ; les gardes et la charrette sont
## des lignes de creature_catalog.gd. Logique : convoy.gd.

const JITTER := 30.0          ## s : départ à l'instant réglé, à plus ou moins ceci près
const CART := "cart"
## Escorte : sorte, place (m) par rapport à la charrette (x : côté, y : vers l'avant),
## et arme à distance éventuelle (Catalog.RANGED).
const ESCORT: Array[Dictionary] = [
	{"kind": "convoy_guard", "at": Vector2(-1.8, 2.2)},
	{"kind": "convoy_guard", "at": Vector2(1.8, 2.2)},
	{"kind": "convoy_guard", "at": Vector2(0.0, -3.0), "ranged": "bow"},
]
## L'attelage (dessin seulement, cart_view.gd) : des chevaux côte à côte devant la charrette.
## across : écarts à l'axe ; ahead : distance de leur milieu à celui de la charrette.
const TEAM := {"kind": "horse", "across": [-0.55, 0.55], "ahead": 2.9}
const DRIVER_AHEAD := 1.15    ## m : le conducteur s'assoit au bord avant de la charrette, devant le chargement
const PASSENGER_BACK := 2.4   ## m : le passager s'assoit d'autant derrière lui, au bord arrière, dos à la route
const SPEED := 1.5            ## m/s de la charrette
const ROUTE_MIN := 150.0      ## longueur d'un trajet entre deux bourgs (m)
const ROUTE_MAX := 900.0
const JOIN_GAP := 20.0        ## m : deux chemins plus proches que ceci se rejoignent
const SLOT_SLACK := 1.2       ## m : à cette distance de sa place, un garde y est
const LOST_GAP := 30.0        ## m : plus loin de sa place et hors de vue, il y est reposé
## Butin répandu quand la charrette est brisée ou l'escorte tombée : « rolls » objets tirés
## comme dans un coffre d'un village de niveau « tier », plus « extra » à coup sûr
## ([sorte, objet, quantité]).
const LOOT := {"tier": 3, "rolls": 6,
		"extra": [["potion", "", 1], ["armor", "", 3], ["arrows", "", 20]]}
const SPILL := Vector2(0.9, 2.2) ## m : distance de chute autour de la charrette
