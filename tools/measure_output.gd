extends SceneTree
## Mesure ce qui sort du bus Master : un même son à moi, à 1 m et à 5 m, puis une mêlée de
## douze sons à la fois, volumes au maximum.
## godot --headless --path . -s tools/measure_output.gd

const Library := preload("res://src/audio/sound_library.gd")
const SoundPlayer := preload("res://src/audio/sound_player.gd")
const Settings := preload("res://src/audio/sound_settings.gd")
const OutputMeter := preload("res://tools/output_meter.gd")

const MELEE: Array[String] = ["hit_heavy", "hit_blade", "block", "parry", "guard_break", "death",
		"bear_cry", "wolf_cry", "alarm", "headshot", "gates", "hurt"]


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	Settings.apply({"master": 1.0, "effects": 1.0, "ambience": 1.0, "muted": false})
	var library := Library.new()
	library.build()
	var meter := OutputMeter.new()
	meter.open(self)
	var sounds := SoundPlayer.new()
	root.add_child(sounds)
	sounds.setup(library)
	await process_frame
	for name: String in ["step_stone", "step_grass", "hit_blade"]:
		var mine := await meter.peak(sounds, func() -> void: sounds.play_own(name))
		var near := await meter.peak(sounds, func() -> void: sounds.play(name, Vector3(0, 0, -1)))
		var far := await meter.peak(sounds, func() -> void: sounds.play(name, Vector3(0, 0, -5)))
		print("%s : à moi %.1f dB, à 1 m %.1f dB, à 5 m %.1f dB" % [name, mine, near, far])
	var mixed := await meter.peak(sounds, func() -> void:
		for k in MELEE.size():
			if k % 2 == 0:
				sounds.play_own(MELEE[k])
			else:
				sounds.play(MELEE[k], Vector3(0, 0, -1)))
	var placed := await meter.peak(sounds, func() -> void:
		for name: String in MELEE:
			sounds.play(name, Vector3(0, 0, -1)))
	print("mêlée de 12 sons : crête %.2f dB (moitié à moi), %.2f dB (tous à 1 m)" % [mixed, placed])
	quit()
