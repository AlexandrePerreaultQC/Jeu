extends Node3D
## Un échantillon minuscule et immobile de chaque matière présente dans la scène, pour la préparation derrière
## l'écran de chargement (warmup.gd). La carte graphique prépare une matière la première fois qu'elle la
## dessine : sans cela, une simple corde à linge aperçue au bord d'un village figeait l'image une seconde au
## premier lancement.

const SIDE := 0.4 ## côté de chaque échantillon (m)


## scenery : où chercher ; spot : milieu de la planche d'échantillons, face à la caméra.
func setup(scenery: Node, spot: Vector3, facing: Basis) -> void:
	var seen := {}
	var copies: Array[GeometryInstance3D] = []
	for node: GeometryInstance3D in scenery.find_children("*", "GeometryInstance3D", true, false):
		var multi: MultiMesh = (node as MultiMeshInstance3D).multimesh if node is MultiMeshInstance3D else null
		var mesh: Mesh = (node as MeshInstance3D).mesh if node is MeshInstance3D else (multi.mesh if multi != null else null)
		if mesh == null or mesh.get_surface_count() == 0:
			continue
		var key := _key(node, mesh, multi)
		if not seen.has(key):
			seen[key] = true
			copies.append(_copy(node, mesh, multi))
	var across := ceili(sqrt(float(copies.size())))
	for k in copies.size():
		var copy := copies[k]
		add_child(copy)
		var box := copy.get_aabb()
		var small := SIDE / maxf(box.get_longest_axis_size(), 0.01)
		@warning_ignore("integer_division")
		var cell := Vector2(k % across, k / across) - Vector2.ONE * (across - 1) * 0.5
		copy.global_transform = Transform3D(Basis().scaled(Vector3.ONE * small),
				spot + facing * Vector3(cell.x * SIDE, cell.y * SIDE, 0.0) - box.get_center() * small)


## Ce qui demande une préparation à part : le nuanceur, ce que portent les points du modèle, seul ou répété.
static func _key(node: GeometryInstance3D, mesh: Mesh, multi: MultiMesh) -> Array:
	var key := [multi != null, multi != null and multi.use_colors, multi != null and multi.use_custom_data,
			node.cast_shadow, _look(node.material_override), _look(node.material_overlay)]
	for i in mesh.get_surface_count():
		key.append((mesh as ArrayMesh).surface_get_format(i) if mesh is ArrayMesh else -1)
		if node.material_override == null:
			var own: Material = (node as MeshInstance3D).get_surface_override_material(i) if node is MeshInstance3D else null
			key.append(_look(own if own != null else mesh.surface_get_material(i)))
	return key


## Deux matières au même nuanceur se préparent ensemble.
static func _look(material: Material) -> Variant:
	return (material as ShaderMaterial).shader if material is ShaderMaterial else material


static func _copy(node: GeometryInstance3D, mesh: Mesh, multi: MultiMesh) -> GeometryInstance3D:
	var copy: GeometryInstance3D
	if multi == null:
		var single := MeshInstance3D.new()
		single.mesh = mesh
		for i in mesh.get_surface_count():
			single.set_surface_override_material(i, (node as MeshInstance3D).get_surface_override_material(i))
		copy = single
	else:
		var one := MultiMesh.new()
		one.transform_format = MultiMesh.TRANSFORM_3D
		one.use_colors = multi.use_colors
		one.use_custom_data = multi.use_custom_data
		one.mesh = mesh
		one.instance_count = 1
		one.set_instance_transform(0, Transform3D.IDENTITY)
		if one.use_colors:
			one.set_instance_color(0, Color.WHITE)
		var many := MultiMeshInstance3D.new()
		many.multimesh = one
		copy = many
	copy.material_override = node.material_override
	copy.material_overlay = node.material_overlay
	copy.cast_shadow = node.cast_shadow
	return copy
