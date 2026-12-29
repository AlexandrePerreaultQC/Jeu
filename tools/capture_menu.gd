extends "res://tools/capture_beauty.gd"
## Les deux images du fond du menu, prises dans le vrai monde du jeu depuis la caméra de
## menu_backdrop.gd : accueil.jpg (le décor, sans aurore : le menu la dessine en mouvement) et
## ciel.png (blanc où l'on voit le ciel). À refaire quand les graphismes changent :
## xvfb-run -a -s "-screen 0 2560x1440x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --fixed-fps 60 --path . --resolution 2560x1440 -s tools/capture_menu.gd -- \
##     --seed=1 --out=assets/menu

const Backdrop := preload("res://src/ui/menu_backdrop.gd")

const SKY := {"hour": 20.5, "cloud": 0.25, "fog": 0.1}
const JPG_QUALITY := 0.93
## Fin du calcul de l'aurore dans sky.gdshader : on ne la voit plus, mais elle éclaire encore.
const AURORA := "aurora_strength;"
## Un ciel tout noir ou tout blanc, sans toucher à la lumière qu'il donne au décor.
const PLAIN_SKY := "shader_type sky; uniform float tone = 0.0;
void sky() { COLOR = vec3(AT_CUBEMAP_PASS ? 0.0 : tone); }"


func _tour() -> void:
	var out := Backdrop.eye_place()
	var at := _ground(out)
	_put(at, -out)
	var sky := CLEAR.duplicate()
	sky.merge(SKY, true)
	sky.night = Weather.night_at_hour(sky.hour)
	var eye := Camera3D.new()
	eye.fov = Backdrop.SHOT.fov
	eye.far = 3000.0
	root.add_child(eye)
	eye.basis = Backdrop.eye_basis()
	eye.position = at + Vector3.UP * float(Backdrop.SHOT.up)
	_main._ambience.freeze(sky)
	var heaven: Sky = _main._ambience._view.environment.sky
	var night: Shader = (heaven.sky_material as ShaderMaterial).shader.duplicate()
	assert(night.code.contains(AURORA))
	night.code = night.code.replace(AURORA, "(AT_CUBEMAP_PASS ? aurora_strength : 0.0);")
	(heaven.sky_material as ShaderMaterial).shader = night
	var picture := await _shoot(eye, 24)
	picture.save_jpg(_out + "/accueil.jpg", JPG_QUALITY)
	var plain := ShaderMaterial.new()
	plain.shader = Shader.new()
	plain.shader.code = PLAIN_SKY
	heaven.sky_material = plain
	var dark := await _shoot(eye, 8)
	plain.set_shader_parameter("tone", 1.0)
	var bright := await _shoot(eye, 8)
	_open_sky(dark, bright).save_png(_out + "/ciel.png")


func _shoot(eye: Camera3D, frames: int) -> Image:
	for k in frames:
		RenderingServer.render_loop_enabled = k >= frames - 6 # vaut avec --fixed-fps
		_me.hp = 100.0
		_main._hud.offset = Vector2(9999, 0) # le jeu le rallume à chaque image
		_main._match_view.mist.visible = false
		_main.player.visible = false
		eye.make_current()
		await process_frame
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()


## Là où le ciel change seul entre les deux images, on le voit.
static func _open_sky(dark: Image, bright: Image) -> Image:
	var mask := Image.create(dark.get_width(), dark.get_height(), false, Image.FORMAT_L8)
	var most := 0.01
	for x in range(0, dark.get_width(), 16):
		most = maxf(most, bright.get_pixel(x, 0).g - dark.get_pixel(x, 0).g)
	for y in dark.get_height():
		for x in dark.get_width():
			var open := clampf((bright.get_pixel(x, y).g - dark.get_pixel(x, y).g) / most, 0.0, 1.0)
			mask.set_pixel(x, y, Color(open, open, open))
	return mask
