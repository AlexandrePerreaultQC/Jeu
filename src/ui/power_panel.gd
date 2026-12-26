extends VBoxContainer
## Le pouvoir porté (nom, touche, recharge), la prière à un autel et son invite.

const PowerRules := preload("res://src/powers/power_rules.gd")
const Language := preload("res://src/text/language.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Controls := preload("res://src/player/controls.gd")

var held: Label
var prompt: Label
var bar: ProgressBar


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_constant_override("separation", 4)
	prompt = _line(22, MenuTheme.GOLD)
	bar = MenuTheme.bar(MenuTheme.GOLD, Vector2(260, 12))
	bar.max_value = PowerRules.ALTAR.channel
	bar.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	add_child(bar)
	held = _line(20, Color.WHITE)


func _line(size: int, color: Color) -> Label:
	var label := MenuTheme.label(size, color)
	label.add_theme_stylebox_override("normal", MenuTheme.panel())
	label.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	add_child(label)
	return label


## « altar » : pouvoir de l'autel à portée, "" sans autel.
func show_state(me: Dictionary, altar: String) -> void:
	var key: String = me.get("power", "")
	var channel: float = me.get("channel", -1.0)
	held.visible = me.alive and key != ""
	if held.visible:
		var stats: Dictionary = PowerRules.POWERS[key]
		var wait: float = me.get("power_cd", 0.0)
		var use := Controls.label("roll" if key == "dash" else "power")
		held.text = "%s : %s" % [use, Language.t(stats.name)]
		if me.get("sprint_left", 0.0) > 0.0:
			held.text += " (%d s)" % ceili(me.sprint_left)
		elif wait > 0.0:
			held.text += " — " + Language.t("recharge %d s") % ceili(wait)
		held.add_theme_color_override("font_color", stats.color if wait <= 0.0 else Color(0.7, 0.7, 0.7))
	var text := ""
	if channel >= 0.0:
		text = Language.t("L'autel répond… ne bougez pas")
	elif me.alive and altar != "" and altar != key:
		text = Language.t("%s : recevoir le pouvoir %s (%d s, immobile)") % [Controls.label("interact"),
				Language.t(PowerRules.POWERS[altar].name), roundi(PowerRules.ALTAR.channel)]
		if key != "":
			text += " — " + Language.t("remplace le vôtre")
	prompt.text = text
	prompt.visible = text != ""
	bar.visible = channel >= 0.0
	bar.value = float(PowerRules.ALTAR.channel) - channel
