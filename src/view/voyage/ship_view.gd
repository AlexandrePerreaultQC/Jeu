extends Node3D
## Le grand navire de la salle d'attente (modèle : tools/blender/navire.py) : il tangue, son sillage
## s'ouvre, sa flamme bat et ses fanaux éclairent le pont. Ce qui est ajouté à « deck » le suit.

const Body := preload("res://src/view/body_parts.gd")
const BoatView := preload("res://src/view/boat_view.gd")
const Settings := preload("res://src/view/voyage/voyage_settings.gd")

var deck := Node3D.new() ## la coque, qui tangue

var _flag := Node3D.new()
var _wake := MeshInstance3D.new()
var _clock := 0.0


## lights : allumer les fanaux (pas en affichage léger).
func _init(lights := true) -> void:
	add_child(deck)
	var paint := Body.own_paint(Settings.COLORS, "navire")
	for piece in Settings.PIECES:
		_piece(piece, paint, deck)
	_flag.position = Settings.FLAG.at
	deck.add_child(_flag)
	_piece(Settings.FLAG.piece, paint, _flag)
	_wake.mesh = BoatView.wake_mesh(Settings.WAKE)
	_wake.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_wake)
	if not lights:
		return
	for lantern in Settings.LANTERNS:
		var light := OmniLight3D.new()
		light.position = lantern[0]
		light.omni_range = lantern[1]
		light.light_energy = lantern[2]
		light.light_color = Settings.LANTERN_COLOR
		light.light_specular = 0.0
		deck.add_child(light)


func _piece(piece: String, paint: Material, parent: Node3D) -> void:
	var node := MeshInstance3D.new()
	node.mesh = Body.piece(piece)
	node.material_override = paint
	parent.add_child(node)


## way : part de son allure, pour le sillage ; 0 : à l'arrêt.
func advance(delta: float, way := 1.0) -> void:
	_clock += delta
	_wake.visible = way > 0.02
	_wake.transparency = 1.0 - way
	deck.position.y = _swell(Settings.HEAVE)
	deck.rotation = Vector3(_swell(Settings.PITCH), 0.0, _swell(Settings.ROLL))
	_flag.rotation.y = float(Settings.FLAG.cap) + sin(_clock * TAU * float(Settings.FLAG.speed)) * float(Settings.FLAG.swing)


func _swell(wave: Array) -> float:
	return sin(_clock * TAU * float(wave[1])) * float(wave[0])
