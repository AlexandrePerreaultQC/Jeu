extends RefCounted
## Le côté joueur de la salle d'attente, hôte compris. Sert aussi de lien à MatchClient :
## les messages de la salle restent ici, ceux de la partie passent par poll().
## Ce que dit l'hôte est tout de même vérifié avant d'être affiché.

const NetRules := preload("res://src/net/net_rules.gd")
const Names := preload("res://src/net/names.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const Rules := preload("res://src/game/rules.gd")
const Isle := preload("res://src/net/isle.gd")

signal lobby_changed ## nouvelle liste (on est, ou on revient, dans la salle)


## Le lien d'une seule partie, pour son MatchClient : après un nouvel accueil, il se tait.
class MatchLink extends RefCounted:
	var _session: RefCounted
	var _game := 0

	func send(msg: Dictionary) -> void:
		if _session.game == _game:
			_session.send(msg)

	func poll() -> Array[Dictionary]:
		_session.update()
		var none: Array[Dictionary] = []
		return _session._take() if _session.game == _game else none

	func close() -> void:
		pass # la liaison reste à la salle


var players: Array[Dictionary] = [] ## {id, name, look}
var game := 0         ## numéro de la partie : augmente à chaque accueil
var me := -1          ## ma place dans « players »
var mode := Rules.DEFAULT_MODE
var fighters := Rules.FIGHTERS ## combattants réglés par l'hôte
var isle := {}        ## l'île de la prochaine partie (isle.gd), {} si inconnue
var in_match := false ## une partie est en cours pour moi
var refused := ""     ## raison du refus (NetRules.REFUSALS), "" sinon
var closed := false   ## l'hôte a fermé la salle
var lost := false     ## connexion impossible ou coupée
var lost_why := ""    ## précision sur l'échec, "" sinon
var secret := ""      ## secret du code d'invitation

var _link: RefCounted ## EnetLink, ou Room.HostLink
var _name := ""
var _look := ""
var _greeted := false
var _pending: Array[Dictionary] = []


func _init(link: RefCounted, name: String, look: String) -> void:
	_link = link
	_name = name
	_look = look


## Vrai quand la liaison est finie, quelle qu'en soit la raison.
func over() -> bool:
	return refused != "" or closed or lost


## Le départ est imminent : plus la peine de préparer la salle.
func about_to_start() -> bool:
	return false


## Numéros de mon équipe, moi compris, si la partie partait maintenant.
func team_ids() -> Array:
	return _block(players.map(func(p: Dictionary) -> int: return p.id))


## L'hôte forme les équipes dans l'ordre de la liste : le bloc où je suis, seul en solo.
func _block(ids: Array) -> Array:
	var size: int = Rules.MODES[mode].team_size
	var at := ids.find(players[me].id) if me >= 0 else -1
	if at < 0:
		return []
	at -= at % size
	return ids.slice(at, at + size)


## À appeler à chaque image.
func update() -> void:
	if _link == null:
		return
	if not _greeted and _link.is_open():
		_greeted = true
		_hello()
	for msg: Dictionary in _link.poll():
		_read(msg)
	if _link.failed:
		lost = true
		var why: Variant = _link.get("why")
		lost_why = why if typeof(why) == TYPE_STRING else ""


func set_profile(name: String, look: String) -> void:
	_name = name
	_look = look
	if _greeted:
		_hello()


func _hello() -> void:
	_link.send({"k": "hello", "v": NetRules.PROTOCOL, "name": _name.left(64), "look": _look,
			"key": secret})


func _read(msg: Dictionary) -> void:
	var kind: Variant = msg.get("k")
	if typeof(kind) != TYPE_STRING:
		return
	match kind:
		"lobby":
			_read_lobby(msg)
		"refused":
			var why: Variant = msg.get("why")
			refused = why if typeof(why) == TYPE_STRING and NetRules.REFUSALS.has(why) else "full"
		"closed":
			closed = true
		"welcome":
			in_match = true
			game += 1
			_pending = [msg]
		_:
			if in_match:
				_pending.append(msg)


func _read_lobby(msg: Dictionary) -> void:
	var names: Variant = msg.get("names")
	var looks: Variant = msg.get("looks")
	var you: Variant = msg.get("you")
	var wanted: Variant = msg.get("mode")
	var ids: Variant = msg.get("ids")
	if typeof(names) != TYPE_ARRAY or typeof(looks) != TYPE_ARRAY or typeof(you) != TYPE_INT \
			or names.size() != looks.size() or names.size() > NetRules.MAX_PLAYERS \
			or you < 0 or you >= names.size() \
			or typeof(ids) != TYPE_ARRAY or ids.size() != names.size() \
			or not ids.all(func(id: Variant) -> bool: return typeof(id) == TYPE_INT) \
			or typeof(wanted) != TYPE_STRING or not Rules.MODES.has(wanted):
		return
	players.clear()
	for k in names.size():
		players.append({"id": ids[k], "name": Names.clean(names[k]),
				"look": Cosmetics.encode(Cosmetics.decode(looks[k]))})
	me = you
	mode = wanted
	var count: Variant = msg.get("fighters")
	fighters = clampi(count, 2, Rules.FIGHTERS) if typeof(count) == TYPE_INT else Rules.FIGHTERS
	isle = Isle.clean(msg.get("isle"))
	in_match = false
	_pending.clear()
	lobby_changed.emit()


func send(msg: Dictionary) -> void:
	if _link != null:
		_link.send(msg)


## Les messages de la partie (pour MatchClient).
func poll() -> Array[Dictionary]:
	update()
	return _take()


func match_link() -> MatchLink:
	var link := MatchLink.new()
	link._session = self
	link._game = game
	return link


func _take() -> Array[Dictionary]:
	var out := _pending
	_pending = []
	return out


func close() -> void:
	if _link != null:
		_link.close()
		_link = null
