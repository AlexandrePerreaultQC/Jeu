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
		"top": Color(0.22, 0.47, 0.84), "low": Color(0.73, 0.85, 0.93),
		"sun": Color(1.0, 0.84, 0.62), "sun_energy": 1.08,
		"ambient": Color(0.60, 0.70, 0.86), "ambient_energy": 0.50,
		"fill": Color(0.62, 0.74, 1.0), "fill_energy": 0.16,
		"glow": Color(0.98, 0.96, 0.88), "glow_strength": 0.20,
		"cloud": Color(1.0, 0.99, 0.96), "cloud_shade": Color(0.73, 0.80, 0.91),
		"fog": Color(0.60, 0.71, 0.80), "scatter": 0.25,
		"flat_sun": 2.2, "flat_ambient": 1.8,
	},
	"rain": {
		"top": Color(0.40, 0.45, 0.53), "low": Color(0.63, 0.68, 0.73),
		"sun": Color(0.86, 0.89, 0.95), "sun_energy": 0.84,
		"ambient": Color(0.66, 0.73, 0.85), "ambient_energy": 0.78,
		"fill": Color(0.62, 0.70, 0.88), "fill_energy": 0.12,
		"glow": Color(0.70, 0.73, 0.76), "glow_strength": 0.0,
		"cloud": Color(0.66, 0.69, 0.75), "cloud_shade": Color(0.37, 0.41, 0.49),
		"fog": Color(0.66, 0.71, 0.77), "scatter": 0.0,
		"flat_sun": 1.7, "flat_ambient": 1.9,
	},
	"golden": {
		"top": Color(0.25, 0.42, 0.75), "low": Color(1.0, 0.73, 0.47),
		"sun": Color(1.0, 0.68, 0.38), "sun_energy": 1.2,
		"ambient": Color(0.64, 0.66, 0.86), "ambient_energy": 0.52,
		"fill": Color(0.55, 0.58, 1.0), "fill_energy": 0.20,
		"glow": Color(1.0, 0.58, 0.18), "glow_strength": 0.90,
		"cloud": Color(1.0, 0.86, 0.66), "cloud_shade": Color(0.66, 0.56, 0.74),
		"fog": Color(0.80, 0.68, 0.56), "scatter": 0.28,
		"flat_sun": 2.4, "flat_ambient": 1.6,
	},
	"dusk": {
		"top": Color(0.17, 0.21, 0.48), "low": Color(0.96, 0.54, 0.36),
		"sun": Color(1.0, 0.55, 0.30), "sun_energy": 0.80,
		"ambient": Color(0.80, 0.70, 0.96), "ambient_energy": 0.80,
		"fill": Color(1.0, 0.56, 0.34), "fill_energy": 0.48,
		"glow": Color(1.0, 0.40, 0.16), "glow_strength": 0.90,
		"cloud": Color(1.0, 0.62, 0.45), "cloud_shade": Color(0.38, 0.30, 0.54),
		"fog": Color(0.66, 0.45, 0.52), "scatter": 0.20,
		"flat_sun": 1.0, "flat_ambient": 1.0,
	},
	"night": {
		"top": Color(0.025, 0.045, 0.125), "low": Color(0.11, 0.17, 0.30),
		"sun": Color(0.60, 0.74, 1.0), "sun_energy": 0.34,
		"ambient": Color(0.34, 0.46, 0.78), "ambient_energy": 0.36,
		"fill": Color(0.30, 0.42, 0.80), "fill_energy": 0.09,
		"glow": Color(0.30, 0.42, 0.66), "glow_strength": 0.25,
		"cloud": Color(0.14, 0.18, 0.30), "cloud_shade": Color(0.10, 0.13, 0.23),
		"fog": Color(0.10, 0.155, 0.28), "scatter": 0.0,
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
