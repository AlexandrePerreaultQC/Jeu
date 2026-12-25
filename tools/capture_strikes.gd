extends SceneTree
## Suites d'images d'un coup par arme (une ligne par arme), sans île, et d'une charge.
## xvfb-run -a godot --rendering-driver opengl3 --path . -s tools/capture_strikes.gd -- --out=captures

const FighterView := preload("res://src/view/fighter_view.gd")
const Rules := preload("res://src/game/rules.gd")
const W := 340
const H := 260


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
	camera.size = 3.7
	view.add_child(camera)
	var rows := ["sword", "axe", "spear", "dagger", "fists", "sword:charge", "axe:charge"]
	for side: String in ["profil", "troisquarts"]:
		var yaw := PI * 0.5 if side == "profil" else PI * 0.82
		var sheet := Image.create(W * 8, H * rows.size(), false, Image.FORMAT_RGBA8)
		for r in rows.size():
			var weapon: String = rows[r].get_slice(":", 0)
			var charged: bool = rows[r].ends_with(":charge")
			var fighter := FighterView.new()
			view.add_child(fighter)
			fighter.setup({"id": 1, "weapon": weapon, "armor": 0})
			fighter.set_process(false)
			var at := Vector3(0, 1.2, -0.7)
			camera.position = at + Vector3(sin(yaw), 0.25, cos(yaw)) * 6.0
			# Le personnage regarde vers -Z : on tourne la caméra autour de lui.
			camera.look_at(at)
			var w: float = Rules.WEAPONS[weapon].windup
			var times := [0.0, w * 0.5, w * 0.7, w * 0.8, w * 0.9, w, w + 0.06, w + 0.17]
			# Charge : arme qui monte, tenue, puis la frappe relâchée.
			if charged:
				times = [w * 0.5, w * 0.7, 0.5, 1.2, w * 0.82, w * 0.92, w, w + 0.06]
			var done := 0.0
			fighter.play_attack(weapon)
			fighter._animate(0.0)
			for k in times.size():
				var t: float = times[k]
				if charged and (k == 2 or k == 3): # tenu
					fighter.anim.charge = t
					for n in 15:
						fighter._animate(0.05)
				else:
					if charged and k == 4:
						fighter.anim.charge = -1.0
						done = w * 0.7
					fighter._animate(maxf(t - done, 0.0))
					done = t
				await process_frame
				await RenderingServer.frame_post_draw
				var shot := view.get_texture().get_image()
				shot.convert(Image.FORMAT_RGBA8)
				sheet.blit_rect(shot, Rect2i(0, 0, W, H), Vector2i(W * k, H * r))
			fighter.free()
		sheet.save_png(out.path_join("coups_%s.png" % side))
	quit()
