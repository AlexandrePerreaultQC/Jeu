extends RefCounted
## État et poses de combat d'une silhouette, communs au joueur et aux autres.
## Aucun nœud : FighterView et MatchView appliquent la pose rendue par pose().
## Les durées viennent de Rules : la pose d'impact tombe à la fin de l'élan.

const Body := preload("res://src/view/body_parts.gd")
const Rules := preload("res://src/game/rules.gd")

const RAISE: float = Rules.CHARGE.raise ## part de l'élan passée à armer, le reste à frapper
const FADE := 0.1           ## fondu quand une pose est interrompue
const TRAIL_FRAMES := 6     ## images de la traînée pendant la frappe
const TRAIL_TAIL := 2       ## images où elle s'efface après l'impact
const WIND_EXTRA := 0.2     ## pleine charge : l'arme recule d'autant au-delà de la pose armée
## La touche se joue plus loin que le bras ne porte : le coup s'accompagne d'un pas vers la
## cible et le corps pivote pour que la pointe y arrive. Apparence seule, la portée est dans
## Rules. « body » : de l'axe de la cible à sa surface, lame un peu enfoncée.
const CONTACT := {"body": 0.12, "step_max": 1.1, "turn_max": 0.4, "half_width": 0.45}

## Gestes de coup, un par style (« strike » dans Rules.WEAPONS). Chaque clé : bras droit,
## bras gauche, arme (rad), torsion, buste, avancée. « armed » arme levée, « mid » milieu
## de la frappe, « hit » impact. Bras : x vers l'avant et le haut, y balaie de droite (-)
## à gauche (+), z écarte. flat : traînée en lame verticale (un estoc avance droit).
const STRIKES := {
	"slash": { # taille en diagonale, de l'épaule droite à la hanche gauche
		"armed": [Vector3(2.55, -0.6, 0.6), Vector3(0.8, 0.3, -0.35), -0.45, -0.5, 0.1, -0.05],
		"mid": [Vector3(1.85, -0.05, 0.15), Vector3(0.3, 0, -0.3), -1.15, -0.05, -0.1, 0.22],
		"hit": [Vector3(1.15, 0.5, -0.1), Vector3(-0.35, 0, -0.25), -1.5, 0.4, -0.26, 0.34]},
	"chop": { # abattage à la verticale
		"armed": [Vector3(3.1, 0.0, 0.3), Vector3(2.4, -0.3, 0), -0.15, -0.2, 0.28, -0.1],
		"mid": [Vector3(2.2, 0.0, 0.1), Vector3(1.6, -0.4, 0), -0.95, 0.0, -0.05, 0.2],
		"hit": [Vector3(1.05, 0.0, -0.05), Vector3(0.8, -0.3, 0), -1.5, 0.1, -0.4, 0.4]},
	# Masse : la tête part de loin derrière l'épaule, tout le corps la suit et plonge avec.
	"mace": {
		"armed": [Vector3(3.35, -0.45, 0.45), Vector3(1.3, 0.5, -0.5), 0.55, -0.7, 0.3, -0.14],
		"mid": [Vector3(2.45, -0.15, 0.2), Vector3(0.5, 0.2, -0.45), -0.55, -0.1, 0.02, 0.2],
		"hit": [Vector3(0.8, 0.25, -0.05), Vector3(-0.6, 0, -0.45), -1.5, 0.35, -0.48, 0.52]},
	"thrust": { # estoc : tiré en arrière, l'arme reste à plat
		"armed": [Vector3(-0.8, 0.0, 0.2), Vector3(1.1, -0.55, 0), 0.8, -0.6, 0.1, -0.1],
		"mid": [Vector3(0.45, 0.0, 0.08), Vector3(1.25, -0.5, 0), -0.45, -0.2, -0.08, 0.3],
		"hit": [Vector3(1.57, 0.0, 0), Vector3(0.5, -0.2, -0.3), -1.57, 0.25, -0.24, 0.6], "flat": true},
	"punch": {
		"armed": [Vector3(-0.85, 0, 0.3), Vector3(0.9, -0.3, 0), 0.0, -0.55, 0.08, -0.05],
		"mid": [Vector3(0.5, -0.1, 0.15), Vector3(0.55, -0.15, 0), 0.0, -0.05, -0.04, 0.15],
		"hit": [Vector3(1.65, -0.2, 0), Vector3(0.2, 0, 0), 0.0, 0.45, -0.15, 0.3]},
	"shot": {
		"armed": [Vector3(1.57, 0, 0), Vector3(1.57, -0.4, 0), 0.0, 0.0, 0.0, 0.0],
		"mid": [Vector3(1.57, 0, 0), Vector3(1.57, -0.4, 0), 0.0, 0.0, 0.0, 0.0],
		"hit": [Vector3(1.57, 0, 0), Vector3(1.57, -0.4, 0), 0.0, 0.0, 0.0, 0.0]},
}
const RECOIL_SECONDS := 0.22
const HIPS := Vector3(0, 0.9, 0)
const CROUCH_BLEND := 0.15  ## secondes pour s'accroupir ou se relever
## Jambes pliées (radians), un genou un peu devant l'autre : cuisses vers l'avant et
## tibias repliés. Réglés pour que les pieds touchent le sol avec Rules.CROUCH_DROP.
const CROUCH_THIGH: Array[float] = [1.3, 0.9]
const CROUCH_KNEE: Array[float] = [2.0, 2.05]

