extends SceneTree
## La vidéo d'intro (src/intro/) : images à regarder, ou film complet avec le son.
## Images : xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --path . -s tools/film_intro.gd -- --at=0.5,3 --out=captures [--only=loup]
## (--at : part de chaque plan, de 0 à 1)
## Film : ajouter avant « -- » --write-movie intro.avi --fixed-fps 30, sans --at.
## Avec --only=loup en plus, un seul plan : les plans se tournent en parallèle. Le son
## se prend dans le film entier, avec --son : rien n'est dessiné, c'est vite fait.

const Intro := preload("res://src/intro/intro.gd")
const Film := preload("res://src/intro/film.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")
const Library := preload("res://src/audio/sound_library.gd")
const Language := preload("res://src/text/language.gd")
const STEP := 1.0 / 30.0


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	var out := "captures"
	var only := ""
	var shares := PackedFloat64Array()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			out = arg.get_slice("=", 1)
		elif arg.begins_with("--only="):
			only = arg.get_slice("=", 1)
		elif arg == "--son": # la bande sonore seule : rien n'est dessiné (il faut --fixed-fps)
			RenderingServer.render_loop_enabled = false
		elif arg.begins_with("--at="):
			shares = arg.get_slice("=", 1).split_floats(",")
		elif arg.begins_with("--langue="):
			Language.apply(arg.get_slice("=", 1))
	var intro := Intro.new()
	root.add_child(intro)
	if "--nu" in OS.get_cmdline_user_args(): # sans textes : le jeu les pose lui-même, dans sa langue
		intro.bare()
	intro.finished.connect(quit)
	var library := Library.new()
	library.build()
	intro.play(IslandGenerator.generate(Film.ISLAND), DisplaySettings.resolve("normal"), library)
	if "--sans-musique" in OS.get_cmdline_user_args(): # pour mesurer les bruitages seuls
		intro._music.volume_db = -80.0
	if shares.is_empty() and only == "":
		return
	DirAccess.make_dir_recursive_absolute(out)
	intro.set_process(false)
	for k in Film.SHOTS.size():
		var shot: Dictionary = Film.SHOTS[k]
		if only != "" and not shot.name in only.split(","):
			continue
		intro._shot = k - 1
		intro._next()
		if shares.is_empty():
			for frame in roundi(float(shot.seconds) / STEP):
				await process_frame
				intro.advance(STEP)
		var t := 0.0
		for share in shares:
			while t < share * float(shot.seconds) - STEP:
				intro.advance(STEP)
				t += STEP
			for wait in 3:
				await process_frame
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("%s/intro_%s_%d.png" % [out, shot.name, roundi(share * 100)])
	quit()
