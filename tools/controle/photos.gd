extends "res://tools/capture_beauty.gd"
## Les photos et les temps d'image du contrôle : les vues de capture_beauty, sur les lieux de reglages.gd.
## Lancé par controle.gd, avec la même copie de ce fichier pour la version jugée et celle d'avant.

const Reglages := preload("res://tools/controle/reglages.gd")


func _tour() -> void:
	root.mode = Window.MODE_WINDOWED
	await _frames(3)
	root.size = Vector2i(int(Reglages.PHOTO_SIZE.get_slice("x", 0)), int(Reglages.PHOTO_SIZE.get_slice("x", 1)))
	await _frames(3)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	print("carte : ", RenderingServer.get_video_adapter_name())
	_only = PackedStringArray(Reglages.SHOTS)
	await super._tour()


func _view(shot: String, spot: Vector3, ahead: Vector3, pitch := -0.14, sky := {},
		indoors := false, move := true) -> void:
	if _wanted(shot):
		for f in _sim.fighters: # rangés hors de la zone, ils mourraient de la brume pendant les mesures
			f.hp = 100.0
		await _calm_wind()
	await super._view(shot, spot, ahead, pitch, sky, indoors, move)


## Remet à zéro l'horloge des shaders (TIME) : le vent, l'eau et le feu sont au même point dans les deux versions,
## quel que soit le temps de chargement.
func _calm_wind() -> void:
	const ROLLOVER := "rendering/limits/time/time_rollover_secs"
	var usual: Variant = ProjectSettings.get_setting(ROLLOVER, 3600.0)
	ProjectSettings.set_setting(ROLLOVER, 0.0001)
	RenderingServer.render_loop_enabled = true
	await process_frame
	await RenderingServer.frame_post_draw
	ProjectSettings.set_setting(ROLLOVER, usual)
