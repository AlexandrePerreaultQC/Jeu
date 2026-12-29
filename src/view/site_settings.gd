extends RefCounted
## Feux, fumées, lanternes et reflets des lieux au modèle d'un seul tenant (site_view.gd). Leurs places viennent
## du modèle ; ici, ce qui se règle pour tous. Les portées et nombres qui dépendent du PC sont dans
## display_settings.gd (« site_lamps », « smoke_range », « light_range »).

## Éclat des lanternes selon la nuit de la météo (0 le jour, 1 la nuit) : [rien, plein].
const DUSK := [0.12, 0.55]

## Vraies lumières : portée d'où on les allume (m), part de leur force, part du reflet, chute.
const LAMP := {"reach": 75.0, "energy": 0.62, "specular": 0.2, "fall": 1.2}
const LAMPS_EVERY := 0.3   ## secondes entre deux choix des lumières les plus proches

## Halos et lueurs au sol, dessinés par lights_view.gd (sortes « site » de light_settings.gd).
const POOL := {"lift": 0.10, "high": 9.0, "spill": 1.25} ## au-dessus du sol ; trop haut pour l'éclairer ; débord d'un plancher

## Des halos serrés s'additionnent : chacun baisse d'autant pour chaque voisin que son rayon atteint. Sans cela,
## une veine de cristaux ne serait plus qu'une tache blanche.
const HALO_CROWD := 0.4

const FLAME := {"high": 2.6, "reach": 160.0}   ## hauteur du pan pour une taille de 1 ; vu jusque-là
const MIRROR := {"reach": 170.0, "steps": 15}  ## reflets des lanternes dans l'eau
