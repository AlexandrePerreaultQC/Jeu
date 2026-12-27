extends SceneTree
## Apparence des pouvoirs : l'affichage à l'écran (docs/pouvoirs.md).
## godot --headless --path . -s tests/power_look_test.gd

const PowerRules := preload("res://src/powers/power_rules.gd")
const Looks := preload("res://src/powers/power_looks.gd")
const Icons := preload("res://src/ui/icons.gd")
const PowerPanel := preload("res://src/ui/power_panel.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

var _errors := ErrorCounter.new()
var _checks := 0
var _failures := 0
var _started := false


## _run attend des images : la fin est dite par quit().
func _process(_delta: float) -> bool:
	if not _started:
		_started = true
		_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	_test_data()
	await _test_panel()
	_check(_errors.count == 0, "%d erreur(s) de script ou du moteur" % _errors.count)
	print("RÉSUMÉ power_look_test : %d vérifications, %d échec(s)" % [_checks, _failures])
	quit(1 if _failures > 0 else 0)


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : %s" % message)


func _frames(count: int) -> void:
	for k in count:
		await process_frame


## Un pouvoir ajouté aux règles doit avoir son apparence et son icône.
func _test_data() -> void:
	for key: String in PowerRules.POWERS:
		_check(Looks.LOOKS.has(key), "sans apparence dans power_looks.gd : %s" % key)
		_check(Icons.has(key), "sans icône : %s" % key)


func _me(changes := {}) -> Dictionary:
	var me := {"alive": true, "power": "", "power_cd": 0.0, "sprint_left": 0.0, "cast_left": 0.0,
			"channel": -1.0, "stamina": 100.0}
	me.merge(changes, true)
	return me


## Les textes visibles du panneau, hors du coin où se tient le médaillon.
func _middle_texts(panel: PowerPanel) -> Array:
	return panel.find_children("*", "Label", true, false).filter(func(label: Label) -> bool:
		return label.is_visible_in_tree() and label.text != "" and not panel.held.is_ancestor_of(label))


func _test_panel() -> void:
	var panel := PowerPanel.new()
	panel.size = Vector2(1600, 900)
	root.add_child(panel)
	panel.show_state(_me(), "")
	_check(not panel.held.visible and not panel.card.visible, "sans pouvoir : quelque chose s'affiche")
	# Demande d'Alexandre (27 décembre) : plus de message de touche qui suit le joueur.
	for key: String in PowerRules.POWERS:
		for state: Dictionary in [{}, {"power_cd": 4.0}, {"stamina": 0.0}, {"sprint_left": 3.0, "power_cd": 17.0}]:
			var me := _me({"power": key})
			me.merge(state, true)
			panel.show_state(me, "")
			_check(panel.held.visible, "%s : pas de médaillon" % key)
			_check(_middle_texts(panel).is_empty(), "%s : un texte reste au milieu de l'écran" % key)
	await process_frame
	var corner := panel.held.get_global_rect()
	_check(corner.position.x > 900.0 and corner.position.y > 700.0, "médaillon hors du coin : %s" % corner)
	panel.show_state(_me({"power": "dash"}), "fire")
	_check(panel.card.visible, "autel à portée : pas d'invite")
	panel.show_state(_me({"power": "fire"}), "fire")
	_check(not panel.card.visible, "l'autel du pouvoir qu'on a déjà : invite inutile")
	panel.show_state(_me({"channel": 1.5}), "fire")
	_check(panel.card.visible, "prière : pas d'avancement")
	# L'annonce passe, puis laisse l'écran libre.
	panel.show_state(_me({"power": "fire"}), "")
	panel.gain("fire")
	await process_frame
	_check(not _middle_texts(panel).is_empty(), "pouvoir reçu : pas d'annonce")
	panel._process(PowerPanel.GIFT.come + PowerPanel.GIFT.stay + PowerPanel.GIFT.leave)
	await _frames(2)
	_check(_middle_texts(panel).is_empty(), "l'annonce d'un pouvoir reste à l'écran")
	panel.show_state(_me({"alive": false, "power": "fire"}), "fire")
	_check(not panel.held.visible and not panel.card.visible, "mort : le panneau reste")
	panel.queue_free()
	await process_frame
