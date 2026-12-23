extends RefCounted
## Ce qui sort vraiment du bus Master, mesuré avec le pilote audio (muet compris). Sert à
## tools/measure_output.gd et à tests/sound_test.gd.

const SoundPlayer := preload("res://src/audio/sound_player.gd")

var capture := AudioEffectCapture.new()

var _tree: SceneTree
var _nodes: Array[Node] = []


## Branche la capture après le limiteur et pose la caméra et les oreilles à l'origine :
## sans caméra, le moteur ne calcule aucun son placé.
func open(tree: SceneTree) -> void:
	_tree = tree
	tree.root.audio_listener_enable_3d = true
	capture.buffer_length = 4.0
	AudioServer.add_bus_effect(0, capture)
	for node: Node3D in [Camera3D.new(), AudioListener3D.new()]:
		tree.root.add_child(node)
		_nodes.append(node)
	(_nodes[1] as AudioListener3D).make_current()


func close() -> void:
	AudioServer.remove_bus_effect(0, AudioServer.get_bus_effect_count(0) - 1)
	for node in _nodes:
		node.free()


## Crête, en dB, de ce que « start » fait jouer ; toujours la même variante et la même hauteur.
func peak(sounds: SoundPlayer, start: Callable) -> float:
	sounds.stop_all()
	await _tree.create_timer(0.3).timeout
	capture.clear_buffer()
	sounds.reseed(1)
	start.call()
	var top := 0.0
	var from := Time.get_ticks_msec()
	while Time.get_ticks_msec() - from < 800:
		await _tree.process_frame
		for f in capture.get_buffer(capture.get_frames_available()):
			top = maxf(top, maxf(absf(f.x), absf(f.y)))
	return linear_to_db(maxf(top, 0.000001))
