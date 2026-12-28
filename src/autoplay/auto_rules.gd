extends RefCounted
## Réglages des joueurs automatiques (docs/essai-reseau.md). Que des données.

const NetRules := preload("res://src/net/net_rules.gd")
const FinderRules := preload("res://src/net/finder_rules.gd")

const FLAG := "--joueurs-auto" ## après « -- » : le jeu lance des joueurs automatiques
## Par défaut, ce qu'un serveur accepte d'une même adresse (net_rules.gd) ; au-delà, il
## faut le lancer avec « --par-adresse=N » (docs/essai-reseau.md).
const DEFAULT_PLAYERS := NetRules.PER_ADDRESS
const MAX_PLAYERS := FinderRules.PER_ADDRESS_MAX
const MAX_FPS := 60
const SEND_S := 0.05           ## comme le jeu : 20 positions par seconde et par joueur
const CONNECT_EVERY_S := 0.4   ## entre deux connexions
const RECONNECT_S := 10.0      ## après une coupure
const RETRY_SEARCH_S := 5.0    ## groupe : un ami finit encore sa partie
const REPORT_EVERY_S := 10.0
const WATCH_STALE_S := 45.0    ## lanceur fermé (--veille) : on s'arrête

const PACE := 0.9              ## part de la vitesse permise : marge contre les refus
const RUN_SHARE := 0.35
const SIGHT := 35.0            ## mètres : adversaire poursuivi
const BEAST_SIGHT := 12.0
const LOOT_SIGHT := 40.0
const MIST_MARGIN := 0.85      ## au-delà de cette part du prochain rayon, rentrer
const HEAL_BELOW := 55.0
const PICK_EVERY_S := 0.8
const HOLD_S := Vector2(0.35, 1.1)  ## clic tenu : mêlée, arc
const PAUSE_S := 0.4                ## entre deux coups
const STUCK_S := 4.0
