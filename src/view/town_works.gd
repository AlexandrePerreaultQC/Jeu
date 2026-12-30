extends RefCounted
## Les ouvrages des villes, en modèles assemblés sur le plan de la simulation : églises, beffrois, remparts et portes
## (tools/concepts/ia/batiments/ouvrages.py). b.work dit leur style : celui des villes moyennes ou des hautes villes
## (TownCatalog.WORKS). Un ouvrage de plus : une ligne dans MODELS, et dans pieces() s'il a plusieurs morceaux.

const DeckPlan := preload("res://src/world/deck_plan.gd")

## Sorte de bâtiment -> début du nom de son modèle.
const MODELS := {
	"church": "eglise",
	"belfry": "beffroi",
	"town_wall": "rempart",
	"town_tower": "tour",
	"gate_post": "pilier",
	"gate_leaf": "battant",
	"gate_wing": "courtine",
}
const WALL_SPLIT := "rempart_tour" ## le même pan, son parapet coupé là où une tour l'enjambe
const WALL_STAIR := "escalier"
const ARCH := "arche"
const ARCH_SPAN := 8.0      ## passage que franchit le modèle de l'arche (m) ; il s'étire un peu pour les plus larges
const WING := 1.945         ## longueur d'un morceau de courtine (m)
const DEEP := 4.0           ## la maçonnerie descend d'autant sous le sol
const SILL := 1.0           ## les battants aussi, sur un sol inégal


static func has(b: Dictionary) -> bool:
	return MODELS.has(b.kind)


## Les morceaux de cet ouvrage : [modèle, place dans son repère].
static func pieces(b: Dictionary) -> Array[Array]:
	var name := func(base: String) -> String: return "%s_%d" % [base, b.work]
	var base: String = MODELS[b.kind]
	var out: Array[Array] = []
	match b.kind:
		"town_wall":
			out.append([name.call(WALL_SPLIT if b.towered else base), Transform3D.IDENTITY])
			if b.stair:
				out.append([name.call(WALL_STAIR), Transform3D.IDENTITY])
		"gate_post":
			out.append([name.call(base), Transform3D.IDENTITY])
			if b.has("span"):
				out.append([name.call(ARCH), Transform3D(Basis.from_scale(Vector3(b.span / ARCH_SPAN, 1, 1)),
						Vector3((b.size.x + b.span) * 0.5, 0, 0))])
		"gate_wing":
			var count := maxi(roundi(b.size.x / WING), 1)
			var step: float = b.size.x / count
			for k in count:
				out.append([name.call(base), Transform3D(Basis.from_scale(Vector3(step / WING, 1, 1)),
						Vector3((k + 0.5) * step - b.size.x * 0.5, 0, 0))])
		_:
			out.append([name.call(base), Transform3D.IDENTITY])
	return out


## Hauteur de sa masse pleine ; le reste (galerie, parapets, tours) est dans DeckPlan.
static func solid_height(b: Dictionary) -> float:
	return b.walk if b.kind == "town_tower" else b.size.y
