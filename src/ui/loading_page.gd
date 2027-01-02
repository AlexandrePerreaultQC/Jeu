extends CanvasLayer
## Page de chargement : la flotte devant l'île, et un drakkar qui traverse la mer à mesure que le
## chargement avance. open() la montre, tell() lui dit où il en est, « visible » la cache.
## L'image et les dessins sont à nous (tools/concepts/ia/intro_styles/).

const HudStyle := preload("res://src/ui/hud_style.gd")
const LoadingSea := preload("res://src/ui/loading_sea.gd")
const PICTURE := preload("res://assets/loading/fond.jpg")
const LOGO := preload("res://assets/logo/marque.png")

const LAYER := 10
const SCREEN := Vector2(1920, 1080) ## écran pour lequel la page est dessinée ; elle s'agrandit avec le vrai
const LEFT := 90.0             ## bord gauche de la barre et du texte
const RIGHT := 440.0           ## ce qui reste à droite de la barre, pour la marque
const TEXT := {"font": 34, "up": 76.0, "high": 44.0, "color": Color("f5f2e6"), "outline": 8, "shade": Color(0.03, 0.06, 0.10, 0.75)}
const BRAND := {"wide": 250.0, "right": 80.0, "up": 142.0, "fade": 0.95}
const SHADE := {"high": 280.0, "color": Color("0e0f22"), "stops": {0.0: 0.0, 0.55: 0.55, 1.0: 0.88}} ## le bas s'assombrit sous la barre

var _label: Label
var _percent: Label
var _board: Control ## tout ce qui est posé sur l'image, aux mesures de SCREEN
var _brand: TextureRect
var _sea: LoadingSea
var _from := -1.0 ## part déjà faite à l'ouverture : la barre montre le reste


func _init() -> void:
	layer = LAYER
	var back := TextureRect.new()
	back.texture = PICTURE
	back.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	back.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	back.clip_contents = true
	back.mouse_filter = Control.MOUSE_FILTER_STOP # rien ne se clique à travers
	add_child(back)
	_board = Control.new()
	_board.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_board)
	_board.add_child(_shade())
	_sea = LoadingSea.new()
	_board.add_child(_sea)
	_label = _text(HORIZONTAL_ALIGNMENT_LEFT)
	_percent = _text(HORIZONTAL_ALIGNMENT_RIGHT)
	_percent.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	_brand = TextureRect.new()
	_brand.texture = LOGO
	_brand.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_brand.modulate.a = BRAND.fade
	_board.add_child(_brand)
	back.resized.connect(func() -> void: _fit(back.size))


## what : ce qui se prépare. La barre repart du début.
func open(what: String) -> void:
	_label.text = what
	_from = -1.0
	_sea.restart()
	_write()
	visible = true


## done : part faite de tout ce qu'il faut pour jouer, de 0 à 1. Ce qui l'était déjà à l'ouverture ne compte
## pas : le drakkar part toujours du bord et arrive quand c'est fini.
func tell(done: float) -> void:
	if _from < 0.0:
		_from = done
	_sea.goal = clampf((done - _from) / (1.0 - _from), 0.0, 1.0) if _from < 1.0 else 1.0


func _process(delta: float) -> void:
	if visible:
		_sea.advance(delta)
		_write()


func _write() -> void:
	_percent.text = "%d %%" % floori(_sea.share * 100.0)


func _text(side: HorizontalAlignment) -> Label:
	var made := Label.new()
	made.horizontal_alignment = side
	made.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	made.add_theme_font_override("font", HudStyle.font())
	made.add_theme_font_size_override("font_size", TEXT.font)
	made.add_theme_color_override("font_color", TEXT.color)
	made.add_theme_color_override("font_outline_color", TEXT.shade)
	made.add_theme_constant_override("outline_size", TEXT.outline)
	_board.add_child(made)
	return made


func _shade() -> TextureRect:
	var ramp := Gradient.new()
	ramp.offsets = PackedFloat32Array(SHADE.stops.keys())
	ramp.colors = PackedColorArray(SHADE.stops.values().map(func(a: float) -> Color: return Color(SHADE.color, a)))
	var fill := GradientTexture2D.new()
	fill.gradient = ramp
	fill.fill_to = Vector2(0, 1)
	fill.width = 4
	var node := TextureRect.new()
	node.name = "ombre"
	node.texture = fill
	node.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	return node


## Tout tient au bas de l'écran ; la barre s'allonge avec lui.
func _fit(size: Vector2) -> void:
	var grow := minf(size.x / SCREEN.x, size.y / SCREEN.y)
	if grow <= 0.0:
		return
	var area := size / grow
	_board.scale = Vector2.ONE * grow
	_board.size = area
	var end := area.x - RIGHT
	_place(_board.get_node("ombre"), Rect2(0, area.y - SHADE.high, area.x, SHADE.high))
	for text: Label in [_label, _percent]:
		_place(text, Rect2(LEFT, area.y - TEXT.up, end - LEFT, TEXT.high))
	var high: float = BRAND.wide * LOGO.get_height() / LOGO.get_width()
	_place(_brand, Rect2(area.x - BRAND.right - BRAND.wide, area.y - BRAND.up, BRAND.wide, high))
	_sea.stretch(LEFT, end, area.y)


static func _place(node: Control, where: Rect2) -> void:
	node.position = where.position
	node.size = where.size
