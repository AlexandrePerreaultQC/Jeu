extends RefCounted
## Quand et comment les habitants parlent. Les répliques sont dans lines.gd, les
## caractères dans characters.gd.

const Creatures := preload("res://src/creatures/creature_catalog.gd")

const MAX_LENGTH := 56          ## signes par réplique (tests/dialogue_test.gd)
const MAX_BUBBLES := 3          ## bulles à la fois, au plus

const THINK := 0.25             ## secondes entre deux occasions de parler
const HEAR := 24.0              ## au-delà, un habitant ne dit rien pour moi
const SHOW := 20.0              ## distance où une bulle se lit
const SHOW_CRY := 32.0          ## un cri se lit de plus loin
const TALK_SPEED := 5.0         ## plus vite, il court : il fuit ou poursuit
const BUSY_SECONDS := 8.0       ## après un coup donné ou reçu, il se tait
const EYE := 1.6

const BASE_SECONDS := 2.2       ## durée d'une bulle, plus PER_SIGN par signe
const PER_SIGN := 0.05
const PAUSE := 0.35             ## entre deux répliques d'une conversation

const RECENT := 48              ## répliques gardées en mémoire, qu'on ne redit pas
const RECENT_PER_SPEAKER := 6   ## de plus, chacun évite ses dernières
const REGREET := 180.0          ## ne redit pas bonjour tant que je reste dans les parages
const GREET_GAP := 5.0          ## entre deux saluts, quels qu'ils soient
const CALM_GAP := 30.0          ## entre deux conseils de calme, quel que soit le garde
const HAIL_AGAIN := 25.0        ## un marchand relance
const CALM_SHARE := 0.6         ## part des saluts d'un garde qui sont un conseil

## Conversations et remarques : chacun a une occasion tous les PERIOD s (décalées).
const PERIOD := 11.0
const AMBIENT_GAP := 3.5        ## entre deux débuts de remarque
const AMBIENT_CHANCE := 0.85    ## multiplié par l'entrain du caractère
const CHAT_PERIOD := 4.0        ## chacun cherche à causer à ce rythme
const CHAT_CHANCE := 0.6        ## multiplié par l'entrain du caractère
const CHAT_GAP := 18.0          ## entre deux conversations
const PARTNER := 14.0           ## distance pour causer
const PARTNER_LOST := 22.0      ## plus loin, la conversation tombe
const STANDING := 0.5           ## vitesse sous laquelle on s'arrête pour causer
const NIGHT := 0.6              ## part de nuit à partir de laquelle on en parle
const RAIN := 0.35
const MIST_NEAR := 70.0         ## distance au bord de la brume
const GATES_SECONDS := 60.0     ## on parle de l'ouverture pendant ce temps
const FIGHT_NEAR := 25.0        ## distance d'un combat dont on parle
const FIGHT_SECONDS := 8.0
const BEAST_NEAR := 16.0        ## bête féroce ou brigand à cette distance : peur
const TOPIC_SHARE := 0.55       ## part des remarques sur la nuit, la pluie... quand elles valent

## Ce qui me vise (distances en mètres).
const WARN_WEAPON := 7.0
const WARN_CHEST := Creatures.WITNESS_SIGHT ## on prévient d'aussi loin qu'un témoin voit voler
const OWNED_NEAR := 5.0         ## bien d'autrui au sol : « trop près »
const WARN_AGAIN := 40.0        ## le même garde ne répète pas le même avertissement plus tôt
const WARN_GAP := 12.0          ## entre deux avertissements de même sorte
## Les avertissements, du plus grave au moins grave.
const WARNINGS: Array[String] = ["warn_chest", "warn_weapon"]
const WANTED_GAP := 6.0
const FEAR_WEAPON := 4.0
const MUSIC_GAP := 14.0         ## entre deux remarques sur ma musique

## Situation -> priorité (la plus haute l'emporte quand les bulles sont prises), portée à
## laquelle l'habitant doit me percevoir, rôles concernés, et « cry » : un cri, permis
## même à qui court.
const ALL: Array[String] = ["farmer", "pauper", "villager", "militia", "soldier", "pedlar", "merchant", "rich",
		"patron", "musician"]
const GUARDS: Array[String] = ["militia", "soldier"]
const SELLERS: Array[String] = ["pedlar", "merchant"]
const SITUATIONS := {
	"theft": {"priority": 9, "range": 20.0, "roles": ALL, "cry": true},
	"assault": {"priority": 9, "range": 20.0, "roles": ALL, "cry": true},
	"wanted": {"priority": 8, "range": 16.0, "roles": ALL, "cry": true},
	"warn_chest": {"priority": 7, "range": WARN_CHEST, "roles": GUARDS},
	"warn_weapon": {"priority": 7, "range": WARN_WEAPON, "roles": GUARDS},
	"after_trade": {"priority": 6, "range": 8.0, "roles": SELLERS},
	"fear": {"priority": 5, "range": FEAR_WEAPON,
			"roles": ["farmer", "pauper", "villager", "pedlar", "merchant", "rich", "patron", "musician"]},
	"music_armed": {"priority": 4, "range": 14.0, "roles": ALL},
	"music": {"priority": 4, "range": 14.0, "roles": ALL},
	"crown": {"priority": 4, "range": 12.0, "roles": ALL},
	"mounted": {"priority": 4, "range": 12.0, "roles": ALL},
	"hail": {"priority": 4, "range": 14.0, "roles": SELLERS},
	"calm": {"priority": 3, "range": 11.0, "roles": GUARDS},
	"welcome": {"priority": 3, "range": 10.0, "roles": ALL},
	"fight": {"priority": 2, "range": 0.0, "roles": ALL},
	"gates": {"priority": 2, "range": 0.0, "roles": ALL},
	"mist": {"priority": 2, "range": 0.0, "roles": ALL},
	"rain": {"priority": 1, "range": 0.0, "roles": ALL},
	"night": {"priority": 1, "range": 0.0, "roles": ALL},
	"idle": {"priority": 0, "range": 0.0, "roles": ALL},
}
const CHATTER_PRIORITY := 1

## Conditions d'une réplique (Lines.WHEN) : nom -> [fait observé, valeur à ne pas dépasser].
## Faits : night, rain, fog (0 à 1, weather.gd) et gates (1 : portes du château ouvertes).
const NEEDS := {
	"day": ["night", 0.1],
	"dry": ["rain", 0.05],
	"clear": ["fog", 0.2],
	"gates_closed": ["gates", 0.0],
}
