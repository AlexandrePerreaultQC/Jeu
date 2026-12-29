extends RefCounted
## Jetons d'âmes et résurrection à l'église (docs/equipes.md). Que des données.

const SOULS := 3          ## jetons d'âmes dépensés par résurrection (mis en commun dans l'équipe)
const SECONDS := 25.0     ## durée du rituel
const REACH := 5.0        ## distance au parvis pour le commencer
const MOVE_LIMIT := 0.6   ## au-delà, on a bougé : le rituel s'arrête
const HP_SHARE := 0.5     ## vie de l'allié qui revient
const SEEN := 350.0       ## colonne de lumière et annonce, à cette distance au plus
const BELL_EVERY := 6.0   ## la cloche sonne pendant le rituel
const BOT_REACH := 250.0  ## un bot va à une église aussi proche, au plus
const BOT_HUNT := 70.0    ## un bot va troubler un rituel adverse aussi proche
const BOT_GUARD := 9.0    ## ennemi aussi près : le bot laisse le rituel et se bat
const SOUL_WORTH := 4.0   ## intérêt d'un jeton pour un bot qui fouille
const SOUL_PULL := 2.5    ## un jeton aussi proche se ramasse tout seul (au plus Rules.PICKUP_RANGE)
