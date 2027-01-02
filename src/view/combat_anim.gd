extends RefCounted
## Combat d'une silhouette, commun au joueur et aux autres : quel geste est en cours, et ce
## qu'il change à la pose du corps (body_pose.gd) déjà remplie par la marche (body_motion.gd).
## Aucun nœud : FighterView et MatchView appellent advance(), puis apply(). Les gestes et la
## tenue de chaque arme sont dans gestures.gd ; les durées viennent de Rules : la pose
## d'impact tombe à la fin de l'élan.

const Body := preload("res://src/view/body_parts.gd")
const BodyPose := preload("res://src/view/body_pose.gd")
const BodyMotion := preload("res://src/view/body_motion.gd")
const BodyRig := preload("res://src/view/body_rig.gd")
const Gestures := preload("res://src/view/gestures.gd")
const PowerGestures := preload("res://src/view/powers/power_gestures.gd")
const Rules := preload("res://src/game/rules.gd")

const RAISE: float = Rules.CHARGE.raise ## part de l'élan passée à armer, le reste à frapper
const FADE := 0.1           ## fondu quand une pose est interrompue
const FOLLOW := 0.1         ## après l'impact, le geste finit de l'autre côté (s)
const RETURN := 0.3         ## part du retour en garde faite avant la fin de la reprise
const SETTLE := 0.32        ## puis l'arme revient sans hâte (s)
const COMBO := 1.4          ## un coup parti dans ce délai (s) enchaîne sur l'autre geste
const ALERT := 4.0          ## il reste en garde après un coup donné ou reçu (s)
const TRAIL_FRAMES := 6     ## images de la traînée pendant la frappe
const TRAIL_TAIL := 2       ## images où elle finit le geste après l'impact
const WIND_EXTRA := 0.14    ## pleine charge : l'arme recule d'autant au-delà de la pose armée
## Vitesse relative du corps et du bras pendant la frappe : les hanches et le buste partent
## d'abord, l'arme les rattrape à l'impact.
const LEAD := {"body": 0.8, "arm": 1.55}
## Appuis d'un coup donné à l'arrêt : [pied gauche, pied droit], armé puis à l'impact.
const FOOTWORK := {"armed": [Vector3(-0.15, 0, -0.20), Vector3(0.19, 0, 0.24)],
		"hit": [Vector3(-0.16, 0, -0.36), Vector3(0.17, 0, 0.30)], "drop": -0.09, "heel": -0.75, "lift": 0.09}
## La touche se joue plus loin que le bras ne porte : le coup s'accompagne d'un pas vers la
## cible et le corps pivote pour que la pointe y arrive. Apparence seule, la portée est dans
## Rules. « body » : de l'axe de la cible à sa surface, lame un peu enfoncée.
const CONTACT := {"body": 0.12, "step_max": 1.1, "turn_max": 0.4, "half_width": 0.45}
const RECOIL_SECONDS := 0.24
const BALL := Vector3(0, 0.88, -0.22) ## milieu du corps en boule : il tourne autour
const ROLL_DROP := 0.27     ## en boule, le corps roule d'autant plus bas
## Bouclier : sur l'avant-bras gauche, tourné vers « rest » ou, en garde, vers « guard ».
const SHIELD := {"rest": Vector3(-0.86, 0.05, -0.50), "guard": Vector3(0.06, 0.05, -1.0),
		"along": 0.17, "off": 0.095, "hand": Vector3(-0.27, 1.05, -0.30), "guard_hand": Vector3(0.14, 1.20, -0.40)}
const STANDING := Basis(Vector3.RIGHT, Vector3.BACK, Vector3.DOWN) ## maille des arcs, dressée

var equipped := ""          ## arme de l'ensemble en main ("fists" si la case est vide)
var shown := "fists"        ## arme dessinée en ce moment
var shield := 0
var guard := false
var stagger := false
var back_z := 0.42          ## profondeur du bouclier porté au dos
var guard_x := -0.17        ## décalage du bouclier en garde (le joueur est vu de dos)

