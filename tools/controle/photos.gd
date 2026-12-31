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
