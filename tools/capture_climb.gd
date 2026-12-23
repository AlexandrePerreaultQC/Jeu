extends SceneTree
## Images de l'escalade : le joueur et un autre combattant sur un mur et sur un toit.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --fixed-fps 60 --path . \
##     -s tools/capture_climb.gd -- --seed=1 --out=captures

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Player := preload("res://src/player/player.gd")
const FighterView := preload("res://src/view/fighter_view.gd")

var _viewport: SubViewport
var _camera: Camera3D
var _out := "captures"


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
	DirAccess.make_dir_recursive_absolute(_out)
	var data := IslandGenerator.generate(seed_value)
	_viewport = SubViewport.new()
	_viewport.size = Vector2i(1280, 720)
	_viewport.own_world_3d = false
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(_viewport)
	var view := IslandView.new()
	root.add_child(view)
	view.build(data)
	_camera = Camera3D.new()
	_camera.far = 4000.0
	_viewport.add_child(_camera)
	var player := Player.new()
	player.local_control = false
	player.data = data
	root.add_child(player)
	for kind: String in ["town_wall", "house"]:
		for b in data.buildings:
			if b.kind != kind:
				continue
			var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
			var at: Vector3 = xf * Vector3(b.size.x * 0.3, 0, b.size.z * 0.5 + 0.45)
			at.y = data.height_at(at.x, at.z)
			if absf(at.y - b.pos.y) > 0.4:
				continue
			var toward: Vector3 = xf.basis * Vector3.FORWARD
			var side: Vector3 = xf.basis * Vector3.RIGHT
			player.place(at, at + toward * 5.0)
			var other := FighterView.new()
			other.delay = 0.0
			root.add_child(other)
			var beside := at - side * 1.3 + Vector3.UP * 1.0
			var info := {"id": 3, "pos": beside, "heading": atan2(-toward.x, -toward.z),
					"speed": 0.0, "weapon": "sword", "armor": 2, "climb": true}
			other.setup(info)
			for i in 45:
				player.set_intent(toward, true, false)
				other.apply(info)
				await physics_frame
			await _shot(kind + "_mur", at - toward * 5.5 + side * 2.5 + Vector3.UP * 3.0,
					at + Vector3.UP * 1.8 - side * 0.5)
			for i in 400:
				var local: Vector3 = xf.affine_inverse() * player.global_position
				var over: bool = absf(local.z) < b.size.z * 0.5 - 0.3 \
						and player.global_position.y >= b.pos.y + b.size.y
				player.set_intent(Vector3.ZERO if over else toward, not over, false)
				await physics_frame
				if over and player.is_on_floor():
					break
			await _shot(kind + "_haut", at - toward * 8.0 + side * 4.0 + Vector3.UP * (b.size.y + 4.0),
					player.global_position + Vector3.UP)
			other.queue_free()
			break
	quit(0)


func _shot(name: String, from: Vector3, to: Vector3) -> void:
	_camera.position = from
	_camera.look_at(to)
	_camera.make_current()
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var path := "%s/escalade_%s.png" % [_out, name]
	_viewport.get_texture().get_image().save_png(path)
	print(path)
