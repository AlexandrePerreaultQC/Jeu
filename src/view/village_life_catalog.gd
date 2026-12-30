extends RefCounted
## Vie des cours de village (village_life.gd) : décor pur, chez chaque joueur. Que des données.

const HEN_YARDS := {1: 3, 2: 2, 3: 1}   ## basses-cours par village, selon son niveau
const HENS := [3, 5]
const DOGS := {1: 1, 2: 2, 3: 2}        ## chiens par village
const CATS := {1: 2, 2: 2, 3: 3}        ## chats par village, près des maisons
const LINES := {1: 2, 2: 3, 3: 3}       ## cordes à linge par village
const ACTIVE := 60.0                    ## m : au-delà, les bêtes ne bougent plus
const SEEN := 80.0                      ## m : au-delà, rien n'est dessiné
## Allure de chaque bête de cour (m/s) ; flee : elle fuit qui approche autant (m, 0 : jamais) ; room : elle ne marche pas plus près d'un mur (m).
## Son allure à l'écran : « small », une petite bête (small_beasts.gd) de cette taille ; « beast », une bête à quatre pattes
## (animal_view.gd) ; sinon une forme toute simple, à ses couleurs. Les deux premières ont trois variantes : celle du village
## (island_styles.gd).
const PETS := {
	"hen": {"walk": 0.5, "run": 3.2, "flee": 3.5, "room": 0.2, "small": "poule", "size": 1.0},
	"dog": {"walk": 0.9, "run": 0.9, "flee": 0.0, "room": 0.6, "beast": "chien"},
	"cat": {"walk": 0.45, "run": 4.0, "flee": 2.5, "room": 0.2, "colors": [Color(0.16, 0.14, 0.13), Color(0.80, 0.48, 0.18), Color(0.55, 0.53, 0.50), Color(0.90, 0.88, 0.84)]},
}
const TURN := 9.0                ## vivacité avec laquelle elle se tourne vers son but (par seconde)
## La poule. stride : ses pattes, en radians par mètre ; bob : la tête marque le pas (part du geste de picorer) ; peck : à
## l'arrêt, elle picore [tours par seconde, part du tour bec au sol, coups de bec par seconde, leur ampleur] ; flap : en fuite, ses
## ailes [ouvertes, battement, vitesse] ; tail : queue levée en fuite.
const HEN := {"stride": 21.0, "bob": 0.08, "peck": [0.19, 0.6, 2.6, 0.22], "flap": [0.45, 0.35, 42.0], "tail": 0.6}
const GIVE_UP := 8.0             ## secondes de marche avant de renoncer à un but
const ROAM := 3.0                       ## m autour de leur place
## Le linge pend au-dessus des têtes (bas à ROPE - DROP = 2,1 m) : il ne cache personne.
const ROPE := 2.75
const DROP := 0.65
const SPAN := 3.2
const CLOTHS: Array[Color] = [Color(0.93, 0.91, 0.85), Color(0.64, 0.24, 0.20), Color(0.25, 0.38, 0.60),
		Color(0.72, 0.60, 0.28)]