var aiming := false         ## arc ou arbalète épaulés
var elevation := 0.0        ## hauteur de la visée, en radians
var draw := -1.0             ## puissance de l'arc bandé (0 à 1), -1 sinon
var charge := -1.0           ## secondes de charge d'un coup de mêlée, -1 sinon
var _charge_k := 0.0         ## puissance montrée, gardée pendant la frappe
var _last := BodyPose.new()  ## dernière pose rendue
var _has_last := false
var _from := BodyPose.new()  ## pose d'où part le fondu
var _fade := 0.0
var _fade_length := FADE
var stowed := ""             ## arme de l'ensemble rangé, portée au dos
var playing := false         ## il joue de l'instrument qu'il tient
var put_away := false        ## assis sur une charrette : arme rangée, les bras restent à leur posture
var powers := PowerGestures.new() ## Dash, incantation, prière
var _aim_k := 0.0
var _draw_k := 0.0           ## corde montrée : elle revient d'un coup, l'archer se détend après
var attack := -1.0          ## secondes depuis le départ du coup, -1 sinon
var attack_weapon := "fists"
var variant := 0             ## lequel des gestes de STRIKES
var _riding := false         ## en selle, à la dernière pose : certaines armes ont d'autres gestes
var step := 0.0              ## pas de plus vers la cible à l'impact (m), voir close_in
var bend := 0.0              ## et pivot (rad) pour amener la pointe dessus
var advanced := 0.0          ## part du pas faite dans la dernière pose rendue
var arm := 1.0               ## longueur de ses bras, 1 : ceux d'un humain (un gobelin tend l'arc plus loin)
var slow_windup := 0.0      ## élan propre à ce porteur (le seigneur), 0 : celui de l'arme
var _since := 99.0           ## secondes depuis la fin du dernier coup
var _alert := 0.0
var _swap := -1.0
var _old := "fists"
var _guard_k := 0.0
var _stagger_k := 0.0
var _clock := 0.0
var _recoil := -1.0
var _kick_tilt := Vector3.ZERO
var _kick_offset := Vector3.ZERO
var _roll := -1.0
var _roll_dir := Vector3.FORWARD ## dans le monde
var _nock := Transform3D.IDENTITY
var _shield_guard := 0.0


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
func _blend(seconds := FADE) -> void:
	_fade = 0.0
	if _has_last:
		_from.copy(_last)
		_fade = seconds
		_fade_length = seconds


## Coup chargé abandonné.
func cancel() -> void:
	_blend(FADE * 2.0)
	attack = -1.0
	charge = -1.0
	_charge_k = 0.0


func play_attack(weapon: String) -> void:
	_blend()
	var moves: Array = Gestures.STRIKES.get(style(weapon, _riding), [{}])
	variant = (variant + 1) % moves.size() if weapon == attack_weapon and _since < COMBO else 0
	_charge_k = 0.0
	step = 0.0
	bend = 0.0
	attack = 0.0
	attack_weapon = weapon
	shown = weapon
	_swap = -1.0
	_alert = ALERT


## Le coup qui part vise un corps dont l'axe est à « gap » mètres, droit devant.
func close_in(gap: float, weapon_length: float) -> void:
	var tip := strike_point(attack_weapon, weapon_length, variant)
	step = clampf(gap - float(CONTACT.body) + tip.z, 0.0, float(CONTACT.step_max))
	bend = clampf(atan2(tip.x, maxf(step - tip.z, 0.5)), -float(CONTACT.turn_max),
			float(CONTACT.turn_max))


## Où la pointe va le plus loin devant le corps pendant la frappe (repère du modèle, -Z
## devant, sans pas de plus) : une taille passe devant puis finit sur le côté.
static func strike_point(weapon: String, length: float, turn_of := 0) -> Vector3:
	var best := Vector3.ZERO
	for frame in TRAIL_FRAMES:
		for pair: Array in trail_points(weapon, length, frame, turn_of):
			var at: Vector3 = pair[0]
			if absf(at.x) <= float(CONTACT.half_width) and at.z < best.z:
				best = at
	return best


## Élan du coup en cours.
func windup() -> float:
	return slow_windup if slow_windup > 0.0 else float(Rules.WEAPONS[attack_weapon].windup)


func play_block() -> void:
	_recoil = 0.0
	_alert = ALERT


## Recul d'un coup reçu à cet instant (HitFeel.recoil) : le buste plie, les pieds restent.
func kick(tilt: Vector3, offset: Vector3) -> void:
	_kick_tilt = tilt
	_kick_offset = offset
	_alert = ALERT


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
	powers.stop()
	charge = -1.0
	_fade = 0.0
	_has_last = false
	attack = -1.0
	_recoil = -1.0
	_roll = -1.0
	_swap = -1.0
	_guard_k = 0.0
	_stagger_k = 0.0
	_aim_k = 0.0
	_alert = 0.0
	advanced = 0.0


func advance(delta: float) -> void:
	_clock += delta
	_since += delta
	_alert = maxf(_alert - delta, 0.0)
	var shoots := is_ranged(shown)
	_aim_k = move_toward(_aim_k, 1.0 if (aiming or draw >= 0.0 or (shoots and attack >= 0.0)) and not stagger else 0.0,
			delta / (0.14 if not shoots or attack < 0.0 else 0.05))
	_draw_k = maxf(draw, 0.0) if draw >= 0.0 else move_toward(_draw_k, 0.0, delta / 0.25)
	_guard_k = move_toward(_guard_k, 1.0 if guard and not stagger else 0.0, delta / 0.1)
	_stagger_k = move_toward(_stagger_k, 1.0 if stagger else 0.0, delta / 0.12)
	_fade = maxf(_fade - delta, 0.0)
	powers.advance(delta, stagger)
	if stagger:
		if attack >= 0.0:
			_blend()
		attack = -1.0 # un vacillement annule le coup
		charge = -1.0
		_alert = ALERT
	if charge >= 0.0 and _roll < 0.0 and equipped != "":
		if attack < 0.0: # il chargeait déjà quand on l'a aperçu
			attack = windup() * RAISE
			attack_weapon = equipped
			variant = 0
			step = 0.0
			bend = 0.0
		_charge_k = move_toward(_charge_k, Rules.charge_power(charge), delta * 2.0)
	if attack >= 0.0:
		attack += delta
		if charge >= 0.0: # arme levée tant qu'il tient
			attack = minf(attack, windup() * RAISE)
		if attack >= windup() + Rules.RECOVERY:
			attack = -1.0
			_since = 0.0
			_blend(SETTLE)
	if _recoil >= 0.0:
		_recoil += delta
		if _recoil >= RECOIL_SECONDS:
			_recoil = -1.0
	if _roll >= 0.0:
		_roll += delta
		if _roll >= Rules.ROLL_SECONDS:
			_blend(FADE * 1.5)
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


