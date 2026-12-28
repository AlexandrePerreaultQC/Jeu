extends RefCounted
## Réglages de la météorite et de son golem de magma (game/meteor.gd). Que des données ; le
## golem lui-même est la ligne « magma_golem » de creature_catalog.gd.

const BOSS := "magma_golem"

## Milieu de partie : jamais avant EARLIEST ; ensuite dès qu'il ne reste que ALIVE_SHARE des
## combattants, au plus tard à LATEST. Jamais après l'ouverture du château.
const EARLIEST := 150.0
const LATEST := 300.0
const ALIVE_SHARE := 0.6
const RETRY := 2.0            ## sans place libre : nouvel essai après ce temps

## La chute : vive, de très loin, visible de partout, et toujours esquivable : sa cible rougit
## dès l'annonce, le temps de sortir de « RADIUS » au pas depuis son centre (moins de 2 s). Sous
## ce rayon à l'impact, on meurt.
const FALL_SECONDS := 6.0
const RADIUS := 7.0

## La place visée, autour du plus grand tueur au moment où tout commence.
const NEAR := 20.0
const FAR := 45.0
const FARTHEST := 130.0       ## faute de place, on cherche jusque-là
const TRIES := 300
const CLEAR := 6.0            ## rien ne doit encombrer un disque de ce rayon
const DRY := 0.6              ## hauteur au-dessus de la mer
const LEVEL := 3.0            ## dénivelé toléré dans le disque
const EMPTY := 12.0           ## personne aussi près du point d'impact
const LAIR_GAP := 45.0        ## loin des repaires
const CASTLE_GAP := 25.0      ## et du château
const MIST_GAP := 15.0        ## à l'intérieur de la brume à venir
const WAKE := 3.5             ## il se relève du cratère pendant ce temps avant d'agir
