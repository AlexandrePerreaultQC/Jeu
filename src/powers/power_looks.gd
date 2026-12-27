extends RefCounted
## Ce qu'on voit de chaque pouvoir : que des données, lues par src/view/powers/ et par
## l'affichage (src/ui/power_*.gd). Un pouvoir de plus = une entrée dans LOOKS, une dans
## POWERS (power_rules.gd) et son icône dans icons.gd, qui sert aussi d'emblème sur l'autel.
## Les noms des réglages sont ceux des shaders (shaders/power_*.gdshader).

const PowerRules := preload("res://src/powers/power_rules.gd")

## « core » : le cœur le plus clair ; « deep » : le bord sombre de la lueur ; la teinte
## elle-même est « color » dans POWERS.
## « aura » : les lueurs qui tournent autour du porteur (power_wisp) ; « embers » : au choix,
## des étincelles autour de lui (power_swarm).
## « wake » : rubans laissés par sa course (power_ribbon), life en secondes, chacun [à droite,
## en haut, largeur, ondulation, retard (s), longueur (part de life)] ; « start » et « stop » : éclats de BURSTS au
## départ et à l'arrivée ; « glaze » : secondes où tout le corps brille au départ.
const LOOKS := {
	"dash": {"core": Color(0.90, 1.0, 1.0), "deep": Color(0.10, 0.34, 0.78),
			"aura": {"count": 2, "radius": 0.50, "height": 0.72, "pace": 4.4, "bob": 0.10, "tilt": 0.45,
					"size": 0.026, "tail": 0.26},
			"wake": {"life": 0.36, "ribbons": [[0.02, 1.58, 0.10, 0.05, 0.02], [-0.30, 1.34, 0.16, 0.07, 0.0],
					[0.31, 1.22, 0.13, 0.08, 0.015], [-0.36, 0.92, 0.08, 0.10, 0.03], [0.30, 0.80, 0.20, 0.09, 0.0],
					[-0.14, 0.50, 0.12, 0.10, 0.01], [0.15, 0.30, 0.15, 0.08, 0.02], [0.0, 0.10, 0.10, 0.05, 0.0]]},
			"ghosts": {"every": 0.95, "life": 0.34, "sweep": 0.75},
			"start": "gust", "stop": "skid", "glaze": 0.30},
	"sprint": {"core": Color(1.0, 0.98, 0.80), "deep": Color(0.80, 0.42, 0.06),
			"aura": {"count": 2, "radius": 0.36, "height": 0.26, "pace": 3.4, "bob": 0.06, "tilt": 0.30,
					"size": 0.024, "tail": 0.34},
			"wake": {"life": 0.52, "ribbons": [[-0.13, 0.12, 0.11, 0.05, 0.03, 0.62], [0.13, 0.12, 0.11, 0.05, 0.035, 0.62],
					[-0.30, 1.28, 0.08, 0.07, 0.01], [0.30, 1.28, 0.08, 0.07, 0.015], [-0.20, 0.86, 0.05, 0.10, 0.03, 0.8],
					[0.21, 0.90, 0.05, 0.10, 0.04, 0.8]]},
			"wings": true, "start": "spur", "glaze": 0.55},
	"leap": {"core": Color(1.0, 0.90, 0.62), "deep": Color(0.70, 0.20, 0.05),
			"aura": {"count": 1, "radius": 0.52, "height": 0.62, "pace": 2.6, "bob": 0.05, "tilt": 0.10,
					"hop": 0.34, "size": 0.034, "tail": 0.42},
			"wake": {"life": 0.50, "tip": 1.0, "ribbons": [[0.0, 0.92, 0.50, 0.08, 0.0], [-0.07, 0.90, 0.28, 0.12, 0.01, 0.9],
					[0.08, 0.95, 0.26, 0.12, 0.02, 0.8]]},
			"start": "leap", "stop": "landing", "glaze": 0.35},
	"fire": {"core": Color(1.0, 0.90, 0.52), "deep": Color(0.72, 0.09, 0.02),
			"aura": {"count": 1, "radius": 0.46, "height": 1.12, "pace": 2.3, "bob": 0.14, "tilt": 0.22,
					"size": 0.034, "tail": 0.30},
			"wake": {"life": 0.30, "blunt": 0.7, "ribbons": [[0.0, 0.0, 0.62, 0.05, 0.0], [-0.10, 0.06, 0.30, 0.12, 0.005],
					[0.11, -0.05, 0.30, 0.12, 0.01], [0.02, 0.13, 0.20, 0.16, 0.015]]},
			"embers": {"count": 7, "span": 1.7, "reach": 0.42, "rise": 1.5, "swirl": 1.6,
					"size": Vector2(0.008, 0.020), "stretch": 0.8}},
}

const DUST := {"tint": Color(0.68, 0.65, 0.56), "deep": Color(0.56, 0.54, 0.48)}
const SMOKE := {"tint": Color(0.30, 0.27, 0.25), "deep": Color(0.10, 0.10, 0.11)}

