extends SceneTree
## Images 1280x720 des maisons, des buissons et du ciel à plusieurs heures.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . \
##     -s tools/capture_world.gd -- --seed=1 --out=captures [--only=nuit,buisson]

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Homes := preload("res://src/world/homes.gd")
const Weather := preload("res://src/world/weather.gd")
const Ambience := preload("res://src/view/ambience.gd")
const Player := preload("res://src/player/player.gd")

const CLEAR := {"rain": 0.0, "fog": 0.0, "cloud": 0.12, "kind": "clair"}
const RAIN := {"rain": 1.0, "fog": 0.4, "cloud": 1.0, "kind": "averse"}
const FOG := {"rain": 0.0, "fog": 1.0, "cloud": 0.6, "kind": "brouillard"}

var _viewport: SubViewport
var _camera: Camera3D
var _ambience: Ambience
var _out := "captures"
var _only := PackedStringArray()


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	var seed_value := 1
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--only="):
			_only = arg.get_slice("=", 1).split(",")
	DirAccess.make_dir_recursive_absolute(_out)
	var data := IslandGenerator.generate(seed_value)
	_viewport = SubViewport.new()
	_viewport.size = Vector2i(1280, 720)
	_viewport.msaa_3d = Viewport.MSAA_2X
	_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(_viewport)
	var view := IslandView.new()
	_viewport.add_child(view)
	view.build(data)
	_camera = Camera3D.new()
	_camera.fov = 70.0
	_camera.near = 0.05
	_camera.far = 4000.0
	_viewport.add_child(_camera)
	var weather := Weather.new()
	weather.setup(seed_value, 1)
	_ambience = Ambience.new()
	_viewport.add_child(_ambience)
	_ambience.setup(data, view, weather)
	var homes := Homes.new()
	homes.setup(data)

	for v in data.villages:
		if v.tier != 2:
			continue
		var centre := Vector3(v.pos.x, v.y + 2.0, v.pos.y)
		var from := _clear_side(data, centre, v.radius + 14.0)
		await _shot("midi", 12.0, CLEAR, from, centre)
		await _shot("crepuscule", 19.8, CLEAR, from, centre)
		await _shot("nuit", 0.5, CLEAR, from, centre)
		await _shot("pluie", 13.0, RAIN, from, centre)
		await _shot("brouillard", 13.0, FOG, from, centre)
		await _shot("nuit_pluie", 1.0, RAIN, from, centre)
		break

	var player := Player.new()
	player.local_control = false
	player.data = data
	_viewport.add_child(player)
	player.set_physics_process(false)
	var shown := {}
	for home in homes.list:
		var kind: String = data.buildings[home.index].kind
		if shown.has(kind):
			continue
		shown[kind] = true
		var xf: Transform3D = home.xf
		var h: Vector2 = home.half
		player.place(xf * Vector3(home.plan.door_x, 0.1, 0), xf * Vector3(0, 0, 9))
		await _shot(kind + "_dehors", 11.0, CLEAR, xf * Vector3(5, 3, h.y + 9), xf * Vector3(0, 1.5, h.y))
		await _shot(kind + "_dedans", 11.0, CLEAR, xf * Vector3(h.x - 0.9, 2.3, h.y - 0.9), xf * Vector3(-h.x * 0.6, 0.8, -h.y))
		await _shot(kind + "_soir", 1.0, CLEAR, xf * Vector3(-h.x + 0.9, 2.3, -h.y + 0.9), xf * Vector3(h.x * 0.5, 0.9, h.y))
		await _shot(kind + "_nuit", 1.0, CLEAR, xf * Vector3(5, 3, h.y + 9), xf * Vector3(0, 1.5, h.y))

	for bush in data.bushes:
		var side := Vector3(4.5, 0, 3.5)
		if data.slope_at(bush.pos.x, bush.pos.z) > 0.15:
			continue
		player.place(bush.pos, bush.pos - side)
		var eye: Vector3 = bush.pos + side + Vector3.UP * 2.8
		await _shot("buisson_joueur", 12.0, CLEAR, eye, bush.pos + Vector3.UP, bush.pos, true)
		await _shot("buisson_ennemi", 12.0, CLEAR, eye, bush.pos + Vector3.UP)
		break
	quit()


## Point de vue dégagé autour d'un village : ni arbre ni butte devant la caméra.
func _clear_side(data, centre: Vector3, reach: float) -> Vector3:
	for k in 24:
		var p := centre + Vector3(reach, 0, 0).rotated(Vector3.UP, k * TAU / 24.0)
		p.y = data.height_at(p.x, p.z) + 5.0
		if absf(p.y - centre.y - 3.0) < 4.0 and not data.trees.any(func(t: Dictionary) -> bool:
				return Geometry3D.get_closest_point_to_segment(t.pos, p, centre).distance_to(t.pos) < 7.0):
			return p
	return centre + Vector3(reach, 25.0, 0)


## viewer : où est le joueur local (loin par défaut : les buissons restent pleins).
func _shot(shot: String, hour: float, sky: Dictionary, from: Vector3, to: Vector3,
		viewer := Vector3(0, -900, 0), hidden := false) -> void:
	if not _only.is_empty() and not shot in _only:
		return
	_camera.position = from
	_camera.look_at(to)
	_camera.make_current()
	var state := sky.duplicate()
	state.hour = hour
	state.night = Weather.night_at_hour(hour)
	_ambience.freeze(state)
	_ambience.update(100.0, 0.3, viewer, from, hidden)
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	for i in 3:
		await RenderingServer.frame_post_draw
	_viewport.get_texture().get_image().save_png("%s/%s.png" % [_out, shot])
	_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	print("image ", shot, " : ", _viewport.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,
			Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME), " appels de dessin")
