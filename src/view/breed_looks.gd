extends RefCounted
## Ce que l'image d'une race ne dit pas (src/creatures/breeds.gd) : les lumières qu'elle porte, et
## les couleurs de sa robe quand le cavalier peut en changer. Un modèle = une entrée ; sans entrée,
## une bête ordinaire.

## lights : vraies lumières, sans ombre. piece : pièce qui la porte (animal_view.gd) ; at : place dans
## le repère de cette pièce (m) ; range : portée (m) ; flicker : une flamme, qui danse ; halo : lueur
## qu'on voit autour d'elle, [rayon (m), force].
## glow : éclat de ce qui brille sur la bête (body.gdshader), 1,3 d'ordinaire.
## robe et crins : couleur moyenne de la robe et des crins peints (integrer.py la mesure), que les
## robes de cosmetics.gd remplacent en gardant leurs nuances ; hoof : hauteur de la corne des sabots
## (m, corne_sabot dans monture.py), qui n'est pas teinte.
const RUNES := Color(0.36, 1.0, 0.82)
const LOOKS := {
	"loup_enchaine": {"lights": [ # les runes de sa chaîne
			{"piece": "corps", "at": Vector3(0.0, 0.587, -0.64), "color": Color(1.0, 0.45, 0.14), "energy": 1.1, "range": 1.7}]},
	"ours_pierres": {"glow": 3.2, "lights": [ # les runes de ses pierres : elles éclairent son dos, jamais le sol
			{"piece": "corps", "at": Vector3(0.0, 1.90, -0.42), "color": RUNES, "energy": 3.5, "range": 1.1, "halo": [1.0, 0.32]},
			{"piece": "corps", "at": Vector3(0.0, 1.88, 0.24), "color": RUNES, "energy": 3.5, "range": 1.1, "halo": [1.0, 0.32]},
			{"piece": "corps", "at": Vector3(0.66, 1.78, -0.08), "color": RUNES, "energy": 1.6, "range": 0.95},
			{"piece": "corps", "at": Vector3(-0.66, 1.78, -0.08), "color": RUNES, "energy": 1.6, "range": 0.95}]},
	"chauve_vampire": {"lights": [ # son collier de rubis
			{"piece": "corps", "at": Vector3(0.0, -0.244, -0.232), "color": Color(1.0, 0.16, 0.12), "energy": 0.95, "range": 1.7}]},
	"chauve_veilleuse": {"lights": [ # les étoiles de ses ailes
			{"piece": "main_d", "at": Vector3(0.20, 0.03, 0.22), "color": Color(0.82, 0.36, 0.97), "energy": 1.1, "range": 1.8},
			{"piece": "main_g", "at": Vector3(-0.20, 0.03, 0.22), "color": Color(0.82, 0.36, 0.97), "energy": 1.1, "range": 1.8}]},
	"araignee_verre": {"lights": [ # son ventre de lanterne
			{"piece": "ventre", "at": Vector3(0.0, 0.5, 0.38), "color": Color(0.5, 0.95, 0.95), "energy": 1.6, "range": 2.6}]},
	"mere_oeufs": {"lights": [ # ses œufs d'ambre
			{"piece": "ventre", "at": Vector3(-0.56, 0.40, 0.40), "color": Color(1.0, 0.66, 0.26), "energy": 1.2, "range": 2.1},
			{"piece": "ventre", "at": Vector3(0.56, 0.40, 0.40), "color": Color(1.0, 0.66, 0.26), "energy": 1.2, "range": 2.1}]},
	"mere_voilee": {"lights": [ # ses sabliers rouges
			{"piece": "ventre", "at": Vector3(0.0, 0.69, 0.5), "color": Color(1.0, 0.16, 0.12), "energy": 1.6, "range": 2.2},
			{"piece": "ventre", "at": Vector3(0.0, -0.05, 0.46), "color": Color(1.0, 0.14, 0.12), "energy": 1.4, "range": 2.2}]},
	"mere_champignons": {"lights": [ # ses champignons
			{"piece": "ventre", "at": Vector3(0.0, 0.77, 0.38), "color": Color(0.4, 1.0, 0.72), "energy": 2.0, "range": 2.8},
			{"piece": "corps", "at": Vector3(0.0, 0.72, -0.34), "color": Color(0.4, 1.0, 0.74), "energy": 0.8, "range": 1.5}]},
	"poney_colporteur": {"robe": Color(0.278, 0.195, 0.133), "crins": Color(0.354, 0.292, 0.212), "hoof": 0.096, "lights": [ # la lanterne de sa houlette
			{"piece": "corps", "at": Vector3(-0.579, 1.477, 0.305), "color": Color(1.0, 0.66, 0.3), "energy": 1.25, "range": 3.0, "flicker": true}]},
	"poney_mine": {"robe": Color(0.162, 0.137, 0.125), "crins": Color(0.103, 0.088, 0.084), "hoof": 0.099, "lights": [ # la lampe de son front
			{"piece": "tete", "at": Vector3(0.0, 0.323, -0.649), "color": Color(1.0, 0.74, 0.42), "energy": 1.7, "range": 4.2, "flicker": true}]},
	"cheval_labours": {"robe": Color(0.244, 0.235, 0.246), "crins": Color(0.113, 0.104, 0.113), "hoof": 0.128, "lights": [ # les lanternes de son collier
			{"piece": "corps", "at": Vector3(-0.474, 1.293, -0.61), "color": Color(1.0, 0.66, 0.3), "energy": 1.35, "range": 3.0, "flicker": true}]},
	"cheval_raid": {"robe": Color(0.283, 0.283, 0.292), "crins": Color(0.196, 0.187, 0.192), "hoof": 0.0995},
}
const HaloShader := preload("res://shaders/carried_halo.gdshader")
## Au-delà, les lumières portées s'éteignent, sur le quart de cette distance (m).
const FADE := 32.0
const FLICKER := [[11.0, 0.14], [27.0, 0.08]] ## une flamme : [vitesse, part de l'éclat] de ses deux battements
const DIM := 0.02 ## sous cette obscurité, une lumière ne se verrait pas : elle est éteinte