## En garde, il se tient prêt : à dire à la marche (BodyMotion.want_ready).
## Assis sur une charrette (« sit », body_motion.gd SEATS), on range son arme tant qu'on ne s'en sert pas.
func rest_seated(sit: String) -> void:
	put_away = sit != "" and not on_guard() and draw < 0.0 and charge < 0.0 and not aiming


func on_guard() -> bool:
	return guard or attack >= 0.0 or _alert > 0.0


# --- Frappe ------------------------------------------------------------------

static func is_ranged(weapon: String) -> bool:
	return float(Rules.WEAPONS.get(weapon, {}).get("speed", 0.0)) > 0.0


## Le geste d'une arme : le sien, celui que nomme sa tenue, ou celui des règles ; en selle,
## celui que nomme « ride », s'il y en a un.
static func style(weapon: String, riding := false) -> String:
	if riding and Gestures.CARRY.get(weapon, {}).has("ride"):
		return Gestures.CARRY[weapon].ride.strike
	if Gestures.STRIKES.has(weapon):
		return weapon
	return Gestures.CARRY.get(weapon, {}).get("strike", Rules.WEAPONS.get(weapon, {}).get("strike", "slash"))


static func move_of(weapon: String, turn_of := 0, riding := false) -> Dictionary:
	var moves: Array = Gestures.STRIKES[style(weapon, riding)]
	var move: Dictionary = moves[turn_of % moves.size()]
	if riding and Gestures.CARRY.get(weapon, {}).has("ride"):
		return move # « hold » règle les deux mains à pied
	var hold: Dictionary = Gestures.CARRY.get(weapon, {}).get("hold", {})
	return move if hold.is_empty() else move.merged(hold, true)


## Le geste à l'instant « u » : 0 armé, 1 impact, 2 fin du geste. Rend une clé de STRIKES,
## puis la part du chemin faite par le bras et la place de la main sur le manche.
## « wind » : charge qui recule encore la pose armée.
static func strike_at(move: Dictionary, u: float, wind := 0.0) -> Array:
	var hit: Array = move.hit
	var out := []
	if u >= 1.0:
		var late := sin(minf(u - 1.0, 1.0) * PI * 0.5)
		for k in hit.size():
			out.append(lerp(hit[k], move.follow[k], late))
		out.append(1.0)
		out.append(_slide_at(move, 1.0))
		return out
	var arm := pow(maxf(u, 0.0), float(LEAD.arm))
	var body := pow(maxf(u, 0.0), float(LEAD.body))
	for k in hit.size():
		var a: Variant = move.armed[k]
		if wind > 0.0:
			a = a + (a - hit[k]) * wind
		# Courbe qui passe par la clé du milieu : la pointe décrit un arc, sans cassure.
		var s := arm if k < 2 else body
		var pull: Variant = move.mid[k] * 2.0 - (a + hit[k]) * 0.5
		out.append(a * (1.0 - s) * (1.0 - s) + pull * 2.0 * s * (1.0 - s) + hit[k] * s * s)
	out.append(arm)
	out.append(_slide_at(move, arm))
	return out


## Où la main droite tient le manche pendant le coup (voir « slide » dans CARRY).
static func _slide_at(move: Dictionary, arm: float) -> float:
	var slide: Array = move.get("slide", [0.0, 0.0])
	return lerpf(slide[0], slide[1], arm)


## La pointe d'une arme longue de « length », dans le repère du modèle ; « inner » : un point
## plus près de la main (part de la longueur) ; « riding » : en selle, le bassin ne s'avance pas
## et une seule main tient l'arme, là où elle se porte.
static func _tip(move: Dictionary, now: Array, length: float, inner := 1.0, riding := false) -> Vector3:
	var hand: Vector3 = now[0] if move.get("fist", 1) == 1 else now[5]
	var hips := Vector3(0, float(BodyMotion.SADDLE.seat), 0) if riding \
			else Vector3(0, float(FOOTWORK.drop) * float(now[6]), -float(now[4]))
	var slide: float = 0.0 if riding and move.has("grip") else now[7]
	return BodyRig.trunk(hips, now[2]) * (hand + (now[1] as Vector3).normalized() * (length - slide) * inner)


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


