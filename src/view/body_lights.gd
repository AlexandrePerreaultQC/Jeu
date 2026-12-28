extends RefCounted
## Les lumières que porte un boss (« lights » de boss_view.gd et de dragon_view.gd) : posées sur ses
## pièces, dansantes comme des flammes ou non, plus douces en plein jour pour ne pas laver ses
## couleurs, éteintes au loin et en affichage léger (il brille alors sans éclairer). Apparence seule.
##
## Une lumière : at (dans le repère de sa pièce), color, energy, range (m), et flicker si elle danse.

const DAY := 0.3             ## part de leur force en plein jour, dehors
const FLICKER := [[0.14, 11.0, 2.1], [0.08, 27.0, 5.3]] ## une flamme : [ampleur, rad/s, écart d'une lumière à l'autre]

static var night := 1.0      ## de 0 (jour) à 1 (nuit) : ambience.gd ; 1 là où il n'y a pas de ciel
static var allowed := true   ## « carried_lights » de display_settings.gd (ambience.gd)

var _open := false
var _fade := 40.0
var _clock := 0.0
var _lamps: Array = []       ## [lumière, sa force, danse]


## open : le boss vit dehors, le jour les adoucit ; fade : au-delà, elles s'éteignent (m).
func start(open: bool, fade: float) -> void:
	_open = open
	_fade = fade


func add(parent: Node3D, data: Dictionary) -> void:
	var light := OmniLight3D.new()
	light.position = data.at
	light.light_color = data.color
	light.light_energy = data.energy
	light.omni_range = data.range
	light.distance_fade_enabled = true
	light.distance_fade_begin = _fade
	light.distance_fade_length = _fade * 0.25
	parent.add_child(light)
	_lamps.append([light, data.energy, data.get("flicker", false)])


func update(delta: float) -> void:
	_clock += delta
	for lamp: Array in _lamps:
		(lamp[0] as OmniLight3D).visible = allowed
	if not allowed:
		return
	var day := lerpf(DAY, 1.0, night) if _open else 1.0
	for k in _lamps.size():
		var force := float(_lamps[k][1]) * day
		if _lamps[k][2]:
			for wave: Array in FLICKER:
				force *= 1.0 + float(wave[0]) * sin(_clock * float(wave[1]) + k * float(wave[2]))
		(_lamps[k][0] as OmniLight3D).light_energy = force
