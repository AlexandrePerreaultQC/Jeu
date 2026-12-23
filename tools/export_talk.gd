extends SceneTree
## Écrit ce qu'on entend en flânant trois minutes dans un village.
## godot --headless --path . -s tools/export_talk.gd -- --seed=1 --tier=2 --out=captures/paroles.txt

const IslandGenerator := preload("res://src/world/island_generator.gd")
const TalkWalk := preload("res://tools/talk_walk.gd")

const SECONDS := 180.0


func _initialize() -> void:
	var seed_value := 1
	var tiers: Array[int] = [2]
	var out := "captures/paroles.txt"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--tier="):
			tiers.assign(Array(arg.get_slice("=", 1).split(",")).map(func(s: String) -> int: return s.to_int()))
		elif arg.begins_with("--out="):
			out = arg.get_slice("=", 1)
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
