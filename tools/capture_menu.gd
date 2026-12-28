extends "res://tools/capture_beauty.gd"
## L'image du fond du menu (menu_backdrop.gd), prise dans le vrai monde du jeu : à refaire
## quand les graphismes changent.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --fixed-fps 60 --path . \
##     --resolution 2560x1440 -s tools/capture_menu.gd -- --seed=1 --out=captures/menu

## bearing : d'où l'on regarde le château (degrés) ; up : hauteur au-dessus du sol (m) ;
## aside : le château est décalé d'autant à droite, la gauche porte les boutons (degrés).
const SHOTS := {
	"accueil": {"bearing": 283.0, "far": 205.0, "up": 17.0, "aside": 16.0, "pitch": 5.0, "fov": 52.0,
			"sky": {"hour": 20.5, "cloud": 0.25, "fog": 0.1}},
}


func _tour() -> void:
	for shot: String in SHOTS:
		var plan: Dictionary = SHOTS[shot]
		var out := Vector2.from_angle(deg_to_rad(plan.bearing)) * float(plan.far)
		var at := _ground(Vector3(out.x, 0, out.y))
		_put(at, Vector3(-out.x, 0, -out.y))
		var sky := CLEAR.duplicate()
		sky.merge(plan.sky, true)
		sky.night = Weather.night_at_hour(sky.hour)
		var eye := Camera3D.new()
		eye.fov = plan.fov
		eye.far = 3000.0
		root.add_child(eye)
		eye.position = at + Vector3.UP * float(plan.up)
		eye.look_at(Vector3(0, eye.position.y, 0))
		eye.rotate_y(deg_to_rad(plan.aside))
		eye.rotate_object_local(Vector3.RIGHT, deg_to_rad(plan.pitch))
		_main._ambience.freeze(sky)
		for k in 24:
			RenderingServer.render_loop_enabled = k >= 18
			_me.hp = 100.0
			_main._hud.offset = Vector2(9999, 0) # le jeu le rallume à chaque image
			_main._match_view.mist.visible = false
			_main.player.visible = false
			eye.make_current()
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/%s.png" % [_out, shot])
