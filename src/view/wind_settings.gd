extends RefCounted
## Ce qu'on voit du vent de la montée du dragon (wind_view.gd). Quand et comment il souffle : WIND,
## dragon_catalog.gd. Les noms de « look » et des « tones » sont ceux des réglages de shaders/dragon_wind.gdshader.

## Combien : traits, flocons emportés, flocons qui flânent entre deux rafales, bouffées de la nuée de tête.
const COUNT := {"streak": 680, "flake": 1300, "idle": 420, "cloud": 46}
const BITS := 7             ## un trait est fait de tant de morceaux : il épouse la courbe du sentier
const RANGE := 260.0        ## plus loin de la montagne, on ne le voit plus (m)

## Vitesses (m/s) et tailles (m), au moins et au plus.
const LOOK := {
	"streak": Vector4(26.0, 38.0, 5.0, 9.0), "streak_wide": Vector2(0.03, 0.075),
	"flake": Vector4(18.0, 30.0, 0.02, 0.05), "idle": Vector4(1.2, 3.0, 0.025, 0.05),
	## La nuée : taille, traîne derrière le front (m), hauteur.
	"cloud": Vector4(1.3, 3.0, 16.0, 3.5),
	"half_way": 7.6, "high": 5.5,
}
const DRIFT_LIFT := 0.38    ## la nappe glisse à cette hauteur du sol (m), au-dessus du nez des marches
const DRIFT_ACROSS := 1.0   ## ses mailles, en travers et le long du sentier (m)
const DRIFT_PACE := 24.0

## Ce qu'il emporte sur chaque montagne. glow : part de sa couleur qui reste la nuit ; ribbons : les traits passent
## d'une couleur à l'autre en filant.
const TONES := {
	# La poussière et les feuilles de la colline endormie.
	"escalier": {"glow": 0.06, "ribbons": 0.0,
			"tone_a": Color(0.93, 0.89, 0.78, 0.50), "tone_b": Color(0.80, 0.80, 0.70, 0.42),
			"flake_a": Color(0.55, 0.52, 0.26, 0.95), "flake_b": Color(0.72, 0.50, 0.24, 0.95),
			"cloud_tone": Color(0.80, 0.75, 0.63, 0.34), "drift": Color(0.86, 0.81, 0.68, 0.62)},
	# La poudrerie du glacier.
	"glacier": {"glow": 0.10, "ribbons": 0.0,
			"tone_a": Color(0.96, 0.98, 1.0, 0.60), "tone_b": Color(0.50, 0.69, 0.90, 0.62), # bleuté : il se lit sur la neige
			"flake_a": Color(1.0, 1.0, 1.0, 1.0), "flake_b": Color(0.86, 0.94, 1.0, 0.95),
			"cloud_tone": Color(0.93, 0.97, 1.0, 0.42), "drift": Color(0.74, 0.86, 0.98, 0.72)},
	# Un pan d'aurore qui descend entre les orgues.
	"orgues": {"glow": 0.75, "ribbons": 1.0,
			"tone_a": Color(0.36, 0.95, 0.72, 0.55), "tone_b": Color(0.62, 0.50, 1.0, 0.55),
			"flake_a": Color(0.72, 1.0, 0.90, 0.95), "flake_b": Color(0.84, 0.78, 1.0, 0.95),
			"cloud_tone": Color(0.50, 0.86, 0.86, 0.26), "drift": Color(0.55, 0.90, 0.88, 0.50)},
}
## Clarté de ce qui ne luit pas, au cœur de la nuit (1 : comme en plein jour).
const NIGHT := 0.22
