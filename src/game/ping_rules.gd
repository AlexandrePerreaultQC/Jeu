extends RefCounted
## Repères d'équipe : que des données.

const SECONDS := 12.0     ## durée d'un repère
const COOLDOWN := 1.5     ## entre deux repères d'un même joueur
const RANGE := 300.0      ## visée au plus, depuis le joueur
const SLACK := 10.0       ## marge admise par l'hôte (caméra derrière le joueur)
const HEIGHT := 30.0      ## au-dessus du sol au plus (remparts, tours)
const FALLBACK := 60.0    ## visée dans le vide : on pose le repère aussi loin
const BOT_REACH := 250.0  ## un allié plus loin ne se dérange pas
const BOT_ARRIVE := 2.0   ## assez près de sa place : il attend là
const BOT_SPREAD := 0.8   ## part de la formation gardée autour du repère
const COLOR := Color(0.25, 0.9, 1.0)
