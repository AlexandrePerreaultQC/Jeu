extends RefCounted
## Les manières de chaque bête : ses allures, comment elle porte la tête et la queue, ce qu'elle fait
## quand rien ne la presse. Que des données ; beast_motion.gd les joue. Angles en radians, longueurs en
## parts de la patte sauf mention ; + : levé, vers la gauche, à droite plus haut.

## Allures. beats : quand chaque patte se pose (avant gauche, avant droite, arrière gauche, arrière
## droite), en part du tour ; duty : part du tour passée au sol, au moins ; lift : hauteur du pied levé ;
## swing : il ne reste pas en l'air plus longtemps (s, pour une patte d'un mètre) : lente, elle fait des pas
## plus courts ; reach : chemin du pied au sol, au plus ; stride : longueur d'un tour [base, gain x allure].
## rise : les épaules et les hanches montent quand la patte est droite (+, marche) ou quand elle
## a poussé (-, course) ; beat : 2 quand les pattes d'une paire alternent, 1 quand elles vont ensemble ;
## hop, hops : le corps entier saute entre les appuis, une ou deux fois par tour ;
## tilt, yaw : bascule et pivot des épaules et des hanches ; flex : le dos se ramasse et se détend ;
## nod : la tête marque le pas (rad).
const GAITS := {
	"walk": {"beats": [0.25, 0.75, 0.0, 0.5], "duty": 0.62, "lift": 0.15, "swing": 0.50, "reach": 0.80, "stride": [1.25, 1.75],
			"rise": 0.020, "beat": 2.0, "hop": 0.0, "hops": 0.0, "tilt": 0.035, "yaw": 0.050, "flex": 0.0, "nod": 0.045},
	# L'amble de l'ours : les deux pattes d'un même côté presque ensemble, le corps qui roule.
	"amble": {"beats": [0.16, 0.66, 0.0, 0.5], "duty": 0.52, "lift": 0.18, "swing": 0.50, "reach": 0.92, "stride": [1.25, 1.75],
			"rise": 0.022, "beat": 2.0, "hop": 0.0, "hops": 0.0, "tilt": 0.075, "yaw": 0.085, "flex": 0.0, "nod": 0.060},
	"trot": {"beats": [0.0, 0.5, 0.5, 0.0], "duty": 0.44, "lift": 0.26, "swing": 0.50, "reach": 0.95, "stride": [1.25, 1.75],
			"rise": -0.040, "beat": 2.0, "hop": 0.0, "hops": 0.0, "tilt": 0.016, "yaw": 0.035, "flex": 0.0, "nod": 0.012},
	# Le galop du cheval et du cerf : un seul temps en l'air, les pattes ramassées sous le corps.
	"gallop": {"beats": [0.52, 0.64, 0.0, 0.13], "duty": 0.27, "lift": 0.42, "swing": 1.0, "reach": 0.90, "stride": [2.2, 1.0],
			"rise": -0.080, "beat": 1.0, "hop": 0.030, "hops": 0.0, "tilt": 0.0, "yaw": 0.0, "flex": 1.0, "nod": 0.0},
	# Celui des chasseurs : en l'air deux fois, ramassé puis étendu, le dos travaille.
	"dash": {"beats": [0.60, 0.50, 0.0, 0.10], "duty": 0.24, "lift": 0.40, "swing": 1.0, "reach": 0.95, "stride": [2.2, 1.0],
			"rise": -0.070, "beat": 1.0, "hop": 0.0, "hops": 0.045, "tilt": 0.0, "yaw": 0.0, "flex": 1.0, "nod": 0.0},
	"bound": {"beats": [0.48, 0.57, 0.0, 0.03], "duty": 0.27, "lift": 0.60, "swing": 1.0, "reach": 1.15, "stride": [2.2, 1.70],
			"rise": -0.16, "beat": 1.0, "hop": 0.20, "hops": 0.0, "tilt": 0.0, "yaw": 0.0, "flex": 1.0, "nod": 0.0},
}
## Rang de chaque allure dans les ports de tête, de queue et d'oreilles : [arrêt, pas, trot, galop].
const RANK := {"walk": 1, "amble": 1, "trot": 2, "gallop": 3, "dash": 3, "bound": 3}

