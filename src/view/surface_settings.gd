extends RefCounted
## Matières des murs et toits (shaders/built.gdshader) et vent dans la végétation
## (shaders/foliage.gdshader, bush.gdshader). Affichage seul.

## Matière d'une couleur, rangée dans son alpha (les surfaces sont opaques : sans le
## shader, rien ne change).
const PLASTER := 0.0
const TILES := 0.25
const STONE := 0.5
const PLANKS := 0.75

## Dessin des matières : tailles en mètres, écarts de clarté, assombrissement des joints,
## distances (début et fin de l'effacement). Noms : ceux des réglages de built.gdshader.
const BUILT := {
	"block_size": Vector2(1.3, 0.62), "block_tone": 0.09,
	"tile_size": Vector2(0.55, 0.45), "tile_tone": 0.12,
	"plank_width": 0.34, "plank_tone": 0.1,
	"plaster_size": 1.1, "plaster_tone": 0.022,
	"joint_dark": 0.2, "detail_near": 40.0, "detail_far": 110.0,
}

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
## au-delà du joueur), en gardant la part « left » des points.
const CAMERA_CLEAR := {"reach": 6.0, "left": 0.15}
