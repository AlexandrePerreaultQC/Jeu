extends CanvasLayer
## Écran « Personnaliser », par-dessus l'écran de départ : une colonne pour le personnage,
## une pour la tenue et la monture, et un aperçu qui tourne : le personnage en entier, son visage
## ou le cheval, selon le choix touché. Les listes viennent de cosmetics.gd : rien à changer ici pour une entrée de plus.
## Touche P ou Échap pour fermer.

const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const AnimalView := preload("res://src/view/animal_view.gd")

signal changed(look: Dictionary)

const KEY := KEY_P
const BUTTON_TEXT := "P · Personnaliser"
const PREVIEW_HORSE := "horse"
const PREVIEW_SIZE := Vector2i(520, 560)
const RANDOM_TEXT := "Au hasard"
## Vues de l'aperçu : [position de la caméra, inclinaison, plateau montré (0 : personnage)].
const VIEWS := {"tout": [Vector3(0, 1.35, 5.0), -0.07, 0], "face": [Vector3(0, 1.62, 2.3), -0.03, 0],
		"cheval": [Vector3(0, 1.75, 7.0), -0.11, 1]}
const FACE_SLOTS: Array[String] = ["people", "skin", "head", "hair", "hair_color", "beard"]
const GLIDE := 8.0 ## vitesse du passage d'une vue à l'autre
const TURN := 0.6 ## radians par seconde

const BACK := MenuTheme.VEIL
const PANEL := MenuTheme.PANEL
const TEXT := MenuTheme.TEXT
const FADED := MenuTheme.FADED


## L'écu en grand, à côté de son nom.
class Escutcheon extends Control:
	var crest := ""

	func _draw() -> void:
		var entry: Dictionary = Cosmetics.CRESTS.get(crest, {})
		if not entry.has("shapes"):
			return
		var half := size * 0.5
		var place := func(shape: Array, grow: float, color: Color) -> void:
			var points := PackedVector2Array()
			for p: Vector2 in shape:
				points.append(half + Vector2(p.x, -p.y) * half * grow)
			draw_colored_polygon(points, color)
		place.call(Cosmetics.ESCUTCHEON, 1.0, Color(0.08, 0.06, 0.05))
		place.call(Cosmetics.ESCUTCHEON, 0.9, entry.field)
		for shape: Array in entry.shapes:
			place.call(shape, 0.76, entry.ink)


var look := Cosmetics.default_look()
var owned: Array = [] ## noms « unlock » possédés (cosmetics.gd) ; rien ne les donne encore

var _names := {} ## clé du choix -> Label
var _badge: Escutcheon
var _viewport: SubViewport
var _stands: Array[Node3D] = [] ## plateaux tournants
var _fighter: Node3D
var _horse: Node3D
var _camera: Camera3D
var _clock := 0.0
var _view := "tout"


func _init() -> void:
	layer = 9 # au-dessus de l'écran de départ, sous le chargement
	visible = false


func _ready() -> void:
	var back := ColorRect.new()
	back.color = BACK
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	back.mouse_filter = Control.MOUSE_FILTER_STOP
	back.theme = MenuTheme.theme()
	add_child(back)
	var centre := CenterContainer.new()
	centre.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	back.add_child(centre)
	var page := VBoxContainer.new()
	page.add_theme_constant_override("separation", 12)
	centre.add_child(MenuTheme.frame(page))
	var title := _label(page, MenuTheme.TITLE_FONT, TEXT)
	title.text = "Personnaliser"
	var note := _label(page, 18, FADED)
	note.text = "Seulement pour l'allure : aucun avantage au combat"
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 20)
	page.add_child(row)
	var columns: Array[VBoxContainer] = []
	for i in 2:
		var column := VBoxContainer.new()
		column.add_theme_constant_override("separation", 6)
		column.alignment = BoxContainer.ALIGNMENT_CENTER
		columns.append(column)
	row.add_child(columns[0])
	for slot in Cosmetics.SLOTS:
		_build_choice(columns[0 if slot.get("person", false) else 1], slot)
	_badge = Escutcheon.new()
	_badge.custom_minimum_size = Vector2(70, 84)
	_badge.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	columns[1].add_child(_badge)
	_build_preview(row)
	row.add_child(columns[1])
	var dice := Button.new()
	dice.text = RANDOM_TEXT
	dice.add_theme_font_size_override("font_size", 22)
	dice.focus_mode = Control.FOCUS_NONE
	dice.pressed.connect(shuffle)
	columns[0].add_child(dice)
	var shut := Button.new()
	shut.text = "P · Retour"
	shut.add_theme_font_size_override("font_size", MenuTheme.BUTTON_FONT)
	shut.custom_minimum_size = MenuTheme.BACK_SIZE
	shut.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	shut.focus_mode = Control.FOCUS_NONE
	shut.pressed.connect(close)
	page.add_child(shut)


