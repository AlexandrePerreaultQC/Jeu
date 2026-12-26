extends SceneTree
## Images des ruines, des épaves et des camps de bandits : de loin, de près, de nuit et
## dedans. Les bandits sont posés comme au début d'une partie.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . \
##     -s tools/capture_sites.gd -- --seed=1 --out=captures [--only=wreck,bandit_camp]

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Homes := preload("res://src/world/homes.gd")
const Weather := preload("res://src/world/weather.gd")
const Ambience := preload("res://src/view/ambience.gd")
const ResidentView := preload("res://src/view/resident_view.gd")
const MatchSim := preload("res://src/game/match_sim.gd")

const CLEAR := {"rain": 0.0, "fog": 0.0, "cloud": 0.12, "kind": "clair"}
const KINDS := ["ruin_tower", "ruin_chapel", "wreck", "bandit_camp", "wrecker_wreck"]

var _viewport: SubViewport
var _camera: Camera3D
var _ambience: Ambience
var _out := "captures"


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	var seed_value := 1
	var only := PackedStringArray(KINDS)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--only="):
			only = arg.get_slice("=", 1).split(",")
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
	_camera.fov = 65.0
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
	var sim := MatchSim.new()
	sim.setup(data, 1, 0)
	for c in sim.population.list:
		if c.stats.get("outlaw", false):
			var body := ResidentView.new()
			_viewport.add_child(body)
			body.setup({"id": c.id, "kind": c.kind, "pos": c.pos, "heading": c.heading,
					"weapon": c.weapon(), "armor": c.armor, "shield": c.shield})

	for kind: String in only:
		var found := data.places.filter(func(p: Dictionary) -> bool: return p.kind == kind)
		var place: Dictionary = found[0]
		var home: Dictionary = homes.list.filter(func(h: Dictionary) -> bool:
				return h.index == place.building)[0]
		var xf: Transform3D = home.xf
		var h: Vector2 = home.half
		var near := xf * Vector3(h.x * 0.9 + 4.0, 4.5, h.y + 8.0)
		var mid := xf * Vector3(0, 1.4, 0)
		var far := _far_point(data, mid, 60.0, xf.basis.z)
		await _shot("lieux_%s_loin" % kind, 11.0, far, mid)
		await _shot("lieux_%s_pres" % kind, 11.0, near, mid)
		await _shot("lieux_%s_arriere" % kind, 15.0, xf * Vector3(-h.x - 6.0, 6.0, -h.y - 6.0), mid)
		await _shot("lieux_%s_nuit" % kind, 0.5, near, mid)
		await _shot("lieux_%s_dedans" % kind, 11.0, xf * Vector3(0.6, 2.1, h.y - 1.4),
				xf * Vector3(-0.3, 0.7, -h.y * 0.5))
		await _shot("lieux_%s_nuit_dedans" % kind, 0.5, xf * Vector3(0.6, 2.6, h.y - 1.4),
				xf * Vector3(-0.3, 0.7, -h.y * 0.5))
		await _shot("lieux_%s_dessus" % kind, 12.0, xf * Vector3(0.1, 19.0, 9.0), xf * Vector3.ZERO)
	quit()


## À cette distance, là où le relief et les arbres cachent le moins.
func _far_point(data, target: Vector3, reach: float, ahead: Vector3) -> Vector3:
	var best := target + ahead * reach + Vector3.UP * 16.0
	var fewest := INF
	for k in 24:
		var dir := ahead.rotated(Vector3.UP, k * TAU / 24.0)
		var p := target + dir * reach
		p.y = maxf(data.height_at(p.x, p.z), 0.0) + 7.0
		var hidden := absf(float(k if k <= 12 else 24 - k)) * 0.2
		for t: Dictionary in data.trees:
			if Geometry3D.get_closest_point_to_segment(t.pos + Vector3.UP * 3.0, p, target) \
					.distance_to(t.pos + Vector3.UP * 3.0) < 4.0:
				hidden += 1.0
		for n in range(1, 12):
			var q := p.lerp(target, n / 12.0)
			if data.height_at(q.x, q.z) > q.y:
				hidden += 5.0
		if hidden < fewest:
			fewest = hidden
			best = p
	return best


func _shot(shot: String, hour: float, from: Vector3, to: Vector3) -> void:
	_camera.position = from
	_camera.look_at(to)
	_camera.make_current()
	var state := CLEAR.duplicate()
	state.hour = hour
	state.night = Weather.night_at_hour(hour)
	_ambience.freeze(state)
	_ambience.update(100.0, 0.3, Vector3(0, -900, 0), from)
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	for i in 4:
		await RenderingServer.frame_post_draw
	_viewport.get_texture().get_image().save_png("%s/%s.png" % [_out, shot])
	_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	print("image ", shot)
