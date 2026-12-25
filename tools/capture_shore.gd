extends SceneTree
## Le rivage vu à plusieurs distances, caméra immobile : des images qui se suivent, et la part
## de pixels qui clignotent d'une image à l'autre (écume, z-fighting de la mer et du sable).
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --resolution 960x540 \
##     --fixed-fps 30 --path . -s tools/capture_shore.gd -- --out=captures/rivage

const Generator := preload("res://src/world/island_generator.gd")
const Stage := preload("res://src/intro/stage.gd")
const Film := preload("res://src/intro/film.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")

const FRAMES := 60
const JUMP := 0.25 ## écart de luminosité qui compte comme un éclat
## nom -> [recul vers les terres, hauteur] ; la caméra regarde le rivage.
const VIEWS := {"pres": [13.0, 2.2], "moyen": [60.0, 12.0], "loin": [250.0, 70.0], "haut": [900.0, 500.0]}


func _initialize() -> void:
	_run()


func _run() -> void:
	var out := "captures/rivage"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			out = arg.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(out)
	var stage := Stage.new()
	root.add_child(stage)
	stage.setup(Generator.generate(Film.ISLAND), DisplaySettings.resolve("normal"))
	for view: String in VIEWS:
		var eye := Vector3(5.0 if view == "pres" else 0.0, VIEWS[view][1], VIEWS[view][0])
		stage.start({"name": view, "seconds": 99.0, "place": "beach", "hour": 7.6, "cloud": 0.12,
				"fov": 55.0, "camera": [[0.0, eye, Vector3(-1, 0.5, -4)], [99.0, eye, Vector3(-1, 0.5, -4)]]})
		for k in 8:
			await process_frame
		var last: Image = null
		var worst := 0.0
		var total := 0.0
		for k in FRAMES:
			stage.advance(1.0 / 30.0)
			await process_frame
			await RenderingServer.frame_post_draw
			var image := root.get_texture().get_image()
			if k < 2 or k == 20:
				image.save_png("%s/%s_%02d.png" % [out, view, k])
			if last != null:
				var share := _changed(last, image)
				worst = maxf(worst, share)
				total += share
			last = image
		print("vue %s : pixels qui sautent, moyenne %.3f %%, pire %.3f %%" % [
				view, total / (FRAMES - 1) * 100.0, worst * 100.0])
	for name: String in ["aube", "plage"]:
		for shot: Dictionary in Film.SHOTS:
			if shot.name == name:
				stage.start(shot)
		for k in 8:
			await process_frame
		for k in 91:
			stage.advance(1.0 / 30.0)
			await process_frame
			if k % 45 < 3:
				await RenderingServer.frame_post_draw
				root.get_texture().get_image().save_png("%s/film_%s_%02d.png" % [out, name, k])
	quit()


static func _changed(a: Image, b: Image) -> float:
	var count := 0
	var seen := 0
	for y in range(0, a.get_height(), 2):
		for x in range(0, a.get_width(), 2):
			seen += 1
			if absf(a.get_pixel(x, y).get_luminance() - b.get_pixel(x, y).get_luminance()) > JUMP:
				count += 1
	return float(count) / seen
