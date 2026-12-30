extends Node3D
## Les membres du groupe sur le pont du navire : chacun avec sa tenue et son nom, face à la
## caméra. Qui arrive sort de la cabine et rejoint sa place à pied ; qui part disparaît.
## N'affiche que la liste reçue du serveur : {id, name, look} par joueur (room_client.gd).

const FighterView := preload("res://src/view/fighter_view.gd")
const Names := preload("res://src/net/names.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Settings := preload("res://src/view/voyage/voyage_settings.gd")

signal dressed(look: String) ## ma tenue, à mon arrivée puis à chaque changement (Cosmetics.encode)

var _people := {} ## id -> {view, tag, look, at, goal}
var _started := false
var _my_look := "-" ## la dernière annoncée ; au début, aucune


## Places sur le pont, la meilleure d'abord : du premier rang au dernier, du milieu aux bords.
static func spots() -> Array[Vector3]:
	var out: Array[Vector3] = []
	for row in Settings.ROWS:
		var count: int = row[1]
		var places: Array[float] = []
		for k in count:
			places.append((k - (count - 1) * 0.5) * Settings.APART)
		places.sort_custom(func(a: float, b: float) -> bool:
			return absf(a) < absf(b) if not is_equal_approx(absf(a), absf(b)) else a < b)
		for along in places:
			out.append(Vector3(row[0], Settings.DECK, Settings.MIDDLE + along))
	return out


## Qui se montre : moi au milieu, puis mon équipe dans l'ordre d'arrivée, jamais les adversaires.
## team : ses numéros ; au-delà des places du pont, les derniers restent dans la liste écrite.
static func aboard(players: Array, me: int, team: Array) -> Array:
	var out: Array = []
	for k in players.size():
		if k == me:
			out.push_front(players[k])
		elif players[k].id in team:
			out.append(players[k])
	return out.slice(0, spots().size())


func show_crew(people: Array, my_id: int) -> void:
	var present := people.map(func(p: Dictionary) -> int: return p.id)
	for id: int in _people.keys():
		if not id in present:
			_people[id].view.queue_free()
			_people.erase(id)
	var places := spots()
	for k in people.size():
		var who: Dictionary = people[k]
		if not _people.has(who.id):
			_people[who.id] = _enter(who, places[k] if not _started else Settings.DOOR)
		var person: Dictionary = _people[who.id]
		person.goal = places[k]
		person.tag.position.y = Settings.NAME_HEIGHT + Settings.NAME_LIFT * _row_of(places[k])
		person.tag.text = Names.shown(who.name)
		person.tag.modulate = MenuTheme.GOLD if who.id == my_id else MenuTheme.TEXT
		if person.look != who.look:
			person.look = who.look
			person.view.set_look(who.look)
		if who.id == my_id and who.look != _my_look:
			_my_look = who.look
			dressed.emit(who.look)
	_started = _started or not people.is_empty()


static func _row_of(at: Vector3) -> int:
	for k in Settings.ROWS.size():
		if is_equal_approx(Settings.ROWS[k][0], at.x):
			return k
	return 0


func _enter(who: Dictionary, at: Vector3) -> Dictionary:
	var view := FighterView.new()
	view.delay = 0.0
	add_child(view)
	view.setup({"id": who.id, "pos": at, "heading": _facing(at), "speed": 0.0, "weapon": "fists", "look": who.look})
	var tag := Label3D.new()
	tag.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	tag.font_size = Settings.NAME_FONT
	tag.pixel_size = Settings.NAME_PIXEL
	tag.outline_size = 14
	tag.no_depth_test = true
	view.add_child(tag)
	return {"view": view, "tag": tag, "look": who.look, "at": at, "goal": at}


## Cap d'une personne tournée vers la caméra.
static func _facing(at: Vector3) -> float:
	var eye := Vector3(Settings.ROWS[0][0], 0.0, Settings.MIDDLE) + Settings.EYE
	return atan2(at.x - eye.x, at.z - eye.z)


func _process(delta: float) -> void:
	for person: Dictionary in _people.values():
		var way: Vector3 = person.goal - person.at
		var walking := way.length() > 0.02
		person.at = person.at.move_toward(person.goal, Settings.WALK * delta)
		person.view.apply({"pos": person.at, "speed": Settings.WALK if walking else 0.0, "weapon": "fists",
				"heading": atan2(-way.x, -way.z) if walking else _facing(person.at)})


## Du premier au dernier, le long du pont : [milieu, étendue] (m), pour cadrer tout le monde.
func span() -> Vector2:
	var low := INF
	var high := -INF
	for person: Dictionary in _people.values():
		low = minf(low, person.goal.z)
		high = maxf(high, person.goal.z)
	return Vector2((low + high) * 0.5, high - low) if low <= high else Vector2(Settings.MIDDLE, 0.0)


func count() -> int:
	return _people.size()