func _label(parent: Control, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	parent.add_child(label)
	return label


func _build_choice(parent: Control, slot: Dictionary) -> void:
	var box := VBoxContainer.new()
	parent.add_child(box)
	box.add_theme_constant_override("separation", 0)
	box.visible = Cosmetics.offered(slot.table, owned).size() > 1 # rien à choisir : pas de ligne
	_label(box, 16, FADED).text = slot.title
	var line := HBoxContainer.new()
	box.add_child(line)
	for step: int in [-1, 1]:
		var button := Button.new()
		button.text = "◀" if step < 0 else "▶"
		button.add_theme_font_size_override("font_size", 20)
		button.custom_minimum_size = Vector2(44, 36)
		button.focus_mode = Control.FOCUS_NONE
		button.pressed.connect(cycle.bind(slot.key, step))
		line.add_child(button)
	var name_label := _label(line, 20, TEXT)
	name_label.custom_minimum_size = Vector2(210, 0)
	line.move_child(name_label, 1)
	_names[slot.key] = name_label


func _build_preview(parent: Control) -> void:
	var holder := SubViewportContainer.new()
	parent.add_child(holder)
	_viewport = SubViewport.new()
	_viewport.size = PREVIEW_SIZE
	_viewport.own_world_3d = true
	_viewport.msaa_3d = Viewport.MSAA_4X
	holder.add_child(_viewport)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = PANEL
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.75, 0.78, 0.85)
	env.ambient_light_energy = 0.7
	var world := WorldEnvironment.new()
	world.environment = env
	_viewport.add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-35, 30, 0)
	_viewport.add_child(sun)
	_camera = Camera3D.new()
	_camera.fov = 30.0
	_camera.position = VIEWS[_view][0]
	_camera.rotation.x = VIEWS[_view][1]
	_viewport.add_child(_camera)
	for i in 2: # le personnage, puis le cheval, à la même place
		var stand := Node3D.new()
		_viewport.add_child(stand)
		_stands.append(stand)


func open(current: Dictionary) -> void:
	look = Cosmetics.allowed(current, owned)
	visible = true
	_view = "tout"
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	if _fighter == null:
		_fighter = FighterView.new()
		_stands[0].add_child(_fighter)
		_fighter.setup({"id": 1, "pos": Vector3.ZERO, "heading": PI, "weapon": "fists",
				"armor": 0, "shield": 0, "look": Cosmetics.encode(look)})
		_horse = AnimalView.new()
		_stands[1].add_child(_horse)
		_horse.setup({"id": 0, "kind": PREVIEW_HORSE, "pos": Vector3.ZERO, "heading": PI * 0.6,
				"speed": 0.0})
	_show_look()
	get_parent().move_child(self, -1) # reçoit les touches avant le reste


func close() -> void:
	visible = false
	if _viewport != null:
		_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED


## Choix suivant (step 1) ou précédent (-1) d'une des listes.
func cycle(key: String, step: int) -> void:
	for slot in Cosmetics.SLOTS:
		if slot.key == key:
			var keys := Cosmetics.offered(slot.table, owned)
			look[key] = keys[posmod(keys.find(look[key]) + step, keys.size())]
	_view = "face" if key in FACE_SLOTS else ("cheval" if key == "horse" else "tout")
	_show_look()
	changed.emit(look.duplicate())


## Tous les choix au hasard.
func shuffle() -> void:
	look = Cosmetics.random_look(randi(), 0)
	_view = "tout"
	_show_look()
	changed.emit(look.duplicate())


func _show_look() -> void:
	for slot in Cosmetics.SLOTS:
		_names[slot.key].text = slot.table[look[slot.key]].name
	_badge.crest = look.crest
	_badge.queue_redraw()
	_fighter.set_look(Cosmetics.encode(look))
	_horse.set_coat(look.horse)


func _process(delta: float) -> void:
	if not visible:
		return
	# De près, le visage reste tourné vers soi, à peine balancé.
	_clock += delta
	if _view == "face":
		_stands[0].rotation.y = lerp_angle(_stands[0].rotation.y, sin(_clock * 0.8) * 0.6, minf(1.0, GLIDE * delta))
	else:
		_stands[0].rotation.y += TURN * delta
	_stands[1].rotation.y += TURN * delta
	for i in _stands.size():
		_stands[i].visible = i == VIEWS[_view][2]
	_camera.position = _camera.position.lerp(VIEWS[_view][0], minf(1.0, GLIDE * delta))
	_camera.rotation.x = lerp_angle(_camera.rotation.x, VIEWS[_view][1], minf(1.0, GLIDE * delta))


## Ouvert, l'écran garde les touches pour lui : ni choix de mode, ni nouvelle partie.
func _input(event: InputEvent) -> void:
	if not visible or not event is InputEventKey:
		return
	if event.pressed and not event.echo and (event.physical_keycode == KEY
			or event.keycode == KEY or event.keycode == KEY_ESCAPE):
		close()
	get_viewport().set_input_as_handled()
