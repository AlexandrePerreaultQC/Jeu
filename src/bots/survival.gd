extends RefCounted
## Règles de survie d'un bot. Chaque bot en suit une ou non, selon la « discipline » de son
## niveau (bot_levels.gd) : une chance par règle. bot_brain.gd demande keeps("règle").
##
## calm : au début, sans protection et tant qu'il reste à ramasser autour de lui, il ne cherche
## querelle à personne ; break : il rompt un duel qu'il est en train de perdre, une fois de
## temps en temps ;
## heal : il se soigne plus tôt et cherche des soins quand il n'en a plus ; guards : il ne se
## bat pas contre les gardes et ne vole pas sous leurs yeux. break et heal ne valent qu'en début
## de partie (BotBrain.BOLD_AFTER).

const RULES: Array[String] = ["calm", "break", "heal", "guards"]

const CROWD := 12          ## calm et break : seulement tant qu'il reste plus de vivants ;
                           ## ensuite il faut se battre
const CALM_GAP := 4.0       ## plus près, on ne l'évite plus
const CALM_SECONDS := 240.0 ## au-delà, plus le temps de se faire discret
const BREAK_HP := 70.0      ## sous cette vie…
const BREAK_BEHIND := 0.0   ## … et pas plus que l'autre, on rompt
const BREAK_SECONDS := 6.0  ## une rupture dure au plus…
const BREAK_AGAIN := 30.0   ## … et ne se répète pas avant
const HEAL_UNDER := 75.0    ## au calme, il se soigne sous cette vie
const SEEK_WORTH := 6.0     ## intérêt d'un soin au sol quand il n'en a aucun
const SEEK_REACH := 60.0    ## et il regarde plus loin

var _kept := {}


func setup(seed_value: int, discipline: float) -> void:
	var rng := RandomNumberGenerator.new() # à part : ne décale pas les autres tirages
	rng.seed = hash([seed_value, "survie"])
	_kept.clear()
	for rule in RULES:
		_kept[rule] = rng.randf() < discipline


func keeps(rule: String) -> bool:
	return _kept.get(rule, false)
