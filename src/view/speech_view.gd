extends CanvasLayer
## Les bulles des habitants : prénom, métier et réplique au-dessus de la tête. Les murs les
## masquent, le centre de l'écran (le viseur) reste libre, et elles s'effacent presque
## quand je me bats. La commande « talk » : bulles et voix, bulles seules, ou rien. Ce qui se dit est
## décidé par src/dialogue/director.gd.

const Controls := preload("res://src/player/controls.gd")
const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Director := preload("res://src/dialogue/director.gd")
const TalkRules := preload("res://src/dialogue/talk_rules.gd")
const TalkSettings := preload("res://src/dialogue/talk_settings.gd")
const VoiceRules := preload("res://src/dialogue/voice_rules.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")

## Une voix à faire entendre (src/audio/talk_voice.gd).
signal spoke(voice: Dictionary)

const LAYER := 0                     ## sous le HUD
const AIM_ZONE := Vector2(300, 240)  ## rectangle libre au centre de l'écran
const MARGIN := Vector2(16, 130)     ## bords réservés (boussole en haut, vie et armes en bas)
const HEAD_ROOM := 0.5               ## au-dessus de la tête
const GAP := 6.0
const WIDTH := 300.0
const SIGHT_EVERY := 0.1             ## secondes entre deux tests des murs
const FIGHT_FADE := 0.3              ## opacité des bulles pendant que je me bats
const FIGHT_SECONDS := 2.5
const TOAST_SECONDS := 2.0

const BACK := Color(0.97, 0.94, 0.84, 0.93)
const BACK_CRY := Color(1.0, 0.86, 0.76, 0.96)
const INK := Color(0.13, 0.10, 0.08)
const NAME_INK := Color(0.45, 0.27, 0.10)

var director := Director.new()
var mode := TalkSettings.DEFAULT ## clé de TalkSettings.MODES
var keep_saves := false          ## écrire le réglage : le jeu, pas un test

var _client: MatchClient
var _player: Node3D
var _creatures: CreaturesView
var _panels: Array[Dictionary] = [] ## {panel, name, text, style}
var _hidden := {}                ## numéro -> caché par un mur (au dernier test)
var _sight := 0.0
var _fighting := 0.0
var _toast: Label
var _toast_left := 0.0


func setup(data: IslandData, client: MatchClient, player: Node3D, creatures: CreaturesView) -> void:
	layer = LAYER
	_client = client
	_player = player
	_creatures = creatures
	director.setup(data, client)
	director.said.connect(_on_said)
	client.fighter_attacked.connect(func(id: int, _weapon: String) -> void:
		if id == client.my_id:
			_fighting = FIGHT_SECONDS)
	client.fighter_hurt.connect(func(id: int, by: int, _amount: float) -> void:
		if by > 0 and (id == client.my_id or by == client.my_id):
			_fighting = FIGHT_SECONDS)
	for k in TalkRules.MAX_BUBBLES:
		_panels.append(_build_panel())
	_toast = Label.new()
	_toast.add_theme_font_size_override("font_size", 22)
	_toast.add_theme_color_override("font_outline_color", Color.BLACK)
	_toast.add_theme_constant_override("outline_size", 6)
	_toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	_toast.position.y = 190.0
	_toast.visible = false
	add_child(_toast)


func _build_panel() -> Dictionary:
	var style := StyleBoxFlat.new()
	style.bg_color = BACK
	style.set_corner_radius_all(9)
	style.content_margin_left = 12
	style.content_margin_right = 12
	style.content_margin_top = 5
	style.content_margin_bottom = 7
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", style)
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.visible = false
	add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 0)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_child(box)
	var labels: Array[Label] = []
	for line: Array in [[15, NAME_INK], [20, INK]]:
		var label := Label.new()
		label.add_theme_font_size_override("font_size", line[0])
		label.add_theme_color_override("font_color", line[1])
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		box.add_child(label)
		labels.append(label)
	return {"panel": panel, "name": labels[0], "text": labels[1], "style": style}


## Les bulles à l'écran : {id, text, rect} (tests, images).
func shown() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for p in _panels:
		var panel: PanelContainer = p.panel
		if panel.visible:
			out.append({"id": panel.get_meta("id"), "text": (p.text as Label).text,
					"rect": panel.get_rect()})
	return out


func _on_said(bubble: Dictionary) -> void:
	if not TalkSettings.MODES[mode].voice:
		return
	if _client.creatures.has(bubble.id):
		spoke.emit({"id": bubble.id, "priority": bubble.priority, "syllables": bubble.syllables,
				"where": _voice_at.bind(bubble), "loud": _voice_gain.bind(bubble.cry)})


## D'où vient la voix de cette bulle ; INF quand elle doit se taire (bulle partie, voix
## coupées).
func _voice_at(bubble: Dictionary) -> Vector3:
	if not TalkSettings.MODES[mode].voice \
			or not director.bubbles.any(func(b: Dictionary) -> bool: return is_same(b, bubble)):
		return Vector3.INF
	return _client.creatures.get(bubble.id, {}).get("pos", Vector3.INF)


func _voice_gain(cry: bool) -> float:
	return VoiceRules.FIGHT_GAIN if _busy_hands() and not cry else 1.0


## Petit saut de la bulle (pixels) au départ de chaque syllabe ; rien pendant que je me bats.
func _bounce(bubble: Dictionary) -> float:
	if _busy_hands():
		return 0.0
	var time := director.since(bubble)
	for k in range(bubble.syllables.size() - 1, -1, -1):
		var age: float = time - float(bubble.syllables[k].at)
		if age >= 0.0:
			return VoiceRules.BOUNCE_PIXELS * sin(PI * minf(age / VoiceRules.BOUNCE_SECONDS, 1.0))
	return 0.0


