extends RefCounted
## La sensation des coups : apparence seule, rien ne change aux règles. Une issue = une
## entrée de FEEL. Réglage du joueur : user://feel.json {"shake": 0 à 1, "stop": bool},
## ou « -- --secousses=0 » (0 coupe secousse et arrêt d'image).

const LocalFile := preload("res://src/game/local_file.gd")

const PATH := "user://feel.json"
const MAX_BYTES := 1024
const DEFAULT_WEIGHT := 1.0
## Poids d'une arme : multiplie le recul de la victime et la secousse.
const WEIGHT := {"fists": 0.6, "dagger": 0.75, "leech_blade": 0.85, "sword": 1.0, "frost_blade": 1.15, "spear": 1.0,
		"axe": 1.35, "mace": 1.45, "troll_club": 1.7, "wreck_club": 1.7, "bell_club": 1.7, "lordblade": 1.35, "claws": 1.2,
		"warhammer": 1.7, "halberd": 1.4, "cutlass": 0.85,
		"menhir_hammer": 1.85, "thorn_sword": 1.05, "ninth_blade": 0.95, "obsidian_axe": 1.45, "aurora_spear": 1.1}

## lean : bascule du buste (rad) ; push : recul visuel (m) ; seconds : durée du recul.
## shake_deal, shake_take : secousse (m) de l'attaquant et de la victime, si c'est moi.
## stop : arrêt d'image (s). burst : éclat au point touché ({} : les étincelles de garde
## suffisent) : color, rays, reach (m), width, core (rayon du cœur), seconds, height (m).
const FEEL := {
	"hit": {"lean": 0.28, "push": 0.14, "seconds": 0.22, "shake_deal": 0.025, "shake_take": 0.06,
			"stop": 0.05, "burst": {"color": Color(1.0, 0.3, 0.22), "rays": 7, "reach": 0.34,
			"width": 0.06, "core": 0.09, "seconds": 0.16, "height": 1.15}},
	"head": {"lean": 0.45, "push": 0.2, "seconds": 0.3, "shake_deal": 0.045, "shake_take": 0.09,
			"stop": 0.09, "burst": {"color": Color(1.0, 0.86, 0.15), "rays": 12, "reach": 0.62,
			"width": 0.045, "core": 0.14, "seconds": 0.3, "height": 1.72}},
	"technique": {"lean": 0.4, "push": 0.24, "seconds": 0.3, "shake_deal": 0.05, "shake_take": 0.09,
			"stop": 0.09, "burst": {"color": Color(1.0, 0.62, 0.12), "rays": 10, "reach": 0.5,
			"width": 0.055, "core": 0.12, "seconds": 0.24, "height": 1.15}},
	"block": {"lean": 0.0, "push": 0.1, "seconds": 0.18, "shake_deal": 0.02, "shake_take": 0.03,
			"stop": 0.03, "burst": {}},
	"parry": {"lean": 0.0, "push": 0.0, "seconds": 0.2, "shake_deal": 0.06, "shake_take": 0.02,
			"stop": 0.1, "burst": {}},
	"break": {"lean": 0.2, "push": 0.22, "seconds": 0.3, "shake_deal": 0.05, "shake_take": 0.08,
			"stop": 0.08, "burst": {}},
}
const BURST_FRONT := 0.18 ## l'éclat est sur le corps touché : d'autant devant son axe
const SHAKE_SECONDS := 0.18
const SHAKE_SPEED := 70.0 ## oscillations (rad/s)
const SHAKE_MAX := 0.1    ## mètres, à réglage plein
## Une explosion (boule de feu) : secousse au plus près (m) et distance où elle s'éteint.
const BLAST := {"shake": 0.09, "far": 14.0}


static func weight(weapon: String) -> float:
	return float(WEIGHT.get(weapon, DEFAULT_WEIGHT))


## {shake, stop} : valeurs sûres, quoi qu'on reçoive.
static func clean(raw: Dictionary) -> Dictionary:
	var out := {"shake": 1.0, "stop": true}
	var shake: Variant = raw.get("shake")
	if LocalFile.is_count(shake):
		out.shake = minf(shake, 1.0)
	if typeof(raw.get("stop")) == TYPE_BOOL:
		out.stop = raw.stop
	return out


static func load_settings(args := OS.get_cmdline_user_args(), path := PATH) -> Dictionary:
	var out := clean(LocalFile.read(path, MAX_BYTES))
	for arg: String in args:
		if arg.begins_with("--secousses="):
			out.shake = clampf(arg.get_slice("=", 1).to_float(), 0.0, 1.0)
			out.stop = out.shake > 0.0
	return out


## Recul à l'instant « t » : {tilt (Vector3, rotation x et z), offset (m)}, dans le repère
## d'un modèle. « away » : direction horizontale, dans ce repère, qui fuit le coup.
static func recoil(kind: String, heft: float, away: Vector3, t: float) -> Dictionary:
	var feel: Dictionary = FEEL[kind]
	var k := clampf(t / float(feel.seconds), 0.0, 1.0)
	var s := sin(sqrt(k) * PI) # part vite, revient doucement
	var lean := float(feel.lean) * heft * s
	return {"tilt": Vector3(away.z * lean, 0, -away.x * lean), "offset": away * float(feel.push) * heft * s}
