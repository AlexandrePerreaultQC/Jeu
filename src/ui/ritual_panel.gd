extends VBoxContainer
## Jetons d'âmes et résurrection : compteur, invite devant l'église, barre du rituel et
## alerte quand un rituel a lieu tout près.

const ReviveRules := preload("res://src/game/revive_rules.gd")
const Controls := preload("res://src/player/controls.gd")

const GOLD := Color(1.0, 0.85, 0.38)
const PALE := Color(0.92, 0.96, 1.0)
const FADED := Color(0.75, 0.76, 0.78)

var souls_label: Label
var prompt: Label
var bar: ProgressBar
var alert: Label


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_constant_override("separation", 4)
	alert = _line(22, PALE)
	souls_label = _line(20, PALE)
	prompt = _line(22, GOLD)
	bar = ProgressBar.new()
	bar.max_value = ReviveRules.SECONDS
	bar.show_percentage = false
	bar.custom_minimum_size = Vector2(360, 16)
	bar.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bar)


func _line(size: int, color: Color) -> Label:
	var label := Label.new()
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	label.add_theme_color_override("font_outline_color", Color.BLACK)
	label.add_theme_constant_override("outline_size", 6)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(label)
	return label


## « team » : partie en équipes ; « missing » : un allié est à terre.
func show_state(me: Dictionary, rituals: Array, p: Vector3, team: bool, missing: bool) -> void:
	var souls: int = me.get("souls", 0)
	var rite: float = me.get("ritual", -1.0)
	souls_label.visible = team and me.alive and (souls > 0 or missing)
	souls_label.text = "Jetons d'âmes : %d / %d" % [souls, ReviveRules.SOULS]
	var text := ""
	if rite >= 0.0:
		text = "Résurrection dans %d s — ne bougez pas" % ceili(rite)
	elif me.alive:
		match me.get("church", ""):
			"ready":
				text = "%s : rituel de résurrection (%d s, immobile)" % [Controls.label("interact"),
						roundi(ReviveRules.SECONDS)]
			"souls":
				text = "Il faut %d jetons d'âmes pour ramener un allié" % ReviveRules.SOULS
			"closed":
				text = "Église fermée : la brume finale a commencé"
			"nobody":
				text = "Aucun allié à ramener"
	prompt.text = text
	prompt.visible = text != ""
	bar.visible = rite >= 0.0
	bar.value = ReviveRules.SECONDS - maxf(rite, 0.0)
	var near := INF
	for mark: Dictionary in rituals:
		var gap := Vector2(mark.pos.x - p.x, mark.pos.z - p.z).length()
		if gap > 1.0:
			near = minf(near, gap)
	alert.visible = near < INF
	if alert.visible:
		alert.text = "Une résurrection est en cours à %d m — lumière blanche" % roundi(near)
