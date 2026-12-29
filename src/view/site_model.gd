extends RefCounted
## Les lieux au modèle fait d'un seul tenant (villages côtiers) : leurs pièces, recoupées par cases avec
## leurs formes lointaines, et les matières de leur famille en une image à couches. Rangés par
## tools/blender/graver_lieu.gd dans assets/decor/lieux. Repère d'un lieu : son centre au sol de la mer (y = 0
## au niveau de l'eau), x à droite, z vers la mer.
##
## Interface : prepare(name) déplie d'avance, build(parent, name) pose le modèle, fires(name) dit où sont ses
## feux et ses lanternes, set_night(night) allume ce qui luit, size_pictures(part) allège les images pour un PC
## modeste, samples() donne une case de chaque sorte. unpack(files) et paints(family) servent aussi aux objets
## du décor (prop_model.gd), rangés de la même façon.

const PackedMesh := preload("res://src/view/packed_mesh.gd")
const FOLDER := "res://assets/decor/lieux/%s.res"
const PAINTS := "matieres_"
## Matière de chaque sorte de case : vue d'un côté, des deux (toiles, herbes), à travers (filets).
const SHADERS := {"plein": preload("res://shaders/site.gdshader"), "mince": preload("res://shaders/site_thin.gdshader"),
		"filet": preload("res://shaders/site_net.gdshader")}
const LAYERS := 64         ## couches au plus (site_common.gdshaderinc)

static var _places := {}   ## nom -> {family, cells: [{mesh, sort, end}], fires}
static var _paints := {}   ## famille -> sorte -> matière
static var _part := 1.0    ## part de leur côté que gardent les images de matières


static func fires(name: String) -> Dictionary:
	return load(FOLDER % name).get_meta("feux")


## Déplie un lieu et ses matières, sur tous les cœurs : environ 0,3 s. Gardé pour toute la séance.
static func prepare(name: String) -> Dictionary:
	if _places.has(name):
		return _places[name]
	var file: Resource = load(FOLDER % name)
	var out: Dictionary = unpack([file])[0]
	out.fires = file.get_meta("feux")
	for cell: Dictionary in out.cells:
		cell.mesh = PackedMesh.build(cell.parts)
		cell.erase("parts")
	_places[name] = out
	return out


## Déplie ces fichiers, tous ensemble : pour chacun {family, cells: [{parts (PackedMesh.spread), sort, end}]}.
static func unpack(files: Array[Resource]) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var packed: Array[Resource] = []
	var cells: Array[Dictionary] = []
	for file in files:
		var mine: Array[Dictionary] = []
		for cell: Resource in file.get_meta("cases"):
			packed.append(cell)
			mine.append({"sort": cell.get_meta("sorte"), "end": cell.get_meta("fin")})
		cells.append_array(mine)
		out.append({"family": file.get_meta("famille"), "cells": mine})
	var parts: Array[Dictionary] = []
	parts.resize(packed.size())
	var task := WorkerThreadPool.add_group_task(func(k: int) -> void: parts[k] = PackedMesh.spread(packed[k]), packed.size(), -1, true)
	WorkerThreadPool.wait_for_group_task_completion(task)
	for k in cells.size():
		cells[k].parts = parts[k]
	return out


## Pose le lieu dans parent. Ses pièces portent des ombres, sauf les filets.
static func build(parent: Node3D, name: String) -> void:
	var place := prepare(name)
	var painted := paints(place.family)
	for cell: Dictionary in place.cells:
		var node := MeshInstance3D.new()
		node.mesh = cell.mesh
		node.material_override = painted[cell.sort]
		node.visibility_range_end = cell.end
		if cell.sort == "filet":
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(node)


## night : de 0 (jour) à 1 ; vitres, lanternes et verre brillent la nuit.
static func set_night(night: float) -> void:
	for family: Dictionary in _paints.values():
		for material: ShaderMaterial in family.values():
			material.set_shader_parameter("night", night)


## part : display_settings.gd, « place_pictures ». Les matières déjà faites changent sur place.
static func size_pictures(part: float) -> void:
	if part == _part:
		return
	_part = part
	for family: String in _paints:
		var pictures := _pictures(load(FOLDER % (PAINTS + family)))
		for material: ShaderMaterial in _paints[family].values():
			for key: String in pictures:
				material.set_shader_parameter(key, pictures[key])


## Une case de chaque sorte, parmi les lieux déjà dépliés : {mesh, paint}.
static func samples() -> Array[Dictionary]:
	var out := {}
	for place: Dictionary in _places.values():
		for cell: Dictionary in place.cells:
			out[place.family + cell.sort] = {"mesh": cell.mesh, "paint": paints(place.family)[cell.sort]}
	var list: Array[Dictionary] = []
	list.assign(out.values())
	return list


## Les matières d'une famille : une par sorte de pièce (SHADERS).
static func paints(family: String) -> Dictionary:
	if _paints.has(family):
		return _paints[family]
	var file: Resource = load(FOLDER % (PAINTS + family))
	var pictures := _pictures(file)
	var matter := PackedVector4Array()
	var shine := PackedVector4Array()
	var weave := PackedVector4Array()
	for p: Dictionary in file.get_meta("matieres"):
		matter.append(Vector4(p.rough, p.metal, p.spec, p.bump))
		shine.append(Vector4(p.glow[0], p.glow[1], p.cold, p.rim))
		weave.append(Vector4(1.0 / p.tile[0], 1.0 / p.tile[1], p.cut, p.through))
	for list: PackedVector4Array in [matter, shine, weave]:
		list.resize(LAYERS)
	var out := {}
	for sort: String in SHADERS:
		var m := ShaderMaterial.new()
		m.shader = SHADERS[sort]
		for key: String in pictures:
			m.set_shader_parameter(key, pictures[key])
		m.set_shader_parameter("matter", matter)
		m.set_shader_parameter("shine", shine)
		m.set_shader_parameter("weave", weave)
		out[sort] = m
	_paints[family] = out
	return out


static func _pictures(file: Resource) -> Dictionary:
	return {"skins": _layers(file.get_meta("couleurs"), Image.FORMAT_RGBA8),
			"reliefs": _layers(file.get_meta("reliefs"), Image.FORMAT_RGB8)}


static func _layers(packed: Array, format: Image.Format) -> Texture2DArray:
	var images: Array[Image] = []
	images.resize(packed.size())
	var side := 0
	var task := WorkerThreadPool.add_group_task(func(k: int) -> void:
		images[k] = Image.new()
		images[k].load_webp_from_buffer(packed[k]), packed.size(), -1, true)
	WorkerThreadPool.wait_for_group_task_completion(task)
	for image in images:
		side = maxi(side, int(image.get_width() * _part))
	task = WorkerThreadPool.add_group_task(func(k: int) -> void:
		images[k].convert(format)
		if images[k].get_width() != side:
			images[k].resize(side, side, Image.INTERPOLATE_BILINEAR)
		images[k].generate_mipmaps(), packed.size(), -1, true)
	WorkerThreadPool.wait_for_group_task_completion(task)
	var texture := Texture2DArray.new()
	texture.create_from_images(images)
	return texture