## Allure (radians et mètres) : pli du genou à la course, affaissement du corps quand les
## jambes s'écartent, buste penché et épaules qui tournent ; souffle à l'arrêt ; réception
## d'un saut ou d'une chute. Apparence seule : rien ici ne change la zone touchée.
const GAIT := {"knee": 1.15, "knee_rest": 0.08, "dip": 0.055, "lean": 0.11, "sway": 0.09,
		"breath_speed": 2.1, "breath_rise": 0.008, "breath_arm": 0.035,
		"land_seconds": 0.24, "land_dip": 0.13, "land_knee": 0.9,
		"land_fall": 4.5, "roll_knee": 1.3, "air_knee": 0.7,
		"air_blend": 0.12, "air_speed": 4.0, "pickup": 30.0, "turn_speed": 20.0}

## Comment chaque arme se porte au repos, à la marche et à la course.
## arm : [min, max] de l'avancée du bras ; out : bras écarté du corps ; pitch : hausse de
## l'arme dans le monde (0 = pointée devant, PI/2 = dressée) ; yaw : pointe vers
## l'extérieur ; roll : autour de l'axe de l'arme ; fist : orientation du poing fermé.
const CARRY := {
	"sword": {"arm": [0.1, 0.45], "out": 0.19, "pitch": 0.5, "yaw": 0.36, "roll": 0.75},
	"lordblade": {"arm": [0.1, 0.45], "out": 0.19, "pitch": 0.55, "yaw": 0.36, "roll": 0.75},
	"troll_club": {"arm": [0.1, 0.45], "out": 0.2, "pitch": 1.05, "yaw": 0.2, "roll": 0.0},
	"leech_blade": {"arm": [0.1, 0.45], "out": 0.19, "pitch": 0.45, "yaw": 0.38, "roll": 0.75},
	"frost_blade": {"arm": [0.1, 0.45], "out": 0.19, "pitch": 0.52, "yaw": 0.36, "roll": 0.75},
	"dagger": {"arm": [0.1, 0.45], "out": 0.19, "pitch": 0.35, "yaw": 0.4, "roll": 0.7},
	"axe": {"arm": [0.1, 0.45], "out": 0.16, "pitch": 0.95, "yaw": 0.2, "roll": 0.0},
	# Masse : posée sur l'épaule, tête en arrière.
	"mace": {"arm": [0.85, 1.05], "out": 0.14, "pitch": 2.25, "yaw": 0.12, "roll": 0.0},
	"spear": {"arm": [0.1, 0.45], "out": 0.18, "pitch": 1.36, "yaw": 0.0, "roll": 0.0},
	# Luth : tenu par le manche, la caisse en avant et vers le sol, la table vers l'extérieur.
	"lute": {"arm": [0.1, 0.45], "out": 0.21, "pitch": -0.55, "yaw": 0.3, "roll": 1.9},
	# Arc : tenu dressé devant le corps, un peu en travers, la corde vers le milieu.
	# rest : avancée du bras (radians) ; out : son écart (négatif : ramené devant) ; swing :
	# son balancement à la marche. En degrés : tilt : élévation de l'arc (90 = dressé) ;
	# cant : haut écarté du corps ; string : côté de la corde, de « vers le corps » (0) à
	# « vers l'arrière » (90). crouch_* : couché en travers pour ne pas toucher terre ; ride_* :
	# en selle. En visée (radians) : aim_in : bras de l'arc ramené devant le visage ; aim_yaw
	# et pull_yaw : la main de la corde, à la corde puis bandée. En mètres : brace : de la
	# poignée à la corde au repos ; pull : de combien on la tire.
	"bow": {"rest": 0.75, "swing": 0.08, "out": -0.42, "tilt": 90.0, "cant": 18.0, "string": 0.0,
			"crouch_cant": 62.0, "ride_cant": 14.0, "ride_rest": 1.0, "ride_out": 0.05,
			"aim_in": -0.4, "aim_yaw": -1.18, "pull_yaw": -0.55, "brace": 0.30, "pull": 0.32},
	# Arbalète : basse, pointée devant et vers le sol. Sa crosse suit l'axe -Y.
	"crossbow": {"arm": [0.15, 0.45], "out": 0.16, "pitch": 1.15, "yaw": 0.12, "roll": 0.0,
			"fist": Vector3(PI * 0.5, 0, 0)},
}

