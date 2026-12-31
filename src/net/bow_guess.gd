extends RefCounted
## L'arc que je bande, montré sans attendre la réponse du serveur : tension au clic, tir au
## relâchement. Apparence seule : le serveur mesure la charge, tire la flèche et juge le coup ;
## il a le dernier mot ici aussi. Interface : step() à chaque pas, answered() à chaque tir annoncé.

const NetRules := preload("res://src/net/net_rules.gd")
const Rules := preload("res://src/game/rules.gd")

## Secondes de tension à montrer, -1 sinon.
var draw := -1.0

var _held := false      ## attaque tenue au pas d'avant
var _weapon := ""
var _confirmed := false ## le serveur a dit que l'arc est bandé
var _age := 0.0         ## depuis le clic
var _refused := false   ## démenti : plus de supposition jusqu'au prochain clic
var _rest := 0.0        ## délai de l'arme depuis ma dernière tension
var _expected := 0.0    ## > 0 : un tir déjà montré, dont on attend l'annonce

var _shot_at := 0.0     ## heure de partie de mon dernier tir annoncé


## « me » : mon état selon le serveur, à l'heure de partie « time ». Rend la puissance (0 à 1) si la flèche part, -1 sinon.
func step(delta: float, me: Dictionary, held: bool, time: float) -> float:
	_rest = maxf(_rest - delta, 0.0)
	_expected = maxf(_expected - delta, 0.0)
	var pressed := held and not _held
	_held = held
	if pressed:
		_refused = false
	var weapon: String = me.weapons[me.slot]
	var able: bool = me.alive and Rules.can_draw(weapon) and me.arrows > 0 \
			and me.stagger <= 0.0 and me.roll_left <= 0.0 and me.get("cast_left", 0.0) <= 0.0
	if not able or (draw >= 0.0 and weapon != _weapon):
		_refused = _refused or draw >= 0.0
		draw = -1.0
		return -1.0
	# L'annonce d'un tir peut devancer son instantané : bandé avant ce tir ne veut plus rien dire.
	var told: float = me.get("draw", -1.0) if time >= _shot_at else -1.0
	if draw >= 0.0:
		return _hold(delta, told, held)
	if _expected > 0.0:
		return -1.0 # le serveur n'a pas encore appris le relâchement
	if told >= 0.0 and held: # bandé sans que je l'aie prévu
		_start(weapon, told, true)
	elif held and not _refused and _rest <= 0.0 and me.cooldown <= 0.0 and me.recover <= 0.0 \
			and me.windup <= 0.0 and me.stamina >= float(Rules.WEAPONS[weapon].cost):
		_start(weapon, 0.0, false)
	return -1.0


func _start(weapon: String, from: float, confirmed: bool) -> void:
	_weapon = weapon
	draw = from
	_confirmed = confirmed
	_age = 0.0
	_rest = maxf(float(Rules.WEAPONS[weapon].cooldown) - from, 0.0)


func _hold(delta: float, told: float, held: bool) -> float:
	_age += delta
	if told >= 0.0:
		_confirmed = true
	elif _confirmed or _age > NetRules.GUESS_SECONDS: # abaissé, ou jamais bandé
		draw = -1.0
		_refused = true
		return -1.0
	if held:
		draw += delta
		return -1.0
	var power := Rules.draw_power(draw)
	draw = -1.0
	_expected = NetRules.GUESS_SECONDS
	return power


## Le serveur annonce mon tir, parti à l'heure « at ». Vrai s'il est déjà montré ; « last » : plus rien ne suit.
func answered(last: bool, at := 0.0) -> bool:
	_shot_at = maxf(_shot_at, at)
	var known := _expected > 0.0
	if last:
		_expected = 0.0
	return known
