extends RefCounted
## Une vraie partie hors ligne où je flâne dans un village, pour écouter les habitants :
## sert à tools/export_talk.gd et à tests/dialogue_test.gd.

const IslandData := preload("res://src/world/island_data.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const LocalLink := preload("res://src/net/local_link.gd")
const Rules := preload("res://src/game/rules.gd")
const Director := preload("res://src/dialogue/director.gd")

const PACE := 1.6      ## je flâne (m/s)
const WALK_FOR := 9.0  ## secondes de marche, puis une halte
const HALT_FOR := 7.0

var server := MatchServer.new()
var client := MatchClient.new()
var director := Director.new()
var village := {}
var at := Vector3.ZERO
var time := 0.0
var spent := 0 ## microsecondes passées à décider des paroles
var worst := 0
var _angle := 0.0


func setup(data: IslandData, tier: int, match_seed := 1) -> void:
	server.snapshot_ticks = 1
	server.start(data, match_seed, 1)
	client.setup(LocalLink.new(server, 1), data)
	client.update(0.0)
	for v in data.villages:
		if v.tier == tier:
			village = v
			break
	at = _spot(0.0)
	_place()
	director.setup(data, client, server.sim.ground)


func _spot(angle: float) -> Vector3:
	var ground := server.sim.ground
	for k in 20:
		var p: Vector2 = village.pos + Vector2.from_angle(angle) * (float(village.radius) * (0.55 - k * 0.025))
		if ground.is_free(p.x, p.y):
			return Vector3(p.x, ground.ground_y(p.x, p.y), p.y)
	return at


func _place() -> void:
	var me := server.sim.fighters[0]
	me.pos = at
	me.hp = 100.0 # on écoute, on ne meurt pas


## Un tic de jeu.
func step() -> void:
	time += Rules.TICK
	if fmod(time, WALK_FOR + HALT_FOR) < WALK_FOR:
		_angle += PACE * Rules.TICK / (float(village.radius) * 0.55)
		var next := _spot(_angle)
		at = at.move_toward(next, PACE * Rules.TICK)
		at.y = server.sim.ground.ground_y(at.x, at.z)
	_place()
	server.tick()
	client.update(Rules.TICK)
	var from := Time.get_ticks_usec()
	director.update(Rules.TICK, at, false)
	var took := Time.get_ticks_usec() - from
	spent += took
	worst = maxi(worst, took)
