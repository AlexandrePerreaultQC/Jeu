extends TextureRect
## Fond vivant de l'écran de départ : le vrai château du jeu, la nuit. Le décor est une image
## prise dans le jeu, sans aurore (tools/capture_menu.gd) : elle s'affiche tout de suite et ne
## coûte presque rien. L'aurore qui ondule derrière les montagnes et la brume qui dérive devant
## le château sont dessinées à chaque image par le shader, où sont leurs réglages.

const PICTURE := preload("res://assets/menu/accueil.jpg")
const SKY := preload("res://assets/menu/ciel.png") ## blanc : le ciel, où l'aurore se voit
const SHADER := preload("res://shaders/menu_backdrop.gdshader")

## La prise de vue. bearing : d'où l'on regarde le château (degrés) ; far : à quelle distance ;
## up : hauteur au-dessus du sol (m) ; aside : le château est décalé d'autant à droite, la gauche
## porte les boutons (degrés) ; pitch : vers le ciel (degrés). La changer demande de reprendre
## l'image : l'aurore suit cette caméra.
const SHOT := {"bearing": 283.0, "far": 205.0, "up": 17.0, "aside": 16.0, "pitch": 5.0, "fov": 52.0}


func _init() -> void:
	texture = PICTURE
	expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	stretch_mode = TextureRect.STRETCH_SCALE
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var look := ShaderMaterial.new()
	look.shader = SHADER
	look.set_shader_parameter("image_ratio", float(PICTURE.get_width()) / PICTURE.get_height())
	look.set_shader_parameter("sky_mask", SKY)
	look.set_shader_parameter("eye", eye_basis())
	look.set_shader_parameter("eye_slope", tan(deg_to_rad(SHOT.fov) * 0.5))
	material = look
	resized.connect(_fit)


## D'où est prise l'image, depuis le milieu du château (à plat).
static func eye_place() -> Vector3:
	var out := Vector2.from_angle(deg_to_rad(SHOT.bearing)) * float(SHOT.far)
	return Vector3(out.x, 0, out.y)


static func eye_basis() -> Basis:
	return Basis(Vector3.UP, deg_to_rad(SHOT.aside)) * Basis.looking_at(-eye_place()) \
			* Basis(Vector3.RIGHT, deg_to_rad(SHOT.pitch))


func _fit() -> void:
	(material as ShaderMaterial).set_shader_parameter("screen_ratio", size.x / maxf(size.y, 1.0))
