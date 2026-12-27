extends RefCounted
## Matières des murs et toits (shaders/built.gdshader) et vent dans la végétation
## (shaders/foliage.gdshader, bush.gdshader). Affichage seul.

## Matière d'une couleur, rangée dans son alpha (les surfaces sont opaques : sans le
## shader, rien ne change).
const PLASTER := 0.0
const TILES := 0.25
const STONE := 0.5
const PLANKS := 0.75
const THATCH := 0.875
const RAW_ROCK := PLASTER ## roche brute des cavernes et des ruines : grain irrégulier, sans joints

## Matière de l'habillage des maisons, par « facade » et par « cover » de HomeCatalog.
const FACADES := {"boards": PLANKS, "logs": PLANKS, "timber": PLASTER, "ashlar": PLASTER}
const COVERS := {"thatch": THATCH, "shingle": PLANKS, "tiles": TILES, "slate": TILES}

## Largeur d'une image peinte sur les murs et toits, en mètres. Noms : ceux de built.gdshader.
const BUILT := {"plank_span": 1.36, "stone_span": 3.6, "tile_span": 3.0, "plaster_span": 2.8, "straw_span": 1.7}

## Force du vent (0 à 1) d'après le temps (Weather.at) : base, puis ce qu'ajoute chaque état.
const WIND := {"base": 0.2, "cloud": 0.2, "rain": 0.6, "fog": -0.25}

## Balancement au plus haut, par temps calme puis grand vent. Buissons et hautes herbes :
## mètres par mètre de hauteur, très peu, et le pied fixe : ils cachent comme avant.
const SWAY := {
	"bush": [0.024, 0.042],
	"grass": [0.03, 0.065],
	"crops": [0.02, 0.05],
	"trees": [0.05, 0.24],  ## mètres à la cime
	"tufts": [0.012, 0.045], ## mètres, petites touffes et fleurs du sol
}


static func wind_strength(sky: Dictionary) -> float:
	return clampf(WIND.base + WIND.cloud * float(sky.get("cloud", 0.0))
			+ WIND.rain * float(sky.get("rain", 0.0)) + WIND.fog * float(sky.get("fog", 0.0)), 0.0, 1.0)


static func sway(what: String, wind: float) -> float:
	return lerpf(SWAY[what][0], SWAY[what][1], wind)

## Arbres entre la caméra et le joueur : troués jusqu'à « reach » mètres de la caméra (jamais
## au-delà du joueur) : les feuilles s'effacent, le tronc garde la part « left » des points.
const CAMERA_CLEAR := {"reach": 6.0, "left": 0.15}
