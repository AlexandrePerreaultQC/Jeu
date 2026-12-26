extends TextureRect
## Fond vivant de l'écran de départ : le vrai château du jeu, la nuit, sous l'aurore, devant
## lequel dérive une brume basse. L'image vient du jeu lui-même (tools/capture_menu.gd) : elle
## s'affiche tout de suite et ne coûte presque rien. Le mouvement est dans le shader.

const PICTURE := preload("res://assets/menu/accueil.jpg")
const SHADER := preload("res://shaders/menu_backdrop.gdshader")


func _init() -> void:
	texture = PICTURE
	expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	stretch_mode = TextureRect.STRETCH_SCALE
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var look := ShaderMaterial.new()
	look.shader = SHADER
	look.set_shader_parameter("image_ratio", float(PICTURE.get_width()) / PICTURE.get_height())
	material = look
	resized.connect(_fit)


func _fit() -> void:
	(material as ShaderMaterial).set_shader_parameter("screen_ratio", size.x / maxf(size.y, 1.0))
