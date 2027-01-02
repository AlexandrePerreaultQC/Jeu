extends RefCounted
## Réglages du ciel et de la lumière (ambience.gd, shaders/sky.gdshader). Affichage seul :
## rien ici ne change la portée de vue de la simulation (weather.gd).

## Un « moment » par entrée, toutes avec les mêmes clés. Le jour sert de base, puis on y
## mêle la pluie, l'heure dorée, le crépuscule et la nuit selon leur poids (ambience.gd).
## top, low : zénith et horizon ; sun, sun_energy : soleil (la nuit : la lune) ;
## ambient, ambient_energy : lumière des ombres ; fill, fill_energy : lumière d'appoint sans
## ombre, qui distingue les facettes à l'ombre ; glow, glow_strength : lueur de l'horizon
## du côté de l'astre ; cloud, cloud_shade : clair et ombre des nuages ; fog : teinte du
## lointain ; scatter : part de la lumière du soleil prise par la brume ; flat_sun,
## flat_ambient : sans ombres, facteurs du soleil et de l'ambiante (le rendu additionne alors
## les deux avant la conversion à l'écran, et l'image sortirait plus sombre).
const MOMENTS := {
	"day": {
		"top": Color(0.204, 0.349, 0.478), "low": Color(0.725, 0.824, 0.812),
		"sun": Color(0.953, 0.918, 0.824), "sun_energy": 0.98,
		"ambient": Color(0.561, 0.690, 0.741), "ambient_energy": 0.58,
		"fill": Color(0.525, 0.706, 0.769), "fill_energy": 0.16,
		"glow": Color(0.894, 0.945, 0.918), "glow_strength": 0.25,
		"cloud": Color(0.933, 0.961, 0.953), "cloud_shade": Color(0.576, 0.678, 0.722),
		"fog": Color(0.616, 0.729, 0.741), "scatter": 0.25,
		"flat_sun": 2.2, "flat_ambient": 1.8,
	},
	"rain": {
		"top": Color(0.224, 0.322, 0.361), "low": Color(0.498, 0.604, 0.612),
		"sun": Color(0.776, 0.863, 0.871), "sun_energy": 0.8,
		"ambient": Color(0.561, 0.678, 0.722), "ambient_energy": 0.8,
		"fill": Color(0.478, 0.612, 0.690), "fill_energy": 0.12,
		"glow": Color(0.565, 0.659, 0.667), "glow_strength": 0.0,
		"cloud": Color(0.545, 0.627, 0.647), "cloud_shade": Color(0.259, 0.337, 0.373),
		"fog": Color(0.498, 0.596, 0.612), "scatter": 0.0,
		"flat_sun": 1.7, "flat_ambient": 1.9,
	},
	"golden": {
		"top": Color(0.173, 0.290, 0.439), "low": Color(0.914, 0.765, 0.627),
		"sun": Color(1.000, 0.773, 0.541), "sun_energy": 1.05,
		"ambient": Color(0.561, 0.612, 0.753), "ambient_energy": 0.58,
		"fill": Color(0.478, 0.525, 0.816), "fill_energy": 0.20,
		"glow": Color(1.000, 0.663, 0.408), "glow_strength": 0.75,
		"cloud": Color(0.969, 0.863, 0.769), "cloud_shade": Color(0.498, 0.525, 0.651),
		"fog": Color(0.718, 0.663, 0.651), "scatter": 0.28,
		"flat_sun": 2.4, "flat_ambient": 1.6,
	},
	"dusk": {
		"top": Color(0.090, 0.149, 0.290), "low": Color(0.788, 0.541, 0.525),
		"sun": Color(1.000, 0.604, 0.416), "sun_energy": 0.75,
		"ambient": Color(0.576, 0.627, 0.816), "ambient_energy": 0.82,
		"fill": Color(1.000, 0.604, 0.439), "fill_energy": 0.48,
		"glow": Color(1.000, 0.478, 0.333), "glow_strength": 0.75,
		"cloud": Color(0.910, 0.655, 0.580), "cloud_shade": Color(0.290, 0.290, 0.447),
		"fog": Color(0.486, 0.416, 0.518), "scatter": 0.20,
		"flat_sun": 1.0, "flat_ambient": 1.0,
	},
	"night": {
		"top": Color(0.020, 0.059, 0.133), "low": Color(0.082, 0.173, 0.282),
		"sun": Color(0.651, 0.769, 0.933), "sun_energy": 0.36,
		"ambient": Color(0.322, 0.408, 0.620), "ambient_energy": 0.4,
		"fill": Color(0.251, 0.349, 0.604), "fill_energy": 0.09,
		"glow": Color(0.184, 0.541, 0.478), "glow_strength": 0.4,
		"cloud": Color(0.082, 0.157, 0.259), "cloud_shade": Color(0.047, 0.094, 0.188),
		"fog": Color(0.071, 0.137, 0.235), "scatter": 0.0,
		"flat_sun": 1.9, "flat_ambient": 1.7,
	},
}

