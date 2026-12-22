extends Node3D
## La brume : mur cylindrique autour de la zone sûre, et voile d'écran quand on est dedans.

const MatchClient := preload("res://src/net/match_client.gd")
const MistShader := preload("res://shaders/mist.gdshader")

const SIDES := 192
const BOTTOM := -20.0
const TOP := 180.0

const VEIL := "shader_type canvas_item;
uniform float strength = 0.0;
void fragment() {
	float edge = smoothstep(0.15, 0.75, distance(UV, vec2(0.5)));
	float wave = 0.04 * sin(TIME * 1.4 + UV.x * 9.0 + UV.y * 5.0);
	COLOR = vec4(0.40, 0.28, 0.55, strength * (0.22 + 0.55 * edge + wave));
}"

var inside := false ## vrai quand le point de vue est dans la brume

var _client: MatchClient
var _wall: MeshInstance3D
var _veil: ColorRect
var _veil_material: ShaderMaterial
var _radius := 1000.0
var _strength := 0.0


func setup(client: MatchClient) -> void:
	_client = client
	_radius = client.mist.radius
	_wall = MeshInstance3D.new()
	_wall.mesh = _cylinder()
	_wall.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_wall)
	var layer := CanvasLayer.new()
	layer.layer = 0 # sous le HUD
	add_child(layer)
	_veil = ColorRect.new()
	_veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_veil.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var shader := Shader.new()
	shader.code = VEIL
	_veil_material = ShaderMaterial.new()
	_veil_material.shader = shader
	_veil.material = _veil_material
	_veil.visible = false
	layer.add_child(_veil)
	_update_wall()


## Appelé par MatchView avec la position du joueur.
func set_viewer(pos: Vector3) -> void:
	inside = Vector2(pos.x, pos.z).length() > _radius


func _process(delta: float) -> void:
	if _client == null:
		return
	var target: float = _client.mist.radius
	# Les instantanés arrivent 10 fois par seconde : on lisse le déplacement du mur.
	_radius = target if absf(target - _radius) > 20.0 else lerpf(_radius, target, minf(delta * 8.0, 1.0))
	_update_wall()
	_strength = move_toward(_strength, 1.0 if inside else 0.0, delta * 2.5)
	_veil.visible = _strength > 0.0
	_veil_material.set_shader_parameter("strength", _strength)


func _update_wall() -> void:
	var r := maxf(_radius, 0.5) # une échelle nulle n'est pas inversible
	_wall.scale = Vector3(r, 1.0, r)


static func _cylinder() -> ArrayMesh:
	var verts := PackedVector3Array()
	for k in SIDES:
		var a := Vector3(cos(k * TAU / SIDES), 0, sin(k * TAU / SIDES))
		var b := Vector3(cos((k + 1) * TAU / SIDES), 0, sin((k + 1) * TAU / SIDES))
		var low := Vector3(0, BOTTOM, 0)
		var high := Vector3(0, TOP, 0)
		verts.append_array(PackedVector3Array([a + low, b + low, b + high, a + low, b + high, a + high]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var material := ShaderMaterial.new()
	material.shader = MistShader
	material.set_shader_parameter("bottom", BOTTOM)
	material.set_shader_parameter("top", TOP)
	mesh.surface_set_material(0, material)
	return mesh
