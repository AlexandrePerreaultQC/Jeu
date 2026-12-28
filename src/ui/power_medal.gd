extends Control
## Un pouvoir en un coup d'œil : son icône sur un petit bouclier rond, l'anneau qui se remplit
## autour et, au choix, un chiffre au centre et la touche dessous. Sert au pouvoir porté, à
## l'invite d'un autel et à l'annonce d'un pouvoir reçu (power_panel.gd).
##
## Interface : show_power(), flash(). Couleurs : power_looks.gd ; icône : icons.gd.

const Shade := preload("res://shaders/power_medal.gdshader")
const Icons := preload("res://src/ui/icons.gd")
const Style := preload("res://src/ui/hud_style.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Looks := preload("res://src/powers/power_looks.gd")

const BLEED := 1.3            ## la lueur déborde du bouclier
const ICON := 0.52            ## taille de l'icône, en part du diamètre
const COUNT := 0.40           ## taille du chiffre, de même
const FLASH_SECONDS := 0.8
const WARM := 0.2             ## l'icône tire d'autant vers le cœur clair du pouvoir
const ASLEEP := 0.34          ## opacité de l'icône pendant la recharge
const KEY_FONT := 16
const KEY_LIFT := 0.13        ## la touche mord sur le bas du bouclier

var _paint := ShaderMaterial.new()
var _icon: Icons.Icon
var _count: Label
var _key: Label
var _flash := 0.0


## « side » : diamètre du bouclier ; « cuts » : l'anneau est coupé en autant d'arcs.
func _init(side: float, cuts := 4) -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size = Vector2.ONE * side
	size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_paint.shader = Shade
	_paint.set_shader_parameter("cuts", float(cuts))
	_paint.set_shader_parameter("bleed", BLEED)
	_paint.set_shader_parameter("points", side)
	var disc := ColorRect.new()
	disc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	disc.material = _paint
	disc.size = Vector2.ONE * side * BLEED
	disc.position = Vector2.ONE * side * (1.0 - BLEED) * 0.5
	add_child(disc)
	_icon = Icons.Icon.new("", side * ICON)
	_icon.size = Vector2.ONE * side * ICON
	_icon.position = Vector2.ONE * side * (1.0 - ICON) * 0.5
	add_child(_icon)
	_count = Style.label(roundi(side * COUNT), MenuTheme.TEXT, true)
	_count.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_count.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_count.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	add_child(_count)
	_key = Style.label(KEY_FONT, MenuTheme.TEXT, true)
	_key.add_theme_stylebox_override("normal", Style.key_cap())
	_key.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_key.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_key.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_key.offset_top = -side * KEY_LIFT
	_key.offset_bottom = _key.offset_top
	add_child(_key)
	set_process(false)


## « share » : part de l'anneau remplie ; « live » : il répond (vif) ou se recharge (éteint).
func show_power(power: String, share: float, live: bool, count := "", key := "") -> void:
	_icon.set_icon(power, Looks.tint(power).lerp(Looks.core(power), WARM) if live else Color(MenuTheme.FADED, ASLEEP))
	_give("tint", Looks.tint(power))
	_give("fill", snappedf(share, 0.002))
	_give("live", 1.0 if live else 0.0)
	_count.text = count
	_key.text = key
	_key.visible = key != ""


## L'éclat d'un pouvoir qui s'éveille.
func flash() -> void:
	_flash = FLASH_SECONDS
	set_process(true)


func _process(delta: float) -> void:
	_flash = maxf(_flash - delta, 0.0)
	_give("pulse", _flash / FLASH_SECONDS)
	set_process(_flash > 0.0)


## Ne parle à la carte graphique que si la valeur change.
func _give(name: String, value: Variant) -> void:
	if _paint.get_shader_parameter(name) != value:
		_paint.set_shader_parameter(name, value)