var equipped := ""          ## arme de l'ensemble en main ("fists" si la case est vide)
var shown := "fists"        ## arme dessinée en ce moment
var shield := 0
var guard := false
var stagger := false
var stride := 0.0            ## foulée, de -1 à 1 : le bras qui porte l'arc la suit
var crouch := 0.0            ## accroupi, de 0 à 1
var mounted := false
var back_z := 0.42          ## profondeur du bouclier porté au dos
var guard_x := -0.17        ## décalage du bouclier en garde (le joueur est vu de dos)

var aiming := false         ## arc ou arbalète épaulés
var elevation := 0.0        ## hauteur de la visée, en radians
var draw := -1.0             ## puissance de l'arc bandé (0 à 1), -1 sinon
var charge := -1.0           ## secondes de charge d'un coup de mêlée, -1 sinon
var _charge_k := 0.0         ## puissance montrée, gardée pendant la frappe
var _last := {}              ## dernière pose rendue
var _from := {}              ## pose d'où part le fondu
var _fade := 0.0
var stowed := ""             ## arme de l'ensemble rangé, portée au dos
var playing := false         ## il joue de l'instrument qu'il tient
var _aim_k := 0.0
var attack := -1.0          ## secondes depuis le départ du coup, -1 sinon
var attack_weapon := "fists"
var step := 0.0              ## pas de plus vers la cible à l'impact (m), voir close_in
var bend := 0.0              ## et pivot (rad) pour amener la pointe dessus
var advanced := 0.0          ## part du pas faite dans la dernière pose rendue
var slow_windup := 0.0      ## élan propre à ce porteur (le seigneur), 0 : celui de l'arme
var _swap := -1.0
var _old := "fists"
var _guard_k := 0.0
var _stagger_k := 0.0
var _clock := 0.0
var _recoil := -1.0
var _roll := -1.0
var _roll_dir := Vector3.FORWARD ## dans le monde


func equip(weapon: String) -> void:
	if weapon == equipped:
		return
	if equipped != "":
		_old = equipped
		_swap = 0.0
	else:
		shown = weapon
	equipped = weapon


## La pose change d'un coup : on y glisse depuis la dernière affichée.
func _blend() -> void:
	_from = _last
	_fade = FADE if not _last.is_empty() else 0.0


## Coup chargé abandonné.
func cancel() -> void:
	_blend()
	attack = -1.0
	charge = -1.0
	_charge_k = 0.0


func play_attack(weapon: String) -> void:
	_blend()
	_charge_k = 0.0
	step = 0.0
	bend = 0.0
	attack = 0.0
	attack_weapon = weapon
	shown = weapon
	_swap = -1.0


## Le coup qui part vise un corps dont l'axe est à « gap » mètres, droit devant.
func close_in(gap: float, weapon_length: float) -> void:
	var tip := strike_point(attack_weapon, weapon_length)
	step = clampf(gap - float(CONTACT.body) + tip.z, 0.0, float(CONTACT.step_max))
	bend = clampf(atan2(tip.x, maxf(step - tip.z, 0.5)), -float(CONTACT.turn_max),
			float(CONTACT.turn_max))


## Où la pointe va le plus loin devant le corps pendant la frappe (repère du modèle, -Z
## devant, sans pas de plus) : une taille passe devant puis finit sur le côté.
static func strike_point(weapon: String, length: float) -> Vector3:
	var best := Vector3.ZERO
	for frame in TRAIL_FRAMES:
		for pair: Array in trail_points(weapon, length, frame):
			var at: Vector3 = pair[0]
			if absf(at.x) <= float(CONTACT.half_width) and at.z < best.z:
				best = at
	return best


## Élan du coup en cours.
func windup() -> float:
	return slow_windup if slow_windup > 0.0 else float(Rules.WEAPONS[attack_weapon].windup)


func play_block() -> void:
	_recoil = 0.0


func play_roll(dir: Vector3) -> void:
	var flat := Vector3(dir.x, 0, dir.z)
	if flat.length_squared() < 0.0001:
		return
	_blend()
	charge = -1.0
	_roll = 0.0
	_roll_dir = flat.normalized()
	attack = -1.0


func rolling() -> bool:
	return _roll >= 0.0


func stop() -> void:
	charge = -1.0
	_fade = 0.0
	_last = {}
	attack = -1.0
	_recoil = -1.0
	_roll = -1.0
	_swap = -1.0
	_guard_k = 0.0
	_stagger_k = 0.0
	_aim_k = 0.0


