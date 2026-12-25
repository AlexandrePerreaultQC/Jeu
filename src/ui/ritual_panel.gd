extends VBoxContainer
## Jetons d'âmes et résurrection : compteur, invite devant l'église, barre du rituel et
## alerte quand un rituel a lieu tout près.

const ReviveRules := preload("res://src/game/revive_rules.gd")
const Language := preload("res://src/text/language.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Controls := preload("res://src/player/controls.gd")

const PALE := Color(0.92, 0.96, 1.0) ## la lumière des âmes

var souls_label: Label
var prompt: Label
var bar: ProgressBar
var alert: Label


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_constant_override("separation", 4)
	alert = _line(22, PALE)
	souls_label = _line(20, PALE)
	prompt = _line(22, MenuTheme.GOLD)
	bar = MenuTheme.bar(PALE, Vector2(360, 14))
	bar.max_value = ReviveRules.SECONDS
	bar.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	add_child(bar)


func _line(size: int, color: Color) -> Label:
	var label := MenuTheme.label(size, color)
	label.add_theme_stylebox_override("normal", MenuTheme.panel())
	label.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	add_child(label)
	return label


## « team » : partie en équipes ; « missing » : un allié est à terre.
func show_state(me: Dictionary, rituals: Array, p: Vector3, team: bool, missing: bool) -> void:
	var souls: int = me.get("souls", 0)
	var rite: float = me.get("ritual", -1.0)
	souls_label.visible = team and me.alive and (souls > 0 or missing)
	souls_label.text = Language.t("Jetons d'âmes : %d / %d") % [souls, ReviveRules.SOULS]
	var text := ""
	if rite >= 0.0:
		text = Language.t("Résurrection dans %d s — ne bougez pas") % ceili(rite)
	elif me.alive:
		match me.get("church", ""):
			"ready":
				text = Language.t("%s : rituel de résurrection (%d s, immobile)") % [Controls.label("interact"),
						roundi(ReviveRules.SECONDS)]
			"souls":
				text = Language.t("Il faut %d jetons d'âmes pour ramener un allié") % ReviveRules.SOULS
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
		alert.text = Language.t("Une résurrection est en cours à %d m — lumière blanche") % roundi(near)