## Où poser la traînée dans le repère du combattant : elle suit son pas ; en selle, il n'en fait pas.
func trail_place(saddle: float) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, bend), Vector3.UP * saddle if saddle > 0.0 else Vector3.FORWARD * advanced)


## Points de la traînée d'une arme longue de « length » pour une image : paires
## [pointe, bord intérieur], suivant le même mouvement que le bras.
static func trail_points(weapon: String, length: float, frame: int, turn_of := 0, riding := false) -> Array:
	var move := move_of(weapon, turn_of, riding)
	var head := 1.0 if frame == TRAIL_FRAMES - 1 else (frame + 0.3) / TRAIL_FRAMES # jamais devant la pointe
	var tail := maxf(head - 0.6, 0.0)
	if frame >= TRAIL_FRAMES:
		var late := float(frame - TRAIL_FRAMES + 1) / TRAIL_TAIL
		head = 1.0 + late
		tail = 0.5 + late
	var out := []
	for n in 13:
		var k := n / 12.0
		var now := strike_at(move, lerpf(tail, head, k))
		var tip := _tip(move, now, length, 1.0, riding)
		if move.get("flat", false):
			var half := Vector3.UP * (0.01 + 0.035 * k)
			out.append([tip + half, tip - half])
		else: # une faux fine derrière, large contre la lame
			out.append([tip, _tip(move, now, length, lerpf(0.97, 0.5, k), riding)])
	return out


# --- Pose --------------------------------------------------------------------

## Pose le combat par-dessus la marche. « p » vient d'être remplie par motion.fill().
func apply(p: BodyPose, motion: BodyMotion) -> void:
	advanced = 0.0
	_shield_guard = 0.0
	_riding = motion.mounted
	if put_away:
		return
	var held: Dictionary = Gestures.CARRY.get(shown, {})
	_carry(p, motion, held)
	if _roll >= 0.0:
		_roll_pose(p)
		_finish(p)
		return
	if playing_now():
		_play(p)
		_finish(p)
		motion.stand(p)
		return
	if _swap >= 0.0 and attack < 0.0:
		_reach_back(p)
	if _on_arm() and shield > 0:
		p.hands[0] = p.hands[0].lerp(SHIELD.hand, 0.75)
	if _guard_k > 0.0 and attack < 0.0:
		_guard(p, held)
	if _aim_k > 0.0 and is_ranged(shown):
		_aim(p)
	elif attack >= 0.0:
		_strike(p, motion)
	powers.apply(p, shown)
	if _recoil >= 0.0:
		var s := sin(sqrt(_recoil / RECOIL_SECONDS) * PI)
		p.chest.x += 0.14 * s
		p.head.x -= 0.06 * s
		p.hips_at.z += 0.05 * s
		p.hands[0] += Vector3(0, -0.02, 0.12) * s
		p.hands[1] += Vector3(0, 0.03, 0.12) * s
	if _kick_tilt != Vector3.ZERO or _kick_offset != Vector3.ZERO:
		p.chest += _kick_tilt * 1.25
		p.hips += _kick_tilt * 0.35
		p.head -= _kick_tilt * 0.7 # la tête reste en arrière du choc
		p.hips_at += _kick_offset
	if _stagger_k > 0.0:
		_daze(p)
	_finish(p)
	motion.stand(p)


func _finish(p: BodyPose) -> void:
	_kick_tilt = Vector3.ZERO
	_kick_offset = Vector3.ZERO
	p.held = shown
	if _fade > 0.0:
		p.toward(_from, smoothstep(0.0, 1.0, _fade / _fade_length))
	if p.grip_k > 0.0: # en plein fondu, les deux mains restent sur le vrai manche
		p.fist_axis = p.fist_axis.lerp(_haft(p.weapon, Gestures.CARRY.get(shown, {})), p.grip_k)
	_last.copy(p)
	_has_last = true