func advance(delta: float) -> void:
	_clock += delta
	_aim_k = move_toward(_aim_k, 1.0 if (aiming or draw >= 0.0) and not stagger else 0.0, delta / 0.12)
	_guard_k = move_toward(_guard_k, 1.0 if guard and not stagger else 0.0, delta / 0.08)
	_stagger_k = move_toward(_stagger_k, 1.0 if stagger else 0.0, delta / 0.1)
	_fade = maxf(_fade - delta, 0.0)
	if stagger:
		if attack >= 0.0:
			_blend()
		attack = -1.0 # un vacillement annule le coup
		charge = -1.0
	if charge >= 0.0 and _roll < 0.0 and equipped != "":
		if attack < 0.0: # il chargeait déjà quand on l'a aperçu
			attack = windup() * RAISE
			attack_weapon = equipped
			step = 0.0
			bend = 0.0
		_charge_k = move_toward(_charge_k, Rules.charge_power(charge), delta * 2.0)
	if attack >= 0.0:
		attack += delta
		if charge >= 0.0: # arme levée tant qu'il tient
			attack = minf(attack, windup() * RAISE)
		if attack >= windup() + Rules.RECOVERY:
			attack = -1.0
	if _recoil >= 0.0:
		_recoil += delta
		if _recoil >= RECOIL_SECONDS:
			_recoil = -1.0
	if _roll >= 0.0:
		_roll += delta
		if _roll >= Rules.ROLL_SECONDS:
			_blend()
			_roll = -1.0
	if _swap >= 0.0:
		_swap += delta
		if _swap >= Rules.SWAP_SECONDS:
			_swap = -1.0
	if attack >= 0.0:
		shown = attack_weapon
	elif _swap >= 0.0 and _swap < Rules.SWAP_SECONDS * 0.5:
		shown = _old
	else:
		shown = equipped if equipped != "" else "fists"


## Traînée du coup : { "visible", "frame" }, pendant la frappe et juste après l'impact.
func swoosh() -> Dictionary:
	var off := {"visible": false, "frame": 0}
	if attack < 0.0 or charge >= 0.0 or not Rules.can_charge(attack_weapon) or attack_weapon == "fists":
		return off
	var start := windup() * RAISE
	var frame := 0
	if attack <= start:
		return off
	elif attack < windup():
		frame = int((attack - start) / (windup() - start) * TRAIL_FRAMES)
	else:
		frame = TRAIL_FRAMES - 1 + int(ceilf((attack - windup()) / 0.05))
	if frame >= TRAIL_FRAMES + TRAIL_TAIL:
		return off
	return {"visible": true, "frame": frame}


## Points de la traînée d'une arme longue de « length » pour une image : paires
## [pointe, bord intérieur], suivant le même mouvement que le bras.
static func trail_points(weapon: String, length: float, frame: int) -> Array:
	var keys := strike_keys(weapon)
	var flat: bool = STRIKES[style(weapon)].get("flat", false)
	var head := 1.0 if frame >= TRAIL_FRAMES - 1 else (frame + 0.6) / TRAIL_FRAMES # jamais devant la pointe
	var tail := maxf(head - 0.75, 0.0)
	if frame >= TRAIL_FRAMES:
		tail = lerpf(tail, 1.0, float(frame - TRAIL_FRAMES + 1) / (TRAIL_TAIL + 1))
	var out := []
	for n in 9:
		var k := n / 8.0
		var now := _strike_at(keys, lerpf(tail, head, k))
		var rig := Transform3D(Basis.from_euler(Vector3(now[4], now[3], 0)), Vector3(0, 0, -float(now[5])))
		var hand := rig * Transform3D(Basis.from_euler(now[0]), Body.SHOULDER) \
				* Transform3D(Basis(Vector3.RIGHT, now[2]), Body.HAND)
		var tip := hand * Vector3(0, 0, -length)
		if flat:
			var half := Vector3.UP * (0.02 + 0.09 * k)
			out.append([tip + half, tip - half])
		else:
			out.append([tip, hand * Vector3(0, 0, -length * lerpf(0.85, 0.35, k))])
	return out


## Rotation d'ensemble d'une roulade, autour des hanches : un tour dans la vraie
## direction. `yaw` est l'orientation du modèle. Rend une transformation identité hors roulade.
func roll_transform(yaw: float) -> Transform3D:
	var facing := Basis(Vector3.UP, yaw)
	if _roll < 0.0:
		return Transform3D(facing, Vector3.ZERO)
	var k := clampf(_roll / Rules.ROLL_SECONDS, 0.0, 1.0)
	var local := facing.inverse() * _roll_dir
	var turn := facing * Basis(Vector3.UP.cross(local).normalized(), TAU * k)
	return Transform3D(turn, HIPS - turn * HIPS + Vector3.DOWN * 0.12 * sin(k * PI))


