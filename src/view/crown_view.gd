extends Node3D
## La couronne au-dessus d'une tête (138.2, assets/decor/objets/couronne.res). Grossit un peu avec la distance pour
## rester lisible de loin.

const PropModel := preload("res://src/view/prop_model.gd")

const MODEL := "couronne"
const HEIGHT := 2.08     ## base, au-dessus des pieds (par-dessus casques et chapeaux)
const OWN_HEIGHT := 1.82 ## la mienne, posée sur la capuche : elle ne cache pas le viseur
const OWN_SIZE := 0.8
const SEE := 260.0       ## au-delà, seul le repère de la boussole reste
const NEAR := 14.0       ## plus loin, elle grossit...
const MOST := 4.0        ## ... jusqu'à tant de fois

var size := 1.0          ## facteur de taille


func _init() -> void:
	position.y = HEIGHT
	for piece in PropModel.build(self, MODEL):
		piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		piece.visibility_range_end = SEE


func _process(_delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera != null:
		scale = Vector3.ONE * size * clampf(camera.global_position.distance_to(global_position) / NEAR, 1.0, MOST)