## Obscurité autour de la caméra, de 0 en plein jour à 1 la nuit ou sous la roche (ambience.gd) ;
## toujours 0 en affichage léger (« carried_lights » de display_settings.gd).
static var dark := 1.0


static func of(model: String) -> Dictionary:
	return LOOKS.get(model, {})


## Une lumière portée par ce nœud.
static func light(parent: Node3D, data: Dictionary) -> OmniLight3D:
	var lamp := OmniLight3D.new()
	lamp.position = data.at
	lamp.light_color = data.color
	lamp.light_specular = 0.0
	lamp.omni_range = data.range
	lamp.omni_attenuation = 1.3
	lamp.distance_fade_enabled = true
	lamp.distance_fade_begin = FADE
	lamp.distance_fade_length = FADE * 0.25
	parent.add_child(lamp)
	if data.has("halo"):
		lamp.add_child(_halo(data))
	burn(lamp, data, 0.0)
	return lamp


static func _halo(data: Dictionary) -> MeshInstance3D:
	var disc := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * 2.0 * float(data.halo[0])
	disc.mesh = quad
	var paint := ShaderMaterial.new()
	paint.shader = HaloShader
	paint.set_shader_parameter("tint", data.color)
	paint.set_shader_parameter("fade", FADE)
	disc.material_override = paint
	disc.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return disc


## L'éclat de cette lumière à cet instant.
static func burn(lamp: OmniLight3D, data: Dictionary, clock: float) -> void:
	lamp.visible = dark > DIM
	if not lamp.visible:
		return
	var power := float(data.energy) * dark
	if data.get("flicker", false):
		var dance := 1.0
		for beat: Array in FLICKER:
			dance += float(beat[1]) * sin(clock * float(beat[0]))
		power *= dance
	lamp.light_energy = power
	if data.has("halo"):
		var paint := (lamp.get_child(0) as MeshInstance3D).material_override as ShaderMaterial
		paint.set_shader_parameter("power", power / float(data.energy) * float(data.halo[1]))
