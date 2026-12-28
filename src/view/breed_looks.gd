extends RefCounted
## Ce que l'image d'une race ne dit pas (src/creatures/breeds.gd) : les lumières qu'elle porte, et
## les couleurs de sa robe quand le cavalier peut en changer. Un modèle = une entrée ; sans entrée,
## une bête ordinaire.

## lights : vraies lumières, sans ombre. piece : pièce qui la porte (animal_view.gd) ; at : place dans
## le repère de cette pièce (m) ; range : portée (m) ; flicker : une flamme, qui danse ; halo : lueur
## qu'on voit autour d'elle, [rayon (m), force].
## own : ces lumières n'éclairent que les corps, la bête et les gens près d'elle, jamais le sol.
## glow : éclat de ce qui brille sur la bête (body.gdshader), 1,3 d'ordinaire.
## robe et crins : couleur moyenne de la robe et des crins peints (integrer.py la mesure), que les
## robes de cosmetics.gd remplacent en gardant leurs nuances ; hoof : hauteur de la corne des sabots
## (m, corne_sabot dans monture.py), qui n'est pas teinte.
const RUNES := Color(0.36, 1.0, 0.82)
const EMBER := Color(1.0, 0.44, 0.13)
const LOOKS := {
	"loup_enchaine": {"lights": [ # les runes de sa chaîne
			{"piece": "corps", "at": Vector3(0.0, 0.587, -0.64), "color": Color(1.0, 0.45, 0.14), "energy": 1.1, "range": 1.7}]},
	"ours_pierres": {"glow": 3.2, "own": true, "lights": [ # les runes de ses pierres, sur son dos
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
	"poney_colporteur": {"robe": Color(0.283, 0.198, 0.135), "crins": Color(0.355, 0.293, 0.212), "hoof": 0.096, "lights": [ # la lanterne de sa houlette
			{"piece": "corps", "at": Vector3(-0.579, 1.477, 0.305), "color": Color(1.0, 0.66, 0.3), "energy": 1.25, "range": 3.0, "flicker": true}]},
	"poney_mine": {"robe": Color(0.165, 0.140, 0.127), "crins": Color(0.103, 0.088, 0.083), "hoof": 0.099, "lights": [ # la lampe de son front
			{"piece": "tete", "at": Vector3(0.0, 0.317, -0.643), "color": Color(1.0, 0.74, 0.42), "energy": 1.7, "range": 4.2, "flicker": true}]},
	"cheval_labours": {"robe": Color(0.243, 0.235, 0.248), "crins": Color(0.113, 0.104, 0.112), "hoof": 0.128, "lights": [ # les lanternes de son collier
			{"piece": "corps", "at": Vector3(-0.474, 1.293, -0.61), "color": Color(1.0, 0.66, 0.3), "energy": 1.35, "range": 3.0, "flicker": true}]},
	"cheval_raid": {"robe": Color(0.289, 0.290, 0.301), "crins": Color(0.197, 0.189, 0.194), "hoof": 0.0995},
	"coursier_jarl": {"robe": Color(0.340, 0.261, 0.161), "crins": Color(0.365, 0.332, 0.268), "hoof": 0.082},
	"coursier_cimes": {"robe": Color(0.331, 0.271, 0.197), "crins": Color(0.186, 0.162, 0.135), "hoof": 0.087},
	"destrier_braise": {"robe": Color(0.117, 0.105, 0.104), "crins": Color(0.095, 0.083, 0.081), "hoof": 0.106, "glow": 2.2, "own": true, "lights": [ # le feu de ses crins et de ses lames
			{"piece": "tete", "at": Vector3(0.0, 0.60, -0.06), "color": EMBER, "energy": 2.2, "range": 1.0, "flicker": true, "halo": [0.75, 0.30]},
			{"piece": "corps", "at": Vector3(0.0, 1.18, -1.20), "color": EMBER, "energy": 2.6, "range": 1.05, "flicker": true},
			{"piece": "corps", "at": Vector3(0.52, 1.252, 0.552), "color": EMBER, "energy": 1.3, "range": 1.0, "flicker": true},
			{"piece": "corps", "at": Vector3(-0.52, 1.252, 0.552), "color": EMBER, "energy": 1.3, "range": 1.0, "flicker": true}]},
	"destrier_parade": {"robe": Color(0.228, 0.136, 0.086), "crins": Color(0.096, 0.081, 0.074), "hoof": 0.106},
}
const HaloShader := preload("res://shaders/carried_halo.gdshader")
## Au-delà, les lumières portées s'éteignent, sur le quart de cette distance (m).
const FADE := 32.0
const FLICKER := [[11.0, 0.14], [27.0, 0.08]] ## une flamme : [vitesse, part de l'éclat] de ses deux battements
const DIM := 0.02 ## sous cette obscurité, une lumière ne se verrait pas : elle est éteinte
const BODIES := 1 << 10 ## couche de rendu que les corps ont en plus de la première : la seule des lumières « own »

## Obscurité autour de la caméra, de 0 en plein jour à 1 la nuit ou sous la roche (ambience.gd) ;
## toujours 0 en affichage léger (« carried_lights » de display_settings.gd).
static var dark := 1.0


static func of(model: String) -> Dictionary:
	return LOOKS.get(model, {})


## Une lumière portée par ce nœud ; own : pour les corps seulement.
static func light(parent: Node3D, data: Dictionary, own := false) -> OmniLight3D:
	var lamp := OmniLight3D.new()
	lamp.position = data.at
	lamp.light_color = data.color
	lamp.light_specular = 0.0
	lamp.omni_range = data.range
	lamp.omni_attenuation = 1.3
	if own:
		lamp.light_cull_mask = BODIES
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


## L'éclat de cette lumière à cet instant ; life : ce qui en reste quand la bête meurt, de 1 à 0.
static func burn(lamp: OmniLight3D, data: Dictionary, clock: float, life := 1.0) -> void:
	lamp.visible = dark > DIM and life > 0.0
	if not lamp.visible:
		return
	var power := float(data.energy) * dark * life
	if data.get("flicker", false):
		var dance := 1.0
		for beat: Array in FLICKER:
			dance += float(beat[1]) * sin(clock * float(beat[0]))
		power *= dance
	lamp.light_energy = power
	if data.has("halo"):
		var paint := (lamp.get_child(0) as MeshInstance3D).material_override as ShaderMaterial
		paint.set_shader_parameter("power", power / float(data.energy) * float(data.halo[1]))
