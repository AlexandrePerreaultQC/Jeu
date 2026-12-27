extends RefCounted
## La vie ambiante : réglages de wildlife_view.gd, une entrée par sorte (docs/vie-ambiante.md).
## Décor seulement : rien ici ne touche à la partie. Ce qui dépend du niveau d'affichage
## (portées, nombres) est dans display_settings.gd.

## Les oiseaux. Une sorte = une entrée.
## Où : « beaches » groupes sur les plages ; « per_village » groupes par bourg des niveaux
## « tiers » ; « per_field » groupes par champ. « roof » : part des perchoirs sur les faîtes.
## « flock » : [au moins, au plus] ; « size » : longueur (m) ; « span » : envergure (m) ;
## « spread » : étalement du groupe posé ; « height », « orbit » : hauteur et rayon de la ronde ;
## « speed » : vitesse (m/s) ; « flap » : battements (rad/s) ; « glide » : part planée (0 à 1) ;
## « tip » : bout des ailes, en part de leur couleur.
const BIRDS := {
	"gull": {"beaches": 28, "roof": 0.0, "flock": [4, 7], "size": 0.56, "span": 1.35,
			"spread": 2.6, "height": [8.0, 13.0], "orbit": 9.0, "speed": 9.0, "flap": 8.0,
			"glide": 0.8, "body": Color(0.95, 0.95, 0.93), "wing": Color(0.66, 0.70, 0.76),
			"tip": 0.25, "beak": Color(0.95, 0.70, 0.12), "legs": Color(0.90, 0.55, 0.20)},
	"crow": {"per_field": 1, "per_village": 1, "tiers": [1, 2], "roof": 0.25, "flock": [3, 6],
			"size": 0.46, "span": 1.05, "spread": 2.4, "height": [8.0, 14.0], "orbit": 10.0,
			"speed": 8.0, "flap": 9.0, "glide": 0.4, "body": Color(0.08, 0.08, 0.10),
			"wing": Color(0.12, 0.12, 0.16), "tip": 0.6, "beak": Color(0.22, 0.20, 0.19),
			"legs": Color(0.20, 0.17, 0.15)},
	"sparrow": {"per_village": 2, "tiers": [1, 2], "roof": 0.35, "flock": [4, 8], "size": 0.24,
			"span": 0.50, "spread": 1.5, "height": [5.0, 8.0], "orbit": 5.0, "speed": 7.0,
			"flap": 22.0, "glide": 0.0, "body": Color(0.56, 0.40, 0.24),
			"wing": Color(0.42, 0.28, 0.17), "tip": 0.6, "beak": Color(0.30, 0.22, 0.14),
			"legs": Color(0.62, 0.45, 0.34)},
	"pigeon": {"per_village": 3, "tiers": [2, 3], "roof": 0.65, "flock": [4, 7], "size": 0.36,
			"span": 0.80, "spread": 1.8, "height": [9.0, 13.0], "orbit": 8.0, "speed": 8.0,
			"flap": 13.0, "glide": 0.25, "body": Color(0.50, 0.54, 0.64),
			"wing": Color(0.66, 0.68, 0.76), "tip": 0.35, "beak": Color(0.85, 0.80, 0.74),
			"legs": Color(0.82, 0.35, 0.34)},
}
const PERCH_TRIES := 12              ## essais par place libre d'un perchoir
const SPOTS := 4                     ## perchoirs connus de chaque groupe
const SPOT_HOP := [18.0, 45.0]       ## distance entre deux perchoirs voisins (m)
const SPOT_MIN_GAP := 8.0            ## deux perchoirs d'un même groupe plus proches n'en font qu'un (m)
const FIELD_ROOF_REACH := 60.0       ## un groupe des champs se perche sur les toits à cette distance (m)
const CROP_HEIGHT := 0.55            ## sur un champ, les oiseaux se posent sur les blés (m)

## Qui dérange : au-dessus de « run_speed » on court ; jusqu'à « quiet_speed » (ou accroupi)
## on se fait discret. quiet, walk, run : distance (m) à laquelle les oiseaux s'envolent ;
## height : écart de hauteur au-delà duquel on ne les gêne pas.
const DISTURB := {"quiet_speed": 2.3, "run_speed": 5.5, "quiet": 2.0, "walk": 6.5, "run": 15.0,
		"height": 9.0}
## Au-delà de cette distance (m) après le rayon d'envol, un dérangement ne compte plus dans le
## choix du refuge : entre deux perchoirs assez loin, on tire au sort.
const REFUGE_CLEAR := 40.0
## Envol : durée (s), montée, descente, puis répit avant de pouvoir repartir.
const FLIGHT := {"time": [9.0, 15.0], "rise": 1.8, "land": 3.0, "rest": 1.5, "wait": 4.0}

## Fumée des cheminées. share : part des maisons de village dont l'âtre fume ; puffs :
## bouffées par cheminée ; life (s) ; rise (m) ; drift (m, sous le vent) ; size [début, fin] ;
## alpha maximal ; force selon l'heure : base, puis deux bosses [heure, demi-largeur, ajout].
const SMOKE := {"share": 0.8, "puffs": 9, "life": 6.0, "rise": 3.8, "drift": 2.0,
		"size": [0.32, 1.25], "alpha": 0.85, "base": 0.35, "morning": [7.5, 3.0, 0.65],
		"evening": [19.0, 3.0, 0.55], "rain_cut": 0.65,
		"color": Color(0.84, 0.84, 0.86), "night_color": Color(0.24, 0.26, 0.34)}

## Papillons : de jour, au sec, au-dessus des hautes herbes. every : une touffe sur tant.
const BUTTERFLY := {"every": 1, "per_site": 4, "range": 40.0, "size": 0.14, "radius": 1.4,
		"height": [0.7, 1.5], "flap": 17.0, "max_night": 0.2, "max_rain": 0.05,
		"colors": [Color(0.98, 0.97, 0.90), Color(1.0, 0.84, 0.16), Color(0.98, 0.50, 0.12),
				Color(0.48, 0.66, 1.0)]}

## Lucioles : la nuit, au sec, près des buissons et des rivières.
const FIREFLY := {"bush_every": 1, "river_every": 2, "per_site": 7, "range": 45.0,
		"size": 0.05, "radius": 1.8, "height": [0.3, 1.9], "min_night": 0.55,
		"max_rain": 0.05, "color": Color(0.86, 1.0, 0.38)}

## Poissons : bancs près des côtes et dans les rivières. depth : fond (m) où un banc peut
## vivre ; per_site : poissons par banc ; flee : ils filent devant qui approche à cette
## distance ; jump : un saut tous les tant de secondes par banc, haut de « leap » (m).
const FISH := {"coast": 90, "river_every": 6, "depth": [0.35, 2.5], "per_site": 5, "range": 55.0,
		"size": 0.46, "radius": 1.6, "speed": 0.55, "flee": 5.0, "flee_speed": 3.5,
		"jump": [7.0, 16.0], "leap": 0.7, "color": Color(0.16, 0.22, 0.22),
		"belly": Color(0.72, 0.76, 0.78)}

## Feux de camp : une mince fumée, plus forte quand le feu brûle (la nuit), jamais rien
## sous la grosse pluie.
const EMBERS := {"day": 0.45, "night": 0.9, "size": 0.6, "rain_cut": 0.8}
