extends RefCounted
## Décor tournant des repères : ailes des moulins et feu des phares. Que des données ; leur
## place sur le bâtiment est dans home_catalog.gd (« sails », « beacon »).

## Ailes : vitesse (radians par seconde) selon le temps de weather.gd, plus des rafales.
const WIND := {"base": 0.45, "rain": 0.55, "cloud": 0.3, "fog": -0.35, "least": 0.08,
		"gust": 0.18, "gust_period": 13.0}
const SAIL := {"arms": 4, "width": 1.15, "from": 0.9, "cloth": Color(0.90, 0.86, 0.74),
		"wood": Color(0.29, 0.18, 0.10), "reach": 900.0}

## Feu du phare : tours de faisceau (radians par seconde), deux faisceaux opposés, sans aucune
## vraie lumière. « halo » : rayon de la lueur autour de la lanterne.
const BEACON := {"turn": 0.7, "length": 75.0, "near": 0.7, "far": 6.0, "dip": 0.04,
		"color": Color(1.0, 0.86, 0.55, 0.30), "lamp": Color(1.0, 0.90, 0.60), "lamp_size": 1.2,
		"halo": Color(1.0, 0.78, 0.40, 0.55), "halo_radius": 4.5}
