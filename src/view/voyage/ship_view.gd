extends Node3D
## Le grand navire de la salle d'attente (modèle 130.2 : tools/concepts/ia/bateaux/navire_du_jeu.py) : il tangue, son
## sillage s'ouvre et sa flamme bat. Le blason d'un joueur se pose sur la voile, la flamme et le banc : wear().
## Ce qui est ajouté à « deck » le suit.

const BoatView := preload("res://src/view/boat_view.gd")
const PropModel := preload("res://src/view/prop_model.gd")
const Settings := preload("res://src/view/voyage/voyage_settings.gd")

var deck := Node3D.new() ## la coque, qui tangue

var _flag := Node3D.new()
var _wake := MeshInstance3D.new()
var _crests: Array[MeshInstance3D] = []
var _clock := 0.0


func _init() -> void:
	add_child(deck)
	for piece in Settings.PIECES:
		PropModel.build(deck, piece)
	_flag.position = Settings.FLAG.at
	deck.add_child(_flag)
	PropModel.build(_flag, Settings.FLAG.piece)
	_wake.mesh = BoatView.wake_mesh(Settings.WAKE)
	_wake.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_wake)


## Aux armes d'un joueur (clé de Cosmetics.CRESTS). « Sans blason », les emblèmes restent unis.
func wear(crest: String) -> void:
	for node in _crests:
		node.queue_free()
	_crests = BoatView.hoist(deck, Settings.CRESTS, crest) + BoatView.hoist(_flag, Settings.FLAG.crest, crest)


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