## Heure dorée : poids plein à moins de FULL heures de l'aube ou du soir, nul au-delà de NONE.
const GOLDEN_FULL := 0.7
const GOLDEN_NONE := 4.0
## Part de la lueur du crépuscule et de l'heure dorée qu'un ciel couvert efface.
const GREY_HIDES := 0.85
const CLOUD_GREY := 0.6      ## part de la couverture nuageuse qui grise le ciel
const SUN_LOST := 0.75       ## part du soleil perdue sous un ciel tout gris

## Ombres du soleil : 1 = pleines, moins = on voit mieux dedans.
const SHADOW_OPACITY := 0.80
## Sans lumière d'appoint (affichage léger), sa part passe dans l'ambiante.
const FILL_TO_AMBIENT := 0.45
const FILL_HEIGHT := 24.0    ## degrés au-dessus de l'horizon
## Dans le brouillard, l'appoint s'éteint et l'ambiante baisse un peu : une silhouette
## reste aussi tranchée qu'avant sur le fond pâle.
const FOG_DIMS := 0.08

## Brouillard (densité exponentielle). Par beau temps de jour, seul « haze » agit : le
## lointain bleuit. La nuit, sous la pluie ou dans la brume, la densité est la même
## qu'avant (le plus grand des deux) : on n'y voit ni mieux ni moins bien. « golden » : brume
## en plus à l'heure dorée.
const FOG := {"base": 0.0001, "fog": 0.012, "fog_power": 1.6, "rain": 0.0012,
		"night": 0.0012, "haze": 0.0022, "golden": 0.0034}
## Jamais moins de lumière du soleil dans la brume, même la nuit ou sous la roche : à zéro, le moteur change de
## nuanceur pour tout le décor à la fois et le prépare sur-le-champ (gel au premier lancement). Invisible.
const LEAST_SCATTER := 0.002
## Part de la brume qui voile aussi le ciel, de jour par beau temps.
const SKY_HAZE := 0.35

## Éclat des clartés (profils « screen_effects »).
const GLOW := {"intensity": 0.35, "threshold": 1.0}

const MOON_GLINT := 0.55      ## force du reflet de la lune sur l'eau, face à celui du soleil
const DISC := {"sun": 0.036, "moon": 0.044} ## rayon à l'écran (en direction)


## Mélange deux moments : couleurs et nombres, clé par clé.
static func blend(a: Dictionary, b: Dictionary, t: float) -> Dictionary:
	if t <= 0.0:
		return a
	var out := {}
	for key: String in a:
		out[key] = (a[key] as Color).lerp(b[key], t) if a[key] is Color else lerpf(a[key], b[key], t)
	return out


## golden : poids de l'heure dorée ; sa brume s'efface la nuit et sous les nuages.
static func fog_density(fog: float, rain: float, night: float, golden := 0.0) -> float:
	var weather: float = FOG.base + FOG.fog * pow(fog, FOG.fog_power) + FOG.rain * rain + FOG.night * night
	return maxf(weather, (FOG.haze + FOG.golden * golden) * (1.0 - night))