## L'arme dans la main : repos, course ou garde, et ce que le balancement du bras y ajoute.
func _carry(p: BodyPose, motion: BodyMotion, held: Dictionary) -> void:
	if held.is_empty(): # poings nus
		p.weapon = Basis.IDENTITY
		p.fist_axis = _free_axis(p.hands[1])
		if motion.ready > 0.0:
			var up := motion.ready * (1.0 - 0.5 * motion.run)
			p.hands[1] = p.hands[1].lerp(Gestures.FISTS_READY[0], up)
			p.hands[0] = p.hands[0].lerp(Gestures.FISTS_READY[1], up)
			p.fist_axis = _free_axis(p.hands[1])
		return
	var pace := 1.0 if motion.mounted else smoothstep(0.12, 0.55, motion.run)
	var ready := 0.0 if motion.mounted else motion.ready * (1.0 - 0.45 * pace)
	var hand: Vector3 = (held.rest[0] as Vector3).lerp(held.run[0], pace).lerp(held.ready[0], ready)
	var dir: Vector3 = (held.rest[1] as Vector3).slerp(held.run[1], pace).slerp(held.ready[1], ready)
	var low: Array = held.get("crouch", [])
	var bent := 0.0 if low.is_empty() else motion.crouch * (1.0 - ready)
	if bent > 0.0:
		hand = hand.lerp(low[0], bent)
		dir = dir.slerp(low[1], bent)
	hand += (p.hands[1] - (BodyMotion.HAND.rest as Vector3)) * float(held.swing) * (1.0 - ready)
	hand.y += float(BodyMotion.WADE.carry) * motion.wade
	var saddle: Dictionary = held.get("ride", {}) if motion.mounted else {}
	if not saddle.is_empty():
		hand = saddle.rest[0]
		dir = (saddle.rest[1] as Vector3).normalized()
	elif motion.mounted: # par-dessus l'encolure
		hand += Vector3(0.08, 0.14, 0)
	p.hands[1] = hand
	p.weapon = weapon_basis(dir, _lead(hand), held, _up(held, motion, ready))
	p.fist_axis = _haft(p.weapon, held)
	if held.has("slide"):
		p.slide = lerpf(lerpf(held.slide[0], held.slide[1], pace), held.slide[2], ready)
		if bent > 0.0:
			p.slide = lerpf(p.slide, low[2], bent)
	if not saddle.is_empty():
		p.slide = saddle.slide
	p.chest.y += float(held.get("side", 0.0)) * ready * (1.0 - pace) * (1.0 - _guard_k)
	if held.has("grip"):
		p.grip = held.grip
		p.grip_k = _hold(held, ready, motion)


## De combien la main gauche tient l'arme, 0 si elle porte le bouclier ou les rênes.
func _hold(held: Dictionary, ready: float, motion: BodyMotion) -> float:
	if motion.mounted or (_on_arm() and shield > 0):
		return 0.0
	return 1.0 if held.grip_when == "always" else smoothstep(0.4, 1.0, ready)


func _up(held: Dictionary, motion: BodyMotion, ready := 0.0) -> Vector3:
	if not held.has("up"):
		return Vector3.ZERO
	if motion.mounted:
		return held.get("ride_up", held.up)
	var up: Vector3 = (held.up as Vector3).lerp(held.get("crouch_up", held.up), motion.crouch)
	return up.lerp(held.get("ready_up", up), ready).normalized()


## Du coude à la main, à peu près : le côté du fil quand rien d'autre ne le dit.
static func _lead(hand: Vector3) -> Vector3:
	var middle := (hand + Body.SHOULDER) * 0.5
	return hand - middle - BodyMotion.ELBOW_BACK * 0.12


## Un poing sans arme : son axe en travers de l'avant-bras.
static func _free_axis(hand: Vector3) -> Vector3:
	var fore := _lead(hand).normalized()
	return (Vector3(-0.25, 0.3, -1.0) - fore * Vector3(-0.25, 0.3, -1.0).dot(fore)).normalized()


## Orientation d'une maille d'arme : pointe vers « dir », fil vers « lead » ; avec « up »,
## l'arme est dressée (arc, arbalète).
static func weapon_basis(dir: Vector3, lead: Vector3, held: Dictionary, up := Vector3.ZERO) -> Basis:
	var d := dir.normalized()
	if up != Vector3.ZERO:
		return Basis.looking_at(d, up) * STANDING
	var x := lead - d * lead.dot(d)
	if x.length_squared() < 0.0001:
		x = Vector3.UP - d * d.y
	x = x.normalized()
	var basis := Basis(x, x.cross(d), -d)
	return basis if held.get("edge", Vector3.RIGHT) == Vector3.RIGHT else basis * Basis(Vector3.BACK, PI * 0.5)


## Le manche que serre la main : la poignée d'un arc est en travers de son tir.
static func _haft(weapon: Basis, held: Dictionary) -> Vector3:
	return weapon * Vector3.DOWN if held.get("along", false) else -weapon.z


## Change d'arme : la main passe derrière l'épaule, où l'autre l'attend.
func _reach_back(p: BodyPose) -> void:
	var k := smoothstep(0.0, 1.0, 1.0 - absf(_swap / Rules.SWAP_SECONDS * 2.0 - 1.0))
	p.hands[1] = p.hands[1].lerp(Vector3(0.34, 1.50, 0.16), k)
	p.poles[1] = p.poles[1].lerp(Vector3(1.0, 0.5, -0.4), k)
	p.weapon = p.weapon.slerp(weapon_basis(Vector3(-0.25, -0.75, 0.6), Vector3.BACK, {}), k)
	p.fist_axis = p.fist_axis.lerp(-p.weapon.z, k)
	p.grip_k *= 1.0 - k
	p.chest += Vector3(0.05, -0.28, 0.0) * k


