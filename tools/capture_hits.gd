extends SceneTree
## Masse (port et coup) et éclats d'un coup reçu, sans île.
## xvfb-run -a godot --rendering-driver opengl3 --path . -s tools/capture_hits.gd -- --out=captures

const FighterView := preload("res://src/view/fighter_view.gd")
const HitBurst := preload("res://src/view/hit_burst.gd")
const HitFeel := preload("res://src/view/hit_feel.gd")
const Flash := preload("res://src/view/flash.gd")
const Rules := preload("res://src/game/rules.gd")
const W := 340
const H := 300


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var out := "captures"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			out = arg.substr(6)
	DirAccess.make_dir_recursive_absolute(out)
	var view := SubViewport.new()
	view.size = Vector2i(W, H)
	view.own_world_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.25, 0.33, 0.38)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.6, 0.6, 0.65)
	view.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.8, 0.7, 0)
	view.add_child(sun)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 3.4
	view.add_child(camera)
	var sheet := Image.create(W * 6, H * 3, false, Image.FORMAT_RGBA8)
	var w: float = Rules.WEAPONS.mace.windup
	var rows := [[PI * 0.5, [0.0, w * 0.5, w * 0.7, w * 0.88, w, w + 0.1]],
			[PI * 0.85, [0.0, w * 0.5, w * 0.7, w * 0.88, w, w + 0.1]]]
	for r in 3:
		for c in 6:
			var fighter := FighterView.new()
			view.add_child(fighter)
			fighter.setup({"id": 1, "weapon": "mace", "armor": 0})
			fighter.set_process(false)
			var yaw: float = rows[r][0] if r < 2 else PI * 0.6
			var at := Vector3(0, 1.2, -0.4)
			camera.position = at + Vector3(sin(yaw), 0.2, cos(yaw)) * 6.0
			camera.look_at(at)
			var burst: MeshInstance3D = null
			if r < 2:
				if rows[r][1][c] > 0.0:
					fighter.play_attack("mace")
					fighter._process(rows[r][1][c])
				else:
					fighter._process(0.016)
			else: # colonnes : touché puis tête, à trois instants
				var kind := "hit" if c < 3 else "head"
				var t: float = [0.02, 0.07, 0.13][c % 3]
				fighter.play_hurt(kind, Vector3(0, 0, -2), 1.45)
				fighter._process(t)
				Flash.light(fighter._meshes, false)
				burst = HitBurst.new()
				burst.setup(kind)
				burst.set_process(false)
				view.add_child(burst)
				burst.position = Vector3(0, HitFeel.FEEL[kind].burst.height, -0.42)
				burst._process(t)
			await process_frame
			await RenderingServer.frame_post_draw
			var image := view.get_texture().get_image()
			image.convert(Image.FORMAT_RGBA8)
			sheet.blit_rect(image, Rect2i(0, 0, W, H), Vector2i(c * W, r * H))
			fighter.free()
			if burst != null:
				burst.free()
	sheet.save_png(out.path_join("hits.png"))
	quit()