## Cuisse « i » (0 ou 1) : de la marche (walk) à la pose accroupie selon k (0 à 1).
static func crouch_leg(i: int, walk: float, k: float) -> float:
	return lerpf(walk, CROUCH_THIGH[i] + walk * 0.35, k)


## Genou « i » : le tibia replié sous la cuisse.
static func crouch_knee(i: int, k: float) -> float:
	return -CROUCH_KNEE[i] * k


## Genou pendant la marche : il se plie quand la jambe revient vers l'avant. `phase` est
## celle de la foulée, `way` 1 ou -1 selon la jambe, `run` l'allure de 0 à 1.
static func stride_knee(phase: float, way: float, run: float) -> float:
	return -(maxf(cos(phase) * way, 0.0) * float(GAIT.knee) + float(GAIT.knee_rest)) * run


## Le corps descend un peu quand les jambes sont écartées.
static func stride_dip(phase: float, run: float) -> float:
	return sin(phase) * sin(phase) * float(GAIT.dip) * run


## Force de la réception (0 à 1), « left » secondes avant sa fin.
static func landing(left: float) -> float:
	return sin(clampf(left / float(GAIT.land_seconds), 0.0, 1.0) * PI)


## Port d'une arme au repos et à la marche : [rotation x du bras droit, inclinaison de
## l'arme]. Sans effet cumulé : on peut redonner au bras la valeur rendue (le joueur la
## relit à chaque image).
static func carry(weapon: String, base_r: float) -> Vector2:
	var held: Dictionary = CARRY.get(weapon, CARRY.sword)
	if held.has("string"): # arme portée par direction : l'inclinaison est dans hand_basis
		return Vector2(held.rest, 0.0)
	var x := clampf(base_r, held.arm[0], held.arm[1])
	return Vector2(x, float(held.pitch) - x)


## Orientation dans le modèle d'une arme portée par direction (l'arc) : -Z le long de la
## branche du haut, +Y du côté de la corde.
func _carry_basis(held: Dictionary) -> Basis:
	var cant: float = held.ride_cant if mounted else lerpf(held.cant, held.crouch_cant, crouch)
	var lean := Basis(Vector3.BACK, -deg_to_rad(cant)) * Basis(Vector3.RIGHT, deg_to_rad(held.tilt))
	var side := deg_to_rad(held.string)
	var string_dir := lean * Vector3(-cos(side), sin(side), 0) # perpendiculaire à l'axe
	var back := -(lean * Vector3.FORWARD)
	return Basis(string_dir.cross(back), string_dir, back)