func _guard(p: BodyPose, held: Dictionary) -> void:
	var k := smoothstep(0.0, 1.0, _guard_k)
	p.chest.x -= 0.07 * k
	if _on_arm() and shield > 0:
		_shield_guard = k
		p.hands[0] = p.hands[0].lerp((SHIELD.guard_hand as Vector3) + Vector3(guard_x, 0, 0), k)
		p.poles[0] = p.poles[0].lerp(Vector3(-1.0, -0.7, 0.3), k)
		p.chest.y -= 0.22 * k
		return
	if not held.has("guard"): # poings : les avant-bras devant le visage
		p.hands[1] = p.hands[1].lerp(Vector3(0.09, 1.44, -0.33), k)
		p.hands[0] = p.hands[0].lerp(Vector3(-0.09, 1.42, -0.36), k)
		return
	var parry: Array = held.guard
	p.hands[1] = p.hands[1].lerp(parry[0], k)
	p.weapon = p.weapon.slerp(weapon_basis(parry[1], Vector3(0, 0.3, -1.0), held), k)
	p.fist_axis = p.fist_axis.lerp(-p.weapon.z, k)
	p.slide *= 1.0 - k
	if parry[2] != 0.0:
		p.grip = lerpf(p.grip, parry[2], k)
		p.grip_k = maxf(p.grip_k, k)
	else:
		p.hands[0] = p.hands[0].lerp(Vector3(-0.17, 1.16, -0.34), k)


func _strike(p: BodyPose, motion: BodyMotion) -> void:
	var wind := windup()
	var move := move_of(attack_weapon, variant, motion.mounted)
	var held: Dictionary = Gestures.CARRY.get(attack_weapon, {})
	var u := (attack / wind - RAISE) / (1.0 - RAISE) if attack < wind else 1.0 + (attack - wind) / FOLLOW
	var now := strike_at(move, clampf(u, 0.0, 2.0), WIND_EXTRA * _charge_k)
	# De la pose de départ au geste, puis un début de retour avant le fondu.
	var k := 1.0
	if u < 0.0:
		k = sin(clampf(attack / (wind * RAISE), 0.0, 1.0) * PI * 0.5)
	elif u > 2.0:
		k = 1.0 - RETURN * smoothstep(0.0, 1.0, (attack - wind - FOLLOW) / (Rules.RECOVERY - FOLLOW))
	var hand: Vector3 = now[0]
	p.hands[1] = p.hands[1].lerp(hand, k)
	p.poles[1] = p.poles[1].lerp(Vector3(0.9, -0.55, 0.6), k)
	var two: bool = move.has("grip") and held.has("grip") and not (_on_arm() and shield > 0) and not motion.mounted
	if two:
		p.grip = lerpf(p.grip, lerpf(move.grip[0], move.grip[1], now[6]), k)
		p.grip_k = lerpf(p.grip_k, 1.0, minf(k * 1.6, 1.0))
	else:
		p.grip_k *= 1.0 - k
	if not (_on_arm() and shield > 0) and not motion.mounted:
		p.hands[0] = p.hands[0].lerp(now[5], k)
	if not held.is_empty():
		var lead := _lead(hand)
		if not move.get("flat", false): # le fil regarde où va la pointe
			var before := strike_at(move, clampf(u - 0.06, 0.0, 1.94))
			var after := strike_at(move, clampf(u + 0.06, 0.06, 2.0))
			lead = BodyRig.turn(now[2]).transposed() * (_tip(move, after, 0.8) - _tip(move, before, 0.8)).normalized()
		p.weapon = p.weapon.slerp(weapon_basis(now[1], lead, held), k)
		p.fist_axis = -p.weapon.z
		p.slide = lerpf(p.slide, float(now[7]) if two or not held.has("grip") else 0.0, k)
	else:
		p.fist_axis = _free_axis(p.hands[1])
	# Le pas part avec la frappe, atteint la cible à l'impact et revient avec le bras.
	var reach := smoothstep(wind * RAISE, wind, attack) if attack < wind \
			else 1.0 - smoothstep(0.0, 1.0, (attack - wind) / Rules.RECOVERY)
	advanced = step * reach
	var trunk: Vector3 = now[2]
	trunk.y += bend * reach
	var afoot := 1.0 - minf(motion.gait / 2.5, 1.0) # en marchant, les jambes continuent
	p.chest = p.chest.lerp(trunk, k)
	p.head = p.head.lerp(Vector3(trunk.x * 0.3, trunk.y * 0.15, trunk.z * 0.4), k)
	if motion.mounted:
		return
	p.hips.y = lerpf(p.hips.y, float(now[3]), k * lerpf(0.5, 1.0, afoot))
	p.hips.x = lerpf(p.hips.x, trunk.x * 0.25, k)
	p.hips_at.z -= float(now[4]) * k
	p.hips_at.y += float(FOOTWORK.drop) * k * maxf(reach, 0.35) * afoot
	for i in 2:
		var foot: Vector3 = (FOOTWORK.armed[i] as Vector3).lerp(FOOTWORK.hit[i], reach)
		# Le pied gauche s'avance avec le pas ; le droit pousse sur sa pointe.
		foot.y += float(FOOTWORK.lift) * sin(PI * reach) if i == 0 else BodyMotion.heel_rise(float(FOOTWORK.heel) * reach)
		var turned := Vector3(float(FOOTWORK.heel) * reach if i == 1 else 0.0, BodyMotion.READY.toes[i] * (1.0 - 0.6 * reach), 0)
		p.feet[i] = p.feet[i].lerp(foot, k * afoot)
		p.foot_turn[i] = p.foot_turn[i].lerp(turned, k * afoot)
	if charge >= 0.0 and _charge_k >= 0.999: # pleine charge : tout le corps se retient
		p.hands[1] += Vector3(sin(_clock * 41.0), sin(_clock * 53.0), 0) * 0.007
		p.hips_at.y -= 0.03


