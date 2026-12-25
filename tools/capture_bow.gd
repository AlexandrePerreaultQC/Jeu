extends SceneTree
## Planche de l'arc en main : au repos, en marche, visée, bandé, accroupi, à cheval ; de
## face, de côté (côté arc), de l'autre côté et de dos.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --fixed-fps 30 --path . \
##     -s tools/capture_bow.gd -- --out=captures

const FighterView := preload("res://src/view/fighter_view.gd")
const ResidentView := preload("res://src/view/resident_view.gd")

const AnimalView := preload("res://src/view/animal_view.gd")

const SIZE := Vector2i(320, 340)
const POSES := {
	"repos": {}, "marche": {"speed": 4.2}, "visee": {"aim": true}, "bande": {"aim": true, "draw": 9.0},
	"accroupi": {"crouch": true}, "cheval": {"mount": "horse"}, "cheval_bande": {"mount": "horse", "aim": true, "draw": 9.0},
	"garde": {"resident": "soldier"},
}
const ANGLES := [180.0, 90.0, -90.0, 0.0] ## degrés autour du personnage (180 : de face)


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	var out := "captures"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			out = arg.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(out)
	var viewport := SubViewport.new()
	viewport.size = SIZE
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	var light := DirectionalLight3D.new()
	light.rotation = Vector3(-0.8, PI + 0.5, 0)
	viewport.add_child(light)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.55, 0.62, 0.7)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.6, 0.6, 0.65)
	viewport.add_child(env)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 3.0
	viewport.add_child(camera)
	var sheet := Image.create(SIZE.x * ANGLES.size(), SIZE.y * POSES.size(), false, Image.FORMAT_RGB8)
	var row := 0
	for pose: String in POSES:
		var opts: Dictionary = POSES[pose]
		var node: Node3D = ResidentView.new() if opts.has("resident") else FighterView.new()
		viewport.add_child(node)
		var info := {"id": 3, "pos": Vector3.ZERO, "heading": 0.0, "weapon": "bow", "speed": 0.0,
				"armor": 1, "shield": 0, "kind": opts.get("resident", "")}
		info.merge(opts, true)
		node.setup(info)
		var horse: Node3D = null
		if opts.has("mount"):
			horse = AnimalView.new()
			viewport.add_child(horse)
			horse.setup({"id": 9, "kind": opts.mount, "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0})
		for k in 45:
			node.anim.aiming = opts.get("aim", false)
			node.apply(info)
			await process_frame
		var col := 0
		for angle: float in ANGLES:
			var dir := Vector3(0, 0, 1).rotated(Vector3.UP, deg_to_rad(angle))
			var centre := Vector3(0, 1.25 if not opts.has("mount") else 1.7, 0)
			camera.look_at_from_position(centre + dir * 6.0 + Vector3.UP * 0.6, centre)
			await process_frame
			await RenderingServer.frame_post_draw
			var img := viewport.get_texture().get_image()
			img.convert(Image.FORMAT_RGB8)
			sheet.blit_rect(img, Rect2i(Vector2i.ZERO, SIZE), Vector2i(col * SIZE.x, row * SIZE.y))
			col += 1
		row += 1
		node.free()
		if horse != null:
			horse.free()
	sheet.save_png(out + "/arc.png")
	quit()
