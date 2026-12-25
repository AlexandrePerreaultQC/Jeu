extends SceneTree
## Écrit ce qu'on entend en flânant trois minutes dans un village. Avec --wav : écrit plutôt
## la voix de quelques répliques variées en WAV, avec ses mesures.
## godot --headless --path . -s tools/export_talk.gd -- --seed=1 --tier=2 --out=captures/paroles.txt
## godot --headless --path . -s tools/export_talk.gd -- --wav=captures/voix

const IslandGenerator := preload("res://src/world/island_generator.gd")
const TalkWalk := preload("res://tools/talk_walk.gd")
const Characters := preload("res://src/dialogue/characters.gd")
const Director := preload("res://src/dialogue/director.gd")
const Voice := preload("res://src/dialogue/voice.gd")
const Catalog := preload("res://src/audio/sound_catalog.gd")
const Synth := preload("res://src/audio/synth.gd")

## [nom du fichier, situation, réplique] pour --wav.
const SAMPLES: Array = [
	["question", "welcome", "Holà ! Vous venez de la côte ?"],
	["cri", "theft", "Au voleur ! Au voleur !"],
	["calme", "idle", "Encore une longue journée aux champs."],
	["hesitation", "welcome", "Bonjour… vous n'auriez pas un croûton ?"],
	["colere", "warn_weapon", "Pointez ça ailleurs, voulez-vous ?"],
	["peur", "fear", "Ne me faites pas de mal, je vous en prie."],
]

const SECONDS := 180.0


func _initialize() -> void:
	var seed_value := 1
	var tiers: Array[int] = [2]
	var out := "captures/paroles.txt"
	var wav := ""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--tier="):
			tiers.assign(Array(arg.get_slice("=", 1).split(",")).map(func(s: String) -> int: return s.to_int()))
		elif arg.begins_with("--out="):
			out = arg.get_slice("=", 1)
		elif arg.begins_with("--wav="):
			wav = arg.get_slice("=", 1)
	if wav != "":
		_export_voices(wav, seed_value)
		quit()
		return
	var data := IslandGenerator.generate(seed_value)
	var lines := PackedStringArray()
	for tier in tiers:
		var walk := TalkWalk.new()
		walk.setup(data, tier)
		lines.append("=== Île %d, village de niveau %d, %d s ===" % [seed_value, tier, int(SECONDS)])
		walk.director.said.connect(func(b: Dictionary) -> void:
			lines.append("%d:%02d  %-12s %-18s [%s] %s" % [int(walk.time) / 60, int(walk.time) % 60,
					b.name, b.trade, b.situation, b.text]))
		while walk.time < SECONDS:
			walk.step()
		lines.append("")
	DirAccess.make_dir_recursive_absolute(out.get_base_dir())
	var file := FileAccess.open(out, FileAccess.WRITE)
	file.store_string("\n".join(lines))
	file.close()
	print("\n".join(lines))
	quit()


## Les syllabes mises bout à bout comme au jeu (hauteur, volume), à plein volume du fichier :
## le volume du catalogue et la distance ne sont pas appliqués.
func _export_voices(out: String, seed_value: int) -> void:
	DirAccess.make_dir_recursive_absolute(out)
	var syllables: Array = []
	for k in int(Catalog.SOUNDS.talk.variants):
		syllables.append(Synth.render(Catalog.recipe("talk", k), "talk", k))
	for k in SAMPLES.size():
		var sample: Array = SAMPLES[k]
		var who := Characters.of(seed_value, 1001 + k)
		var voice := Voice.of(who, sample[2], sample[1], Director.duration(sample[2]))
		var mixed := PackedFloat32Array()
		mixed.resize(int(Voice.seconds(voice) * Synth.RATE) + 1)
		for s: Dictionary in voice:
			var from: PackedFloat32Array = syllables[s.sound]
			var at := int(float(s.at) * Synth.RATE)
			for i in int(from.size() / float(s.pitch)):
				var x := i * float(s.pitch)
				var j := int(x)
				if at + i >= mixed.size() or j + 1 >= from.size():
					break
				mixed[at + i] += lerpf(from[j], from[j + 1], x - j) * float(s.gain)
		var path := "%s/%s.wav" % [out, sample[0]]
		Synth.wav(mixed, Synth.RATE, false).save_to_wav(path)
		var peak := 0.0
		var square := 0.0
		for v in mixed:
			peak = maxf(peak, absf(v))
			square += v * v
		print("%s : %s (%s, %s) « %s » : %d syllabes, %.2f s (bulle %.2f s), crête %.2f, moyen %.3f"
				% [path, who.name, who.trait, Voice.emotion(sample[1]), sample[2], voice.size(),
				Voice.seconds(voice), Director.duration(sample[2]), peak, sqrt(square / mixed.size())])
		print("  hauteur@seconde : %s" % " ".join(voice.map(func(s: Dictionary) -> String: return "%.2f@%.3f" % [s.pitch, s.at])))