## Pose voulue. base_l, base_r : rotation x des bras donnée par la marche ; rest_hand :
## inclinaison de l'arme au repos. Rend {la, ra, hand, aim, shield, twist, lean, lunge, legs}.
## « aim » non nul : direction de l'arme, qui remplace « hand » ; « legs » NAN : marche.
func pose(base_l: float, base_r: float, rest_hand: float) -> Dictionary:
	var p := {"la": Vector3(base_l, 0, 0), "ra": Vector3(base_r, 0, 0), "hand": rest_hand,
			"aim": Vector3.ZERO, "shield": _rest_shield(base_l), "twist": 0.0, "lean": 0.0,
			"lunge": 0.0, "step": 0.0, "legs": NAN, "aimed": 0.0, "free": 1.0}
	var held: Dictionary = CARRY.get(shown, {})
	p.ra.z = held.get("out", 0.0) # arme : bras un peu écarté du corps
	if held.has("string"):
		p.ra.x = float(held.ride_rest) if mounted else float(held.rest) + float(held.swing) * stride
		if mounted: # à côté de l'encolure
			p.ra.z = held.ride_out
		p.carry = _carry_basis(held)
	if _roll >= 0.0:
		p.la = Vector3(1.3, -0.4, 0)
		p.ra = Vector3(1.3, 0.4, 0)
		p.legs = 1.5
		p.free = 0.0
		return p
	if _swap >= 0.0 and attack < 0.0:
		var down := 1.0 - absf(_swap / Rules.SWAP_SECONDS * 2.0 - 1.0)
		p.ra = Vector3(lerpf(p.ra.x, -0.35, down), 0, lerpf(p.ra.z, 0.25, down))
		p.hand = lerpf(rest_hand, -1.4, down)
	if playing_now():
		# Main gauche au manche, la droite gratte ; le luth lui-même : lute_transform().
		var strum := sin(_clock * 9.0)
		p.la = Vector3(1.2 + 0.03 * sin(_clock * 2.3), 0, -0.04)
		p.ra = Vector3(0.82 + 0.09 * strum, 0, -0.4)
		p.twist = 0.04 * sin(_clock * 2.3)
		p.free = 0.0
		p.shield = _on_back()
		return p
	if _guard_k > 0.0 and attack < 0.0:
		_guard_pose(p, _guard_k)
	var shouldered: bool = _aim_k > 0.0 and Rules.WEAPONS.get(shown, {}).get("speed", 0.0) > 0.0
	if shouldered:
		# Bras tendus vers la cible.
		p.aimed = _aim_k
		var up := 1.57 + elevation
		p.ra = (p.ra as Vector3).lerp(Vector3(up, 0, 0), _aim_k)
		p.la = (p.la as Vector3).lerp(Vector3(up, -0.4, 0), _aim_k)
		p.hand = lerpf(p.hand, 0.0, _aim_k)
		if held.has("string"):
			# L'arc devant le visage, l'autre main à la corde, qu'elle ramène vers la joue.
			p.elevation = elevation
			p.ra.z = lerpf(p.ra.z, held.aim_in, _aim_k)
			var yaw: float = held.aim_yaw + held.pull_yaw * maxf(draw, 0.0)
			p.la = (p.la as Vector3).lerp(Vector3(up, yaw, 0), _aim_k)
		elif draw >= 0.0 and Rules.can_draw(shown):
			p.la = Vector3(up - 0.3 * draw, -0.4 - 0.6 * draw, 0)
			p.twist -= 0.3 * draw
	if attack >= 0.0 and not shouldered:
		var carried: float = (p.ra as Vector3).x
		_attack_pose(p)
		if Rules.WEAPONS.get(shown, {}).get("speed", 0.0) > 0.0:
			p.aimed = clampf(((p.ra as Vector3).x - carried) / maxf(1.57 - carried, 0.1), 0.0, 1.0)
		else:
			# Le poignet quitte son port le temps du coup.
			p.free = 1.0 - smoothstep(0.0, 0.3, attack / windup()) \
					* (1.0 - smoothstep(0.0, 1.0, (attack - windup()) / Rules.RECOVERY))
	if _recoil >= 0.0:
		var s := sin(_recoil / RECOIL_SECONDS * PI)
		p.lean += 0.16 * s
		p.la.x += 0.45 * s
		p.ra.x += 0.55 * s
		p.shield.origin += Vector3(0, 0.05, 0.14) * s
	if _stagger_k > 0.0:
		var w := sin(_clock * 13.0) * 0.09
		var k := _stagger_k
		p.la = (p.la as Vector3).lerp(Vector3(0.45 + w, 0, -1.35), k)
		p.ra = (p.ra as Vector3).lerp(Vector3(0.45 - w, 0, 1.35), k)
		p.hand = lerpf(p.hand, -0.5, k)
		p.free *= 1.0 - k
		p.aim = Vector3.ZERO
		p.lean = lerpf(p.lean, 0.42 + w, k)
		p.twist = lerpf(p.twist, w * 2.0, k)
		p.shield = (p.shield as Transform3D).interpolate_with(_rest_shield_at(p.la), k)
	_last = {"ra": p.ra, "la": p.la, "hand": p.hand, "twist": p.twist, "lean": p.lean, "lunge": p.lunge,
			"step": p.step}
	if _fade > 0.0:
		var back := _fade / FADE
		for key: String in ["ra", "la"]:
			p[key] = (p[key] as Vector3).lerp(_from[key], back)
		for key: String in ["hand", "twist", "lean", "lunge", "step"]:
			p[key] = lerpf(p[key], _from[key], back)
	advanced = p.step
	return p


## Joue-t-il en ce moment (pas en pleine roulade ni vacillement) ?
func playing_now() -> bool:
	return playing and _roll < 0.0 and not stagger and Rules.is_instrument(shown)


## Place de l'instrument joué, en travers du ventre, dans le repère du modèle : manche vers
## la main gauche, table vers l'avant.
func lute_transform() -> Transform3D:
	var z := Vector3(-0.92, 0.39, 0.0).normalized() # de la caisse vers le chevillier
	var face := Vector3(0, 0, -1)
	var basis := Basis(face.cross(z), face, z)
	return Transform3D(basis, Vector3(0.13, 1.0 + 0.008 * sin(_clock * 9.0), -0.36) - basis * Vector3(0, 0, -0.74))


func _on_arm() -> bool:
	var weapon := shown if attack < 0.0 else equipped
	if weapon == "":
		weapon = "fists"
	return Rules.usable_shield(weapon, maxi(shield, 1)) > 0


func _rest_shield(base_l: float) -> Transform3D:
	if _on_arm():
		return _rest_shield_at(Vector3(base_l, 0, 0))
	return _on_back()


