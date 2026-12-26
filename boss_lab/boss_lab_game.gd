extends "res://src/main.gd"
## Le jeu, réduit à l'essai des boss. Enfant de boss_lab.gd et non scène principale : main.gd
## ne lit ni n'écrit alors aucune sauvegarde et ne cherche aucune mise à jour. Rien en ligne.

const Lab := preload("res://boss_lab/boss_lab_rules.gd")
const LabServer := preload("res://boss_lab/boss_lab_server.gd")
const LabMenu := preload("res://boss_lab/boss_lab_menu.gd")
const LabPanel := preload("res://boss_lab/boss_lab_panel.gd")

var lab_config := Lab.default_config()
var lab_menu: LabMenu
var lab_panel: LabPanel
var _fighting := false


func _ready() -> void:
	super._ready() # new_island() ne fait rien tant qu'aucun boss n'est choisi
	mode = Mode.OFFLINE # les options de la ligne de commande du jeu ne comptent pas ici
	training = false
	match_mode = Rules.DEFAULT_MODE
	Controls.load_saved() # les touches du joueur, lues seulement
	lab_menu = LabMenu.new()
	add_child(lab_menu)
	lab_menu.fight.connect(start_fight)
	_show_lab_menu()


func start_fight(config: Dictionary) -> void:
	if _thread != null:
		return
	lab_config = config
	lab_menu.visible = false
	_fighting = true
	new_island(Lab.ISLAND)


## Même île, combat refait à neuf.
func restart_fight() -> void:
	if _thread != null or not _fighting or data == null:
		return
	var island := data
	var map: Image = _map
	_drop_panel()
	_leave_island()
	_thread = Thread.new()
	_thread.start(func() -> Dictionary:
		return {"data": island, "map": map,
				"server": _host(island, _rng.randi_range(1, 999999), match_mode, "")})


func change_boss() -> void:
	if _thread != null:
		return
	_fighting = false
	_drop_panel()
	_leave_island()
	_show_lab_menu()


func _show_lab_menu() -> void:
	_loading.visible = false
	lab_menu.visible = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _drop_panel() -> void:
	if lab_panel != null:
		remove_child(lab_panel)
		lab_panel.queue_free()
		lab_panel = null


var _map: Image


func new_island(seed_value: int) -> void:
	if _fighting:
		super.new_island(seed_value)


func _host(island: IslandData, match_seed: int, rules_mode: String, _crowned: String,
		_humans := 1, _public_seed := 0) -> MatchServer:
	var host := LabServer.new()
	host.config = lab_config
	host.start(island, match_seed, 1, rules_mode)
	return host


func _show_island(island: IslandData, map: Image) -> void:
	_map = map
	super._show_island(island, map)
	var host := server as LabServer
	player.place(client.fix_pos + Vector3.UP * 0.3, host.look_at_start())
	_hud.restart_help = "{restart} : recommencer le combat"
	lab_panel = LabPanel.new()
	add_child(lab_panel)
	lab_panel.setup(host)
	lab_panel.again.connect(restart_fight)
	lab_panel.back.connect(change_boss)
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


## Pas de records, de défis ni de couronne.
func _follow_result() -> void:
	pass


func _restart_pressed() -> void:
	restart_fight()


func _process(delta: float) -> void:
	super._process(delta)
	if player != null and lab_panel != null and lab_panel.ended():
		player.input_blocked = true


# Rien en ligne, même demandé par la ligne de commande.
func join_game(_player_name: String, _address: String, _port := NetRules.DEFAULT_PORT,
		_code := "") -> void:
	pass


func host_game(_player_name: String, _port := NetRules.DEFAULT_PORT) -> void:
	pass


func _show_menu(_seed_value: int) -> void:
	_loading.visible = false