func _unhandled_input(event: InputEvent) -> void:
	if Controls.hit(event, "talk"):
		mode = TalkSettings.next(mode)
		if keep_saves:
			TalkSettings.save_choice(mode)
		_toast.text = TalkSettings.label(mode)
		_toast_left = TOAST_SECONDS


func _process(delta: float) -> void:
	if _client == null or not is_instance_valid(_player) or not _player.is_inside_tree():
		return
	_toast_left -= delta
	_toast.visible = _toast_left > 0.0
	_fighting = maxf(_fighting - delta, 0.0)
	var camera := get_viewport().get_camera_3d()
	var alive: bool = _client.me.alive
	var at := _player.global_position
	if not alive and camera != null:
		at = camera.global_position + Vector3.DOWN * TalkRules.EYE
	director.update(delta, at, _player.get("crouching") == true)
	_sight -= delta
	var look := _sight <= 0.0
	if look:
		_sight = SIGHT_EVERY
	_turn_speakers()
	_layout(camera, look)


## Qui parle se tourne vers celui à qui il parle, et celui-ci vers lui.
func _turn_speakers() -> void:
	for b in director.bubbles:
		if b.target == Vector3.INF:
			continue
		if b.partner != 0:
			var other: Dictionary = _client.creatures.get(b.partner, {})
			var mine: Dictionary = _client.creatures.get(b.id, {})
			if not other.is_empty() and not mine.is_empty():
				_creatures.look_toward(b.id, other.pos)
				_creatures.look_toward(b.partner, mine.pos)
		elif _client.me.alive and not _client.me.get("hidden", false):
			_creatures.look_toward(b.id, _player.global_position)


func _busy_hands() -> bool:
	var me: Dictionary = _client.me
	return _fighting > 0.0 or me.get("draw", -1.0) >= 0.0 or me.get("guard", false) \
			or me.get("windup", 0.0) > 0.0


## Point de l'écran (unités de l'interface), INF derrière la caméra.
func _screen(camera: Camera3D, point: Vector3, size: Vector2) -> Vector2:
	var local := camera.global_transform.affine_inverse() * point
	if local.z > -camera.near:
		return Vector2.INF
	var clip := camera.get_camera_projection() * Vector4(local.x, local.y, local.z, 1.0)
	return (Vector2(clip.x, -clip.y) / clip.w * 0.5 + Vector2(0.5, 0.5)) * size


func _layout(camera: Camera3D, look: bool) -> void:
	var placed: Array[Rect2] = []
	var used := 0
	var size := (_panels[0].panel as Control).get_viewport_rect().size
	var aim := Rect2(size * 0.5 - AIM_ZONE * 0.5, AIM_ZONE)
	var busy := _busy_hands()
	# Les plus importantes se placent d'abord.
	var order := director.bubbles.duplicate()
	order.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.priority > b.priority)
	for b: Dictionary in order:
		if camera == null or not TalkSettings.MODES[mode].bubbles or used >= _panels.size():
			break
		var head := _creatures.head_of(b.id)
		if head == Vector3.INF:
			continue
		head += Vector3.UP * HEAD_ROOM
		if head.distance_to(camera.global_position) > (TalkRules.SHOW_CRY if b.cry else TalkRules.SHOW) \
				+ camera.global_position.distance_to(_player.global_position):
			continue
		if look or not _hidden.has(b.id):
			_hidden[b.id] = not director.ground.line_clear(camera.global_position, head)
		if _hidden[b.id]:
			continue
		var point := _screen(camera, head, size)
		if point == Vector2.INF or not Rect2(Vector2.ZERO, size).grow(-4.0).has_point(point):
			continue
		var p: Dictionary = _panels[used]
		var panel: PanelContainer = p.panel
		(p.name as Label).text = "%s, %s" % [b.name, b.trade]
		(p.text as Label).text = b.text
		(p.style as StyleBoxFlat).bg_color = BACK_CRY if b.cry else BACK
		panel.reset_size()
		var want := panel.get_combined_minimum_size()
		var rect := _place(Rect2(point - Vector2(want.x * 0.5, want.y), want), size, aim, placed)
		if rect.size == Vector2.ZERO:
			continue
		panel.position = rect.position + Vector2.UP * _bounce(b)
		panel.size = rect.size
		panel.modulate.a = FIGHT_FADE if busy and not b.cry else 1.0
		panel.visible = true
		panel.set_meta("id", b.id)
		placed.append(rect)
		used += 1
	for k in range(used, _panels.size()):
		(_panels[k].panel as Control).visible = false


## Dans l'écran, hors du viseur et des autres bulles : sinon plus haut. Vide : pas de place.
func _place(rect: Rect2, size: Vector2, aim: Rect2, placed: Array[Rect2]) -> Rect2:
	rect.position.x = clampf(rect.position.x, MARGIN.x, maxf(MARGIN.x, size.x - MARGIN.x - rect.size.x))
	rect.position.y = minf(rect.position.y, size.y - MARGIN.y - rect.size.y)
	for attempt in 6:
		var moved := false
		for other: Rect2 in placed + ([aim] as Array[Rect2]):
			if rect.intersects(other.grow(GAP * 0.5)):
				rect.position.y = other.position.y - rect.size.y - GAP
				moved = true
		if not moved:
			break
	if rect.position.y < MARGIN.y or rect.intersects(aim):
		return Rect2()
	return rect