## Bouclier au dos : par-dessus l'arme rangée, s'il y en a une.
func _on_back() -> Transform3D:
	var z := back_z + (0.09 if back_weapon() != "" else 0.0)
	return Transform3D(Basis(Vector3.UP, PI), Vector3(0, 1.16, z))


## Arme à dessiner au dos, "" s'il n'y en a pas. Au début d'un échange, l'ancienne
## arme est encore en main : c'est la nouvelle qu'on voit au dos.
func back_weapon() -> String:
	var out := stowed
	if _swap >= 0.0 and _swap < Rules.SWAP_SECONDS * 0.5:
		out = equipped
	return "" if out == "fists" else out


## Place de l'arme rangée, en travers du dos, dans le repère du modèle.
func back_transform() -> Transform3D:
	var weapon := back_weapon()
	var center := Vector3(0, 1.18, back_z - 0.02)
	if weapon == "crossbow": # déjà à plat : crosse vers le bas
		var flat := Basis(Vector3.BACK, 0.45)
		return Transform3D(flat, center - flat * Vector3(0, -0.28, 0))
	# Lames : poignée à l'épaule droite, pointe en bas ; les autres, tête en haut.
	var dir := Vector3(-0.5, -1, 0) if Rules.WEAPONS.get(weapon, {}).get("blade", false) else Vector3(0.45, 1, 0)
	var z := -dir.normalized() # image de l'axe Z de la maille, pointée vers -Z
	var basis: Basis
	if Rules.WEAPONS.get(weapon, {}).get("thin_x", false): # minces selon X
		basis = Basis(Vector3.BACK, z.cross(Vector3.BACK), z)
	else: # lames minces selon Y
		basis = Basis(Vector3.BACK.cross(z), Vector3.BACK, z)
	var middle: float = Rules.WEAPONS.get(weapon, {}).get("middle", 0.0)
	var belly := 0.12 if weapon == "bow" else 0.0
	return Transform3D(basis, center - basis * Vector3(0, belly, middle))


## Flèche encochée, dans le repère du modèle : elle recule avec la corde.
func nock_transform() -> Transform3D:
	var tilt := Basis(Vector3.RIGHT, elevation)
	# La queue de la flèche (0,45 m derrière son milieu) reste sur la corde ; la main de l'arc
	# est à un bras (0,52 m) devant l'épaule.
	var bow: Dictionary = CARRY.bow
	var x: float = Body.SHOULDER.x + 0.52 * sin(float(bow.aim_in))
	var tail: float = -0.52 * cos(float(bow.aim_in) * 0.5) + float(bow.brace) \
			+ float(bow.pull) * maxf(draw, 0.0)
	return Transform3D(tilt, Vector3(x, Body.SHOULDER.y, 0) + tilt * Vector3(0, 0, tail - 0.45))


## De combien la corde est tirée (m), pour le dessin de l'arc.
func string_pull() -> float:
	return float(CARRY.bow.pull) * maxf(draw, 0.0) if nocked() and shown == "bow" else 0.0


func nocked() -> bool:
	return draw >= 0.0 and Rules.can_draw(shown) and _roll < 0.0 and not stagger


## Bouclier sanglé à l'avant-bras gauche, tourné à demi vers l'extérieur.
func _rest_shield_at(arm: Vector3) -> Transform3D:
	if not _on_arm():
		return _on_back()
	var bone := Transform3D(Basis.from_euler(arm), Body.SHOULDER * Vector3(-1, 1, 1))
	return bone * Transform3D(Basis(Vector3.UP, 1.15), Vector3(-0.14, -0.4, -0.02))


func _guard_pose(p: Dictionary, k: float) -> void:
	p.free = 1.0 - k
	var la := Vector3(1.15, -0.6, 0)
	if _on_arm() and shield > 0:
		p.la = (p.la as Vector3).lerp(la, k)
		p.ra = (p.ra as Vector3).lerp(Vector3(0.55, 0, 0.3), k)
		p.hand = lerpf(p.hand, 0.2, k)
		p.shield = (p.shield as Transform3D).interpolate_with(
				Transform3D(Basis(Vector3.UP, -0.1), Vector3(guard_x, 1.2, -0.48)), k)
	else:
		# Arme en travers du buste.
		p.la = (p.la as Vector3).lerp(la, k)
		p.ra = (p.ra as Vector3).lerp(Vector3(1.25, 0.5, 0), k)
		p.aim = Vector3(-1.0, 0.55, -0.1).normalized()
		p.aim_k = k
	p.lean -= 0.08 * k
	p.twist += 0.12 * k


## Une clé de coup : bras droit, bras gauche, arme, torsion, buste, avancée.
static func _key(ra: Vector3, la: Vector3, hand: float, twist: float, lean: float,
		lunge: float) -> Array:
	return [ra, la, hand, twist, lean, lunge]


