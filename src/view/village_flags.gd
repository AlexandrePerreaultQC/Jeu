extends Node3D
## Un fanion au vent sur le campanile de chaque village. Affichage seul, hors de portée.
## Le vent vient du temps qu'il fait (surface_settings.gd).

const IslandData := preload("res://src/world/island_data.gd")
const Alarm := preload("res://src/creatures/alarm.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const Surface := preload("res://src/view/surface_settings.gd")

const POLE_FROM := 0.9     ## au-dessus du battant de la cloche : le faîte du campanile
const POLE_HEIGHT := 1.9
const LENGTH := 1.6
const HEIGHT := 0.75
const SEEN := 260.0
const COLORS: Array[Color] = [Color(0.68, 0.10, 0.10), Color(0.12, 0.24, 0.55), Color(0.16, 0.42, 0.18),
		Color(0.80, 0.60, 0.10)]

const SHADER := """shader_type spatial;
render_mode cull_disabled;
uniform float wind = 0.3;
void vertex() {
	// UV.x : 0 au mât, 1 à la pointe.
	float t = TIME * (2.5 + 5.0 * wind) - UV.x * 5.0 + NODE_POSITION_WORLD.x;
	VERTEX.z += sin(t) * UV.x * (0.06 + 0.22 * wind);
	VERTEX.y -= UV.x * UV.x * 0.45 * (1.0 - wind);
}
void fragment() {
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 1.0;
}
"""

var material: ShaderMaterial


func setup(data: IslandData) -> void:
	var shader := Shader.new()
	shader.code = SHADER
	material = ShaderMaterial.new()
	material.shader = shader
	var wood := StandardMaterial3D.new()
	wood.albedo_color = Color(0.3, 0.2, 0.12)
	wood.roughness = 1.0
	var pole := MeshBuilder.new()
	pole.box(Transform3D.IDENTITY, Vector3(-0.04, 0, -0.04), Vector3(0.04, POLE_HEIGHT, 0.04), Color.WHITE)
	var pole_mesh := pole.mesh(wood)
	for village in data.villages.size():
		var at := Alarm.bell_pos(data, village) + Vector3.UP * POLE_FROM
		var post := MeshInstance3D.new()
		post.mesh = pole_mesh
		post.position = at
		post.visibility_range_end = SEEN
		post.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(post)
		var cloth := MeshInstance3D.new()
		cloth.mesh = _pennant(COLORS[village % COLORS.size()])
		cloth.material_override = material
		cloth.position = at + Vector3.UP * (POLE_HEIGHT - HEIGHT)
		cloth.visibility_range_end = SEEN
		cloth.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(cloth)


static func _pennant(color: Color) -> ArrayMesh:
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var parts := 8
	for k in parts:
		var a := float(k) / parts
		var b := float(k + 1) / parts
		var quad := [[a, 0.0], [b, 0.0], [b, 1.0], [a, 0.0], [b, 1.0], [a, 1.0]]
		for corner: Array in quad:
			var u: float = corner[0]
			var v: float = corner[1]
			# Une pointe : la hauteur se resserre vers le bout.
			var y := lerpf(HEIGHT * 0.5 * u * 0.8, HEIGHT - HEIGHT * 0.5 * u * 0.8, v)
			surface.set_color(color)
			surface.set_uv(Vector2(u, v))
			surface.set_normal(Vector3.BACK)
			surface.add_vertex(Vector3(0.04 + u * LENGTH, y, 0))
	return surface.commit()


func set_wind(cloud: float, rain: float) -> void:
	material.set_shader_parameter("wind", Surface.wind_strength({"cloud": cloud, "rain": rain}))