## Épaule et vise : la ligne de l'œil à la cible décide, les mains y viennent.
func _aim(p: BodyPose) -> void:
	var k := smoothstep(0.0, 1.0, _aim_k)
	var how: Dictionary = Gestures.AIM[shown]
	var held: Dictionary = Gestures.CARRY[shown]
	var pulled := _draw_k
	var line := Basis(Vector3.RIGHT, elevation) * Vector3.FORWARD
	var trunk := Vector3(elevation * 0.30 - 0.03, lerpf(how.twist[0], how.twist[1], pulled), 0)
	p.chest = p.chest.lerp(trunk, k)
	p.head = p.head.lerp(Vector3(elevation * 0.8, 0, 0.10 if shown == "crossbow" else -0.08), k)
	p.hips.y = lerpf(p.hips.y, trunk.y * 0.35, k)
	var into := BodyRig.trunk(p.hips_at, p.chest).affine_inverse()
	var eye := (how.eye as Vector3) + p.hips_at
	var hold := eye + line * lerpf(how.hold[0], how.hold[1], pulled) * arm
	if how.has("kick") and attack >= 0.0:
		hold -= line * float(how.kick) * exp(-attack * 16.0)
	var dir := into.basis * line
	p.hands[1] = p.hands[1].lerp(into * hold, k)
	p.poles[1] = p.poles[1].lerp(Vector3(0.7, -0.9, 0.1), k)
	p.weapon = p.weapon.slerp(weapon_basis(dir, dir, held, into.basis * (Basis(Vector3.RIGHT, elevation) * Vector3.UP)), k)
	p.fist_axis = _haft(p.weapon, held)
	if how.has("grip"):
		p.grip = lerpf(p.grip, how.grip, k)
		p.grip_k = maxf(p.grip_k, k)
		return
	# L'autre main à la corde : elle la suit jusqu'à la joue, coude haut.
	var string := hold - line * (float(how.brace) + float(how.pull) * maxf(draw, 0.0))
	var hand := string if draw >= 0.0 else eye - line * 0.06 + Vector3(-0.10, -0.04, 0.06) * _draw_k
	if draw >= 0.0 or attack >= 0.0:
		p.hands[0] = p.hands[0].lerp(into * hand, k)
		p.poles[0] = p.poles[0].lerp(into.basis * (how.elbow as Vector3), k)
	_nock = into * Transform3D(Basis(Vector3.RIGHT, elevation), string + line * float(how.tail))


func _roll_pose(p: BodyPose) -> void:
	var how := Gestures.ROLL
	var t := clampf(_roll / Rules.ROLL_SECONDS, 0.0, 1.0)
	var k := smoothstep(0.0, how.dive, t) * (1.0 - smoothstep(1.0 - float(how.rise), 1.0, t))
	p.chest = p.chest.lerp(how.chest, k)
	p.hips = p.hips.lerp(how.hips, k)
	p.head = p.head.lerp(how.head, k)
	p.hips_at = p.hips_at.lerp(Vector3(0, how.drop, 0), k)
	for i in 2:
		p.feet[i] = p.feet[i].lerp(how.feet[i], k)
		p.foot_turn[i] = p.foot_turn[i].lerp(Vector3(how.toes, 0, 0), k)
		p.hands[i] = p.hands[i].lerp(how.hands[i], k)
	p.grip_k *= 1.0 - k
	p.slide *= 1.0 - k
	if Gestures.CARRY.has(shown): # l'arme à plat sur le côté, loin du sol et des jambes
		p.weapon = p.weapon.slerp(weapon_basis(how.blade, Vector3.UP, {}), k)
		p.fist_axis = p.fist_axis.lerp(-p.weapon.z, k)


func _daze(p: BodyPose) -> void:
	var how := Gestures.DAZE
	var k := smoothstep(0.0, 1.0, _stagger_k)
	var w := sin(_clock * float(how.speed)) * float(how.sway)
	var v := sin(_clock * float(how.speed) * 0.63 + 1.0) * float(how.sway)
	p.chest = p.chest.lerp((how.chest as Vector3) + Vector3(v, w, -w), k)
	p.hips = p.hips.lerp((how.hips as Vector3) + Vector3(0, w * 0.5, w * 0.4), k)
	p.head = p.head.lerp((how.head as Vector3) + Vector3(-v, w, w * 1.5), k)
	p.hips_at = p.hips_at.lerp(Vector3(w * 0.5, how.drop, v * 0.4), k)
	p.grip_k *= 1.0 - k
	p.weapon = p.weapon.slerp(weapon_basis(Vector3(0.35, -0.55, -0.75), Vector3.FORWARD, {}), k * 0.7)
	for i in 2:
		p.hands[i] = p.hands[i].lerp((how.hands[i] as Vector3) + Vector3(w, v, w) * 0.5, k)
		p.feet[i] = p.feet[i].lerp(how.feet[i], k * 0.8)
	p.fist_axis = p.fist_axis.lerp(-p.weapon.z, k)


