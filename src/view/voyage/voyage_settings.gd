extends RefCounted
## La salle d'attente en mer (docs/lobby-bateau.md) : le navire, sa route, l'équipage et la caméra.
## Que des données. Repère du navire : la proue vers -Z, tribord vers +X, la ligne de flottaison à
## y = 0 ; ses cotes sont celles de tools/blender/navire.py.

# --- Le navire ---
const PIECES: Array[String] = ["navire_coque", "navire_pont", "navire_voile"]
const FLAG := {"piece": "navire_flamme", "at": Vector3(0, 15.9, -4.4), "cap": PI, "swing": 0.35, "speed": 0.7}
const COLORS := {"tunic": Color(0.60, 0.55, 0.45), "trim": Color(0.09, 0.20, 0.31)} ## toile et bandes
const DECK := 1.70      ## hauteur du pont (m)
const AFT_DECK := 3.45  ## celle du gaillard d'arrière
## Mer, plus lente que pour la barque : [hauteur (m) ou angle (rad), tours par seconde].
const HEAVE := [0.13, 0.13]
const PITCH := [0.014, 0.11]
const ROLL := [0.022, 0.085]
const WAKE := {"color": Color(1, 1, 1, 0.40), "length": 34.0, "spread": 7.0, "width": 1.5,
		"start": -11.0, "from": 0.8, "to": 4.6}
## Fanaux allumés : [place, portée (m), force].
const LANTERNS: Array[Array] = [[Vector3(-1.05, 5.2, 6.3), 9.0, 1.1], [Vector3(2.9, 5.2, 6.3), 9.0, 1.1]]
const LANTERN_COLOR := Color(1.0, 0.70, 0.38)

# --- Sa route ---
const SPEED := 6.0          ## m/s : un tour de l'île prend une quinzaine de minutes
const OFFSHORE := 85.0      ## entre la côte et le navire (m)
const DRAFT := 2.5          ## il lui faut plus d'eau que cela (m)
const DIRECTIONS := 240     ## directions où l'on mesure la côte
const SMOOTH := 7           ## directions voisines réunies : il coupe devant les baies
const START := 0.12         ## part du tour où il est quand on arrive à bord

# --- En début de partie : le navire d'où vient ma barque (offing.gd) ---
const ALONGSIDE := Vector3(5.6, 0.0, 1.0) ## où la barque accoste, à tribord, côté île
const ROW_SPEED := 3.2      ## m/s : la barque repart vers lui
const ROW_TURN := 0.55      ## rad/s
const PUSH_OFF := {"wait": 5.0, "back": 9.0, "speed": 1.3} ## reste échouée (s), puis recule (m, m/s)
const ARRIVED := 3.0        ## la barque est rendue à moins de cela (m)
const ROW_LIMIT := 150.0    ## s : la barque disparaît quoi qu'il arrive
const HOIST := 6.0          ## s entre le retour de la barque et le départ
const GATHER := 14.0        ## s pour prendre sa vitesse
const AWAY := 240.0         ## s de route avant de disparaître au loin

# --- L'équipage ---
## Les rangs, de l'avant-plan au fond : [travers (m), places]. Le premier arrivé est au milieu.
const ROWS: Array[Array] = [[-0.9, 5], [0.5, 6], [1.9, 5]]
const MIDDLE := 0.9         ## milieu des rangs, le long du pont
const APART := 1.35         ## entre deux personnes d'un rang
const DOOR := Vector3(1.45, DECK, 5.9) ## les nouveaux sortent de la cabine
const WALK := 1.7           ## m/s
const NAME_HEIGHT := 2.12
const NAME_LIFT := 0.27    ## plus haut à chaque rang : les noms ne se couvrent pas
const NAME_FONT := 44
const NAME_PIXEL := 0.0046
## Les marins : [place, cap]. Un homme de barre et une vigie.
const SAILORS: Array[Array] = [[Vector3(0.0, AFT_DECK, 8.75), 0.0], [Vector3(-0.7, 2.55, -10.3), 0.5]]

# --- La caméra ---
const FOV := 42.0
const EYE := Vector3(-7.4, 2.6, 0.0)     ## depuis le milieu du premier rang, à hauteur de pont
const AIM_HEIGHT := 1.85                  ## du pont au point regardé
const WIDE_STEP := 1.15                   ## recul par mètre d'équipage au-delà de « WIDE_FROM »
const WIDE_FROM := 4.0
const ARRIVAL := {"eye": Vector3(-34.0, 9.0, -24.0), "aim": Vector3(0.0, 5.0, -1.0), "seconds": 6.0, "hold": 1.2}
const DRIFT := Vector2(0.35, 0.05)        ## lent balancement : [mètres, tours par seconde]

# --- Le ciel ---
const HOUR := 18.2
const CLOUD := 0.15
const HAZE := 0.25