## Un éclat bref : « seconds » avant de le retirer, puis ses pièces, [sorte (SHADERS de
## power_parts.gd), réglages]. À part, communs à toutes les pièces : « up » (m au-dessus du
## point), « count » (grains), « half » (demi-côté d'un tapis), « radius » et « span » d'un
## halo, « energy », « range » et « span » d'une lampe.
const BURSTS := {
	# Un coup de vent au départ d'un Dash, puis les pieds qui freinent.
	"gust": {"seconds": 0.6, "parts": [
			["ground", {"half": 1.7, "wave_span": 0.34, "wave_width": 0.40}],
			["dust", {"count": 12, "span": 0.55, "reach": 1.1, "rise": 0.5, "size": Vector2(0.10, 0.22), "grow": 1.6,
					"up": 0.12, "power": 0.55}],
			["swarm", {"count": 14, "span": 0.40, "reach": 1.3, "rise": 0.7, "size": Vector2(0.010, 0.022),
					"stretch": 1.6, "up": 0.6}]]},
	"skid": {"seconds": 0.55, "parts": [
			["dust", {"count": 9, "span": 0.50, "reach": 0.7, "rise": 0.5, "size": Vector2(0.09, 0.18), "grow": 1.7,
					"up": 0.10, "power": 0.5}]]},
	# Le sprint s'enclenche : un anneau d'or au sol, des étincelles aux talons.
	"spur": {"seconds": 0.8, "parts": [
			["ground", {"half": 1.9, "wave_span": 0.42, "wave_width": 0.42}],
			["swarm", {"count": 22, "span": 0.65, "reach": 0.9, "rise": 1.6, "fall": 2.5, "size": Vector2(0.010, 0.026),
					"stretch": 1.3, "up": 0.15}],
			["dust", {"count": 8, "span": 0.55, "reach": 0.8, "rise": 0.5, "size": Vector2(0.09, 0.18), "grow": 1.6,
					"up": 0.10, "power": 0.45}],
			["lamp", {"energy": 1.6, "range": 5.0, "span": 0.35, "up": 0.4}]]},
	"leap": {"seconds": 0.8, "parts": [
			["ground", {"half": 2.4, "wave_span": 0.42, "wave_width": 0.55, "dust": 0.75}],
			["dust", {"count": 16, "span": 0.75, "reach": 1.5, "rise": 0.7, "size": Vector2(0.12, 0.26), "grow": 1.8,
					"up": 0.12, "power": 0.7}],
			["swarm", {"count": 26, "span": 0.70, "reach": 0.9, "rise": 3.4, "fall": 3.0, "size": Vector2(0.010, 0.028),
					"stretch": 1.5, "up": 0.2}],
			["lamp", {"energy": 1.8, "range": 6.0, "span": 0.35, "up": 0.5}]]},
	"landing": {"seconds": 0.8, "parts": [
			["ground", {"half": 2.2, "wave_span": 0.40, "wave_width": 0.6, "dust": 1.0}],
			["dust", {"count": 18, "span": 0.75, "reach": 1.5, "rise": 0.6, "size": Vector2(0.12, 0.28), "grow": 1.7,
					"up": 0.10, "power": 0.8}]]},
	# Une boule de feu éclate : son souffle, 3 m (POWERS.fire.radius), est celui des règles.
	"blast": {"seconds": 7.0, "parts": [
			["halo", {"radius": 4.2, "span": 0.24, "up": 0.4, "rays": 0.8}],
			["blast", {"count": 12, "span": 0.75, "reach": 3.0, "rise": 1.3, "up": 0.2}],
			["swarm", {"count": 44, "span": 1.15, "reach": 3.0, "rise": 3.2, "fall": 7.0, "size": Vector2(0.014, 0.042),
					"stretch": 1.6, "up": 0.3}],
			["dust", {"count": 22, "span": 2.1, "reach": 1.3, "rise": 2.0, "size": Vector2(0.45, 0.85), "grow": 1.4,
					"up": 0.4, "power": 0.55, "late": 0.12, "tint": SMOKE.tint, "deep": SMOKE.deep}],
			["ground", {"half": 3.4, "wave_span": 0.42, "wave_width": 0.55, "scorch": 1.9, "scorch_span": 6.5}],
			["lamp", {"energy": 7.0, "range": 13.0, "span": 0.55, "up": 1.2}]]},
	# Le pouvoir entre dans le corps de qui a prié.
	"gain": {"seconds": 1.3, "parts": [
			["halo", {"radius": 1.9, "span": 0.50, "up": 1.15, "rays": 1.0}],
			["ground", {"half": 3.0, "wave_span": 0.60, "wave_width": 0.45}],
			["swarm", {"count": 40, "span": 1.15, "reach": 1.4, "rise": 1.3, "fall": 1.2, "size": Vector2(0.012, 0.034),
					"stretch": 1.2, "up": 1.1}],
			["lamp", {"energy": 3.5, "range": 8.0, "span": 0.6, "up": 1.3}]]},
}

## La boule de feu : dans la main pendant l'incantation, puis en vol (fire_view.gd).
const FIRE := {"radius": 0.40, "halo": 1.0, "lamp": {"energy": 3.0, "range": 10.0},
		"hand": {"radius": 0.15, "tail": 0.85, "above": 0.21, "halo": 0.55, "energy": 1.6},
		"gather": {"count": 22, "span": 0.42, "reach": 0.75, "swirl": 2.6, "size": Vector2(0.008, 0.020), "stretch": 1.4},
		"trail": {"count": 38, "span": 0.55, "reach": 0.32, "rise": 0.35, "fall": 1.4, "size": Vector2(0.012, 0.030), "stretch": 0.5}}


static func tint(key: String) -> Color:
	return PowerRules.POWERS[key].color


static func core(key: String) -> Color:
	return LOOKS[key].core


static func deep(key: String) -> Color:
	return LOOKS[key].deep


## La teinte pour un texte : assez claire pour se lire partout.
static func ink(key: String) -> Color:
	return tint(key).lerp(core(key), 0.45)
