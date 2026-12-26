extends Node
## Les gouttes d'eau des cavernes : à intervalles irréguliers, quelque part autour de celui
## qui écoute, sous la roche. L'écho est dans les enregistrements. Réglages : DRIPS
## (sound_catalog.gd).

const IslandData := preload("res://src/world/island_data.gd")
const Massif := preload("res://src/world/massif.gd")
const Catalog := preload("res://src/audio/sound_catalog.gd")
const SoundPlayer := preload("res://src/audio/sound_player.gd")

var _data: IslandData
var _player: SoundPlayer
var _rng := RandomNumberGenerator.new()
var _wait := 0.0


func setup(data: IslandData, player: SoundPlayer) -> void:
	_data = data
	_player = player
	_rng.randomize() # du son seulement : rien qui touche à la partie


func _process(delta: float) -> void:
	var set_up := Catalog.DRIPS
	_wait -= delta
	if _wait > 0.0:
		return
	if Massif.under_rock(_data, _player.listener) <= 0.0:
		_wait = set_up.check
		return
	_wait = _rng.randf_range(set_up.every[0], set_up.every[1])
	var spot: Variant = _spot()
	if spot != null:
		_player.play(set_up.sound, spot, _rng.randf_range(set_up.gain[0], set_up.gain[1]))


## Un point du sol de la caverne autour de l'auditeur, null si l'on n'en trouve pas.
func _spot() -> Variant:
	var set_up := Catalog.DRIPS
	for attempt in int(set_up.tries):
		var off := Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(set_up.around[0], set_up.around[1])
		var p := _player.listener + Vector3(off.x, 0.0, off.y)
		p.y = _data.height_at(p.x, p.z) + 0.1
		if Massif.under_rock(_data, p) > 0.0:
			return p
	return null
