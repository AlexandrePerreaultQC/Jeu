extends RefCounted
## Catalogue des maisons où l'on entre. Tout ce qui les distingue est ici : pour en
## changer une ou en ajouter une sorte, il suffit de modifier ce tableau (et, pour une
## nouvelle sorte, de l'indiquer dans IslandGenerator.TIERS).
##
## size_min, size_max : longueur, hauteur des murs, profondeur (m)
## door_at, front, back, right, left : positions sur le mur, en part de sa demi-longueur
## furniture : [sorte, mur d'appui (x, z : -1, 0 ou 1), décalage depuis ce mur, taille]
## hearth_side : mur du feu (1 : fond, 3 : gauche) ; roof : pente du toit
## wall_colors, roof_colors : deux extrêmes entre lesquels chaque maison est tirée

const WOOD := Color(0.45, 0.29, 0.16)
const WOOD_DARK := Color(0.29, 0.18, 0.10)
const STONE_DARK := Color(0.50, 0.47, 0.45)

const HOMES := {
	"hut": {
		"size_min": Vector3(6.4, 2.8, 5.8), "size_max": Vector3(7.8, 2.8, 6.6),
		"wall": 0.25, "roof": 0.95, "overhang": 0.6, "post": 0.16, "beam": 0.09,
		"door_at": -0.25, "door_w": 1.5, "door_h": 2.2, "window_h": 0.8,
		"front": [0.55], "back": [], "right": [0.0], "left": [0.25],
		"plinth": false, "upper_windows": false, "hearth_side": 1,
		"wall_colors": [WOOD, Color(0.62, 0.47, 0.30)],
		"roof_colors": [Color(0.80, 0.63, 0.29), Color(0.64, 0.504, 0.232)],
		"trim": WOOD_DARK, "map_color": Color(0.60, 0.4725, 0.2175),
		"furniture": [
			["bed", Vector2(-1, -1), Vector2(0, 0), Vector3(2.1, 0.55, 1.0)],
			["hearth", Vector2(1, -1), Vector2(-1.3, 0), Vector3(1.1, 1.1, 0.7)],
			["barrel", Vector2(1, 1), Vector2(-0.75, -0.75), Vector3(0.7, 0.9, 0.7)],
		],
	},
	"house": {
		"size_min": Vector3(8.5, 3.2, 7.0), "size_max": Vector3(10.5, 4.2, 8.2),
		"wall": 0.3, "roof": 0.85, "overhang": 0.45, "post": 0.13, "beam": 0.13,
		"door_at": 0.0, "door_w": 1.6, "door_h": 2.4, "window_h": 0.95,
		"front": [-0.6, 0.6], "back": [-0.6], "right": [0.3], "left": [0.25],
		"plinth": true, "upper_windows": false, "hearth_side": 1,
		"wall_colors": [Color(0.91, 0.84, 0.68), Color(0.86, 0.69, 0.50)],
		"roof_colors": [Color(0.72, 0.31, 0.19), Color(0.55, 0.30, 0.22)],
		"trim": WOOD, "map_color": Color(0.72, 0.31, 0.19),
		"furniture": [
			["hearth", Vector2(1, -1), Vector2(-2.3, 0), Vector3(1.5, 1.3, 0.8)],
			["bed", Vector2(-1, -1), Vector2(0, 0), Vector3(1.1, 0.55, 2.1)],
			["table", Vector2(1, 0), Vector2(-1.0, -0.5), Vector3(1.0, 0.8, 1.8)],
			["chest", Vector2(-1, 1), Vector2(0, -0.7), Vector3(1.1, 0.6, 0.7)],
			["barrel", Vector2(1, 1), Vector2(-0.75, -0.75), Vector3(0.7, 0.9, 0.7)],
		],
	},
	"manor": {
		"size_min": Vector3(11.0, 5.5, 9.0), "size_max": Vector3(13.0, 7.5, 10.2),
		"wall": 0.45, "roof": 0.95, "overhang": 0.45, "post": 0.28, "beam": 0.13,
		"door_at": 0.0, "door_w": 2.0, "door_h": 2.8, "window_h": 1.3,
		"front": [-0.6, 0.6], "back": [-0.6, 0.0], "right": [0.0], "left": [],
		"plinth": true, "upper_windows": true, "hearth_side": 3,
		"wall_colors": [Color(0.80, 0.76, 0.66), Color(0.68, 0.68, 0.70)],
		"roof_colors": [Color(0.26, 0.31, 0.41), Color(0.34, 0.27, 0.38)],
		"trim": STONE_DARK, "map_color": Color(0.26, 0.31, 0.41),
		"furniture": [
			["hearth", Vector2(-1, 0), Vector2(0, -1.0), Vector3(0.9, 1.6, 2.0)],
			["table", Vector2(1, 0), Vector2(-1.2, -1.6), Vector3(1.2, 0.8, 3.2)],
			["bed", Vector2(-1, -1), Vector2(0, 0), Vector3(1.3, 0.6, 2.2)],
			["shelf", Vector2(1, -1), Vector2(-1.9, 0), Vector3(1.8, 2.1, 0.45)],
			["chest", Vector2(-1, 1), Vector2(0, -0.8), Vector3(1.2, 0.65, 0.8)],
			["barrel", Vector2(1, 1), Vector2(-0.8, -0.8), Vector3(0.75, 0.95, 0.75)],
		],
	},
}