## Ce qu'elle fait à l'arrêt. seconds : durée, au moins et au plus ; low : descend la tête vers le sol
## (part du chemin) ; neck, face : encolure et tête en plus ; ears : oreilles couchées (- : dressées) ;
## nibble : petits coups de tête [rad, par seconde] ; sweep : la tête balaie [rad, par seconde] ;
## scan : elle regarde ailleurs, jusqu'à cet angle, toutes les tant de secondes [angle, au moins, au
## plus] ; tail : queue [levée, balancée (rad), fois par seconde] ; step : une patte avant avancée ;
## cock : une patte arrière au repos sur la pince ; shake : elle s'ébroue ; paw : elle gratte le sol ;
## sit : assise ; stand : dressée sur ses pattes arrière (rad) ; drop : l'avant se baisse (rad).
const ACTS := {
	"rest": {"seconds": [2.0, 4.5], "scan": [0.35, 1.6, 3.5]},
	"graze": {"seconds": [5.0, 10.0], "low": 1.0, "nibble": [0.05, 1.7], "sweep": [0.10, 0.13], "step": 0.22},
	"sniff": {"seconds": [2.5, 5.0], "low": 0.85, "nibble": [0.03, 4.5], "sweep": [0.28, 0.32]},
	"look": {"seconds": [3.0, 6.0], "neck": 0.16, "ears": -0.15, "scan": [0.85, 0.9, 2.2]},
	"doze": {"seconds": [6.0, 11.0], "neck": -0.48, "face": -0.08, "ears": 0.25, "cock": 1.0},
	"swish": {"seconds": [1.8, 3.0], "scan": [0.3, 1.2, 2.5], "tail": [0.10, 0.65, 0.75]},
	"wag": {"seconds": [1.5, 3.0], "scan": [0.5, 0.8, 1.6], "tail": [0.25, 0.35, 1.5]},
	"shake": {"seconds": [1.0, 1.1], "shake": 1.0},
	"paw": {"seconds": [2.0, 2.6], "low": 0.45, "paw": 1.0},
	"root": {"seconds": [4.0, 8.0], "low": 1.0, "nibble": [0.10, 1.1], "sweep": [0.16, 0.45], "step": 0.15},
	"sit": {"seconds": [6.0, 12.0], "sit": 1.0, "scan": [0.7, 1.0, 2.6]},
	"stand": {"seconds": [3.0, 5.0], "stand": 1.0, "ears": -0.15, "scan": [0.7, 0.8, 1.8]},
	# Après un coup donné ou reçu : ramassée, prête à bondir.
	"guard": {"seconds": [1.0, 1.0], "low": 0.18, "drop": 0.06, "ears": 0.45, "scan": [0.12, 0.6, 1.2]},
}