static func _mix(a: Array, b: Array, k: float) -> Array:
	return [(a[0] as Vector3).lerp(b[0], k), (a[1] as Vector3).lerp(b[1], k), lerpf(a[2], b[2], k),
			lerpf(a[3], b[3], k), lerpf(a[4], b[4], k), lerpf(a[5], b[5], k)]


static func style(weapon: String) -> String:
	if Rules.WEAPONS.get(weapon, {}).get("speed", 0.0) > 0.0:
		return "shot"
	if STRIKES.has(weapon): # geste propre à cette arme
		return weapon
	return Rules.WEAPONS.get(weapon, {}).get("strike", "slash")


## Poses armée, d'impact et de milieu de frappe d'une arme.
static func strike_keys(weapon: String) -> Array:
	var moves: Dictionary = STRIKES[style(weapon)]
	return [moves.armed, moves.hit, moves.mid]


## Pose à la fraction « s » (0 à 1) de la frappe, qui accélère jusqu'à l'impact.
static func _strike_at(keys: Array, s: float) -> Array:
	var k := pow(clampf(s, 0.0, 1.0), 1.4) * 2.0
	return _mix(keys[0], keys[2], k) if k < 1.0 else _mix(keys[2], keys[1], k - 1.0)


func _attack_pose(p: Dictionary) -> void:
	var wind := windup()
	var keys := strike_keys(attack_weapon)
	var rest := _key(p.ra, p.la, p.hand, p.twist, p.lean, p.lunge)
	# La charge porte l'arme plus loin en arrière que la pose armée.
	keys[0] = _mix(keys[0], keys[1], -WIND_EXTRA * _charge_k)
	var now: Array
	if attack < wind:
		var k := attack / wind
		if k < RAISE:
			now = _mix(rest, keys[0], ease(k / RAISE, 0.5))
		else:
			now = _strike_at(keys, (k - RAISE) / (1.0 - RAISE))
	else:
		now = _mix(keys[1], rest, smoothstep(0.0, 1.0, (attack - wind) / Rules.RECOVERY))
	p.ra = now[0]
	p.la = now[1]
	p.hand = now[2]
	p.twist = now[3]
	p.lean = now[4]
	p.lunge = now[5]
	# Le pas part avec la frappe, atteint la cible à l'impact et revient avec le bras.
	var reach := smoothstep(wind * RAISE, wind, attack) if attack < wind \
			else 1.0 - smoothstep(0.0, 1.0, (attack - wind) / Rules.RECOVERY)
	p.step = step * reach
	p.twist += bend * reach
	if charge >= 0.0 and _charge_k >= 0.999: # pleine charge : le bras tremble
		p.ra.x += sin(_clock * 40.0) * 0.035
	p.shield = _rest_shield_at(p.la)


## Rotation de l'arme par rapport au bras qui la tient.
static func hand_basis(p: Dictionary, arm: Basis, weapon: String) -> Basis:
	if p.aim != Vector3.ZERO:
		var across := arm.orthonormalized().inverse() * Basis.looking_at(p.aim, Vector3.UP)
		if weapon == "axe":
			across = across * Basis(Vector3.BACK, PI * 0.75) # fer devant et vers le haut
		var free_hand := p.duplicate()
		free_hand.aim = Vector3.ZERO
		return hand_basis(free_hand, arm, weapon).orthonormalized().slerp(
				across.orthonormalized(), p.get("aim_k", 1.0))
	var carried: Dictionary = CARRY.get(weapon, {})
	if carried.has("string"):
		# Arc : du port à la visée (dressé, la corde vers l'archer).
		var upright := Basis(Vector3.RIGHT, p.get("elevation", 0.0)) \
				* Basis(Vector3.RIGHT, Vector3.BACK, Vector3.DOWN)
		var shot: Basis = arm.orthonormalized().inverse() * upright
		var worn: Basis = shot
		if p.has("carry"):
			var local: Basis = arm.orthonormalized().inverse() * (p.carry as Basis)
			worn = Basis(Vector3.RIGHT, p.hand).slerp(local, clampf(p.free, 0.0, 1.0))
		return worn.slerp(shot, p.aimed)
	var free: float = p.free * (1.0 - p.aimed)
	var roll: float = carried.get("roll", 0.0) * free
	return Basis(Vector3.UP, -float(carried.get("yaw", 0.0)) * free) \
			* Basis(Vector3.RIGHT, p.hand) * Basis(Vector3.BACK, roll)


## Orientation du poing fermé autour de la poignée de cette arme.
static func fist_basis(weapon: String) -> Basis:
	return Basis.from_euler(CARRY.get(weapon, {}).get("fist", Vector3.ZERO))
