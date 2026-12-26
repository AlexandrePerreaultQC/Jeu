extends RefCounted
## Vie des cours de village (village_life.gd) : décor pur, chez chaque joueur. Que des données.

const HEN_YARDS := {1: 3, 2: 2, 3: 1}   ## basses-cours par village, selon son niveau
const HENS := [3, 5]
const DOGS := {1: 1, 2: 2, 3: 2}        ## chiens par village
const CATS := {1: 2, 2: 2, 3: 3}        ## chats par village, près des maisons
const CAT_WALK := 0.45
const CAT_RUN := 4.0
const CAT_FLEE := 2.5                   ## m : il file quand on l'approche autant
const CAT_COLORS: Array[Color] = [Color(0.16, 0.14, 0.13), Color(0.80, 0.48, 0.18), Color(0.55, 0.53, 0.50), Color(0.90, 0.88, 0.84)]
const LINES := {1: 2, 2: 3, 3: 3}       ## cordes à linge par village
const ACTIVE := 60.0                    ## m : au-delà, les bêtes ne bougent plus
const SEEN := 80.0                      ## m : au-delà, rien n'est dessiné
const FLEE := 3.5                       ## m : une poule fuit qui approche autant
const HEN_WALK := 0.5
const HEN_RUN := 3.2
const DOG_WALK := 0.9
const GIVE_UP := 8.0             ## secondes de marche avant de renoncer à un but
const ROAM := 3.0                       ## m autour de leur place
const HEN_COLORS: Array[Color] = [Color(0.92, 0.90, 0.84), Color(0.62, 0.36, 0.18), Color(0.22, 0.20, 0.20)]
const DOG_COLORS: Array[Color] = [Color(0.55, 0.40, 0.24), Color(0.20, 0.17, 0.15), Color(0.72, 0.62, 0.45)]
## Le linge pend au-dessus des têtes (bas à ROPE - DROP = 2,1 m) : il ne cache personne.
const ROPE := 2.75
const DROP := 0.65
const SPAN := 3.2
const CLOTHS: Array[Color] = [Color(0.93, 0.91, 0.85), Color(0.64, 0.24, 0.20), Color(0.25, 0.38, 0.60),
		Color(0.72, 0.60, 0.28)]