## Joue-t-il en ce moment (pas en pleine roulade ni vacillement) ?
func playing_now() -> bool:
	return playing and _roll < 0.0 and not stagger and Rules.is_instrument(shown)


## Main gauche au manche du luth, la droite gratte ; le luth lui-même : lute_transform().
func _play(p: BodyPose) -> void:
	var lute := lute_transform()
	p.hands[0] = lute * Vector3(0, -0.03, -0.06 + 0.05 * sin(_clock * 1.7))
	p.hands[1] = lute * Vector3(0.02 + 0.05 * sin(_clock * 9.0), 0.08, -0.60)
	p.poles[1] = Vector3(0.9, -0.2, 0.4)
	p.fist_axis = Vector3(0, 0.2, -1)
	p.chest = Vector3(-0.05, 0.10 + 0.05 * sin(_clock * 2.3), 0.03 * sin(_clock * 4.5))
	p.head = Vector3(-0.12 + 0.04 * sin(_clock * 4.5), 0.18, 0.06)
	p.hips_at.y -= 0.012 * absf(sin(_clock * 4.5))


## Place de l'instrument joué, en travers du ventre, dans le repère du buste : manche vers la
## main gauche, table vers l'avant.
func lute_transform() -> Transform3D:
	var z := Vector3(-0.92, 0.39, 0.0).normalized() # de la caisse vers le chevillier
	var face := Vector3(0, 0, -1)
	var basis := Basis(face.cross(z), face, z)
	return Transform3D(basis, Vector3(0.13, 1.08 + 0.006 * sin(_clock * 9.0), -0.30) - basis * Vector3(0, 0, -0.74))


# --- Bouclier, dos, flèche ---------------------------------------------------

func _on_arm() -> bool:
	var weapon := shown if attack < 0.0 else equipped
	if weapon == "":
		weapon = "fists"
	return Rules.usable_shield(weapon, maxi(shield, 1)) > 0


## Place du bouclier dans le repère du buste, une fois « rig » posé : sanglé à l'avant-bras
## gauche, ou au dos avec une arme à deux mains.
func shield_transform(rig: BodyRig) -> Transform3D:
	if put_away or not _on_arm() or playing_now():
		return _on_back()
	var elbow := rig.arms[0].transform * rig.elbows[0].transform
	var face := (SHIELD.rest as Vector3).lerp(SHIELD.guard, _shield_guard).normalized()
	return Transform3D(Basis.looking_at(face, Vector3.UP),
			elbow * Vector3(0, -float(SHIELD.along), 0) + face * float(SHIELD.off))


## Bouclier au dos : par-dessus l'arme rangée, s'il y en a une.
func _on_back() -> Transform3D:
	var z := back_z + (0.09 if back_weapon() != "" else 0.0)
	return Transform3D(Basis(Vector3.UP, PI), Vector3(0, 1.16, z))


## Arme à dessiner au dos, "" s'il n'y en a pas. Au début d'un échange, l'ancienne
## arme est encore en main : c'est la nouvelle qu'on voit au dos.
func back_weapon() -> String:
	var out := stowed
	if put_away: # celle qu'on tenait passe dans le dos
		out = equipped
	elif _swap >= 0.0 and _swap < Rules.SWAP_SECONDS * 0.5:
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


## Flèche encochée, dans le repère du buste : elle recule avec la corde.
func nock_transform() -> Transform3D:
	return _nock


## De combien la corde est tirée (m), pour le dessin de l'arc.
func string_pull() -> float:
	return float(Gestures.AIM.bow.pull) * maxf(draw, 0.0) if nocked() and shown == "bow" else 0.0


func nocked() -> bool:
	return draw >= 0.0 and Rules.can_draw(shown) and _roll < 0.0 and not stagger


## Rotation d'ensemble d'une roulade, autour des hanches : un tour dans la vraie
## direction. `yaw` est l'orientation du modèle. Rend une transformation identité hors roulade.
func roll_transform(yaw: float) -> Transform3D:
	var facing := Basis(Vector3.UP, yaw)
	if _roll < 0.0:
		return Transform3D(facing, Vector3.ZERO)
	var k := clampf(_roll / Rules.ROLL_SECONDS, 0.0, 1.0)
	var local := facing.inverse() * _roll_dir
	# Il plonge, tourne vite en boule et ralentit en se relevant.
	var turn := facing * Basis(Vector3.UP.cross(local).normalized(), TAU * lerpf(k, smoothstep(0.0, 1.0, k), 0.6))
	return Transform3D(turn, facing * BALL - turn * BALL + Vector3.DOWN * ROLL_DROP * sin(k * PI))