## Une entrée par bête (clé de AnimalView.SHAPES).
##   paces   à partir de quelle vitesse (m/s) elle prend chaque allure, la plus vive d'abord. Le pas des
##           règles va de 3,5 à 5,7 m/s selon la bête, sa course de 7,3 à 13
##   neck    port de l'encolure [arrêt, pas, trot, galop] ; tail : de même ; ears : de même (couchées)
##   level   part de ces mouvements que la tête annule pour garder son cap
##   down    museau au sol : à quelle hauteur il s'arrête (off, part de la patte), angle de la tête
##           (face), encolure sous l'horizon (neck), avant qui se baisse (bow), encolure allongée
##           (longer, part) ; les trois derniers au plus, et seulement ce qu'il faut
##   flex    de combien le dos se ramasse au galop ; bend : de combien il suit un virage
##   scut    ressort de la queue [vivacité, rebond] ; sway : son balancement en marchant
##   acts    ce qu'elle fait à l'arrêt, et à quel point souvent
##   sit, stand   assise et dressée : angle du corps
##   quick   vivacité des gestes de la tête (rad/s, voir spring.gd) ; breath : souffles par seconde
const MANNERS := {
	"rabbit": {"paces": [[0.0, "bound"]], "neck": [0.0, 0.0, 0.0, -0.10], "tail": [0.0, 0.3, 0.6, 0.9],
			"ears": [0.0, 0.15, 0.5, 1.0], "level": 0.7, "flex": 0.55, "bend": 0.20,
			"scut": [14.0, 0.5], "sway": 0.0, "stand": 0.95, "quick": 13.0, "breath": 1.6,
			"down": {"off": 0.12, "face": -0.55, "neck": -0.60, "bow": 0.12, "longer": 0.25},
			"acts": {"rest": 2.0, "graze": 4.0, "look": 1.5, "stand": 1.2, "sniff": 1.5}},
	"fox": {"paces": [[7.0, "dash"], [1.5, "trot"], [0.0, "walk"]], "neck": [0.0, -0.20, -0.32, -0.42],
			"tail": [-0.35, -0.10, 0.12, 0.28], "ears": [0.0, 0.0, 0.1, 0.5], "level": 0.85, "flex": 0.34,
			"bend": 0.34, "scut": [6.5, 0.45], "sway": 0.16, "sit": 0.62, "quick": 9.0, "breath": 0.7,
			"down": {"off": 0.15, "face": -0.80, "neck": -0.75, "bow": 0.14, "longer": 0.35},
			"acts": {"rest": 2.0, "sniff": 4.0, "look": 2.5, "sit": 1.6, "wag": 0.8, "shake": 0.4}},
	"sheep": {"paces": [[5.0, "gallop"], [1.4, "trot"], [0.0, "walk"]], "neck": [0.0, -0.12, -0.10, -0.18],
			"tail": [0.0, 0.05, 0.15, 0.35], "ears": [0.0, 0.0, 0.1, 0.4], "level": 0.7, "flex": 0.14,
			"bend": 0.12, "scut": [10.0, 0.4], "sway": 0.18, "quick": 6.0, "breath": 0.7,
			"down": {"off": 0.05, "face": -0.85, "neck": -1.05, "bow": 0.10, "longer": 1.3},
			"acts": {"rest": 1.5, "graze": 7.0, "look": 1.5, "wag": 0.8, "shake": 0.3}},
	"deer": {"paces": [[6.6, "gallop"], [1.6, "trot"], [0.0, "walk"]], "neck": [0.0, -0.12, 0.02, -0.30],
			"tail": [0.0, 0.1, 0.5, 1.2], "ears": [0.0, 0.0, 0.1, 0.4], "level": 0.85, "flex": 0.20,
			"bend": 0.22, "scut": [15.0, 0.5], "sway": 0.10, "quick": 7.0, "breath": 0.45,
			"down": {"off": 0.06, "face": -0.80, "neck": -1.05, "bow": 0.09, "longer": 0.55},
			"acts": {"rest": 1.5, "graze": 5.0, "look": 3.0, "paw": 0.4, "shake": 0.3}},
	"boar": {"paces": [[5.7, "dash"], [1.5, "trot"], [0.0, "walk"]], "neck": [0.0, -0.05, -0.05, -0.12],
			"tail": [0.0, 0.4, 1.2, 2.0], "ears": [0.0, 0.0, 0.1, 0.4], "level": 0.6, "flex": 0.16,
			"bend": 0.14, "scut": [13.0, 0.55], "sway": 0.35, "quick": 7.0, "breath": 0.7,
			"down": {"off": 0.02, "face": -0.90, "neck": -1.10, "bow": 0.16, "longer": 1.0},
			"acts": {"rest": 1.5, "root": 5.0, "look": 1.2, "paw": 0.8, "shake": 0.5, "wag": 0.8}},
	"wolf": {"paces": [[6.0, "dash"], [1.5, "trot"], [0.0, "walk"]], "neck": [-0.04, -0.28, -0.40, -0.50],
			"tail": [0.0, 0.12, 0.35, 0.85], "ears": [0.0, 0.0, 0.1, 0.5], "level": 0.88, "flex": 0.32,
			"bend": 0.32, "scut": [7.0, 0.40], "sway": 0.14, "sit": 0.56, "quick": 8.0, "breath": 0.55,
			"down": {"off": 0.20, "face": -0.80, "neck": -0.75, "bow": 0.10, "longer": 0.35},
			"acts": {"rest": 2.0, "sniff": 3.5, "look": 2.5, "sit": 1.4, "shake": 0.5, "wag": 0.4}},
	"bear": {"paces": [[5.7, "dash"], [0.0, "amble"]], "neck": [0.0, -0.08, -0.14, -0.16],
			"tail": [0.0, 0.0, 0.0, 0.0], "ears": [0.0, 0.0, 0.0, 0.0], "level": 0.5, "flex": 0.26,
			"bend": 0.22, "scut": [8.0, 0.4], "sway": 0.0, "stand": 1.05, "quick": 4.5, "breath": 0.35,
			"down": {"off": 0.10, "face": -0.80, "neck": -1.00, "bow": 0.14, "longer": 0.90},
			"acts": {"rest": 2.0, "sniff": 4.5, "look": 2.0, "shake": 0.5, "stand": 0.8}},
	"pony": {"paces": [[6.4, "gallop"], [2.0, "trot"], [0.0, "walk"]], "neck": [0.0, -0.10, 0.05, -0.24],
			"tail": [0.0, 0.08, 0.22, 0.60], "ears": [0.0, 0.0, 0.1, 0.35], "level": 0.75, "flex": 0.07,
			"bend": 0.10, "scut": [5.0, 0.55], "sway": 0.12, "quick": 5.0, "breath": 0.35,
			"down": {"off": 0.03, "face": -0.70, "neck": -0.92, "bow": 0.015, "longer": 0.35},
			"acts": {"rest": 1.5, "graze": 5.0, "look": 1.5, "doze": 1.6, "swish": 2.0, "shake": 0.35, "paw": 0.4}},
	"horse": {"paces": [[6.8, "gallop"], [2.2, "trot"], [0.0, "walk"]], "neck": [0.0, -0.10, 0.05, -0.28],
			"tail": [0.0, 0.08, 0.25, 0.70], "ears": [0.0, 0.0, 0.1, 0.35], "level": 0.75, "flex": 0.08,
			"bend": 0.10, "scut": [4.5, 0.55], "sway": 0.12, "quick": 4.5, "breath": 0.3,
			"down": {"off": 0.03, "face": -0.70, "neck": -0.92, "bow": 0.015, "longer": 0.35},
			"acts": {"rest": 1.5, "graze": 5.0, "look": 1.8, "doze": 1.8, "swish": 2.2, "shake": 0.35, "paw": 0.5}},
}
## Les montures d'élite ont les manières du cheval, et le chien des cours celles du loup, avec ces différences.
const LIKE := {
	"dog": ["wolf", {"neck": [0.10, -0.05, -0.20, -0.40], "tail": [0.35, 0.40, 0.45, 0.50], "sway": 0.30,
			"acts": {"rest": 2.0, "sniff": 3.0, "look": 2.0, "sit": 2.5, "wag": 2.5, "shake": 0.4}}],
	"courser": ["horse", {"neck": [0.06, -0.02, 0.12, -0.30], "tail": [0.12, 0.2, 0.45, 0.95], "quick": 6.0, "flex": 0.10,
			"acts": {"rest": 1.5, "graze": 3.5, "look": 3.0, "swish": 2.5, "shake": 0.4, "paw": 1.2}}],
	"warhorse": ["horse", {"neck": [0.03, -0.05, 0.08, -0.20], "flex": 0.05,
			"acts": {"rest": 2.5, "graze": 3.0, "look": 2.5, "doze": 1.2, "swish": 1.8, "shake": 0.4, "paw": 1.4}}],
}


static func of(kind: String) -> Dictionary:
	if not LIKE.has(kind):
		return MANNERS[kind]
	return (MANNERS[LIKE[kind][0]] as Dictionary).merged(LIKE[kind][1], true)
