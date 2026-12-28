# Autels de brume et pouvoirs

Demande d'Alexandre (26 décembre) : Bond du renard, Dash, Boule de feu, Sprint. Ensuite, le bond
est devenu le saut de tous : il reste trois pouvoirs.

## Règles

- Neuf autels sur l'île (trois par pouvoir), à la couleur de leur pouvoir : une lueur et
  une note les annoncent. La boule de feu est près du château, le Dash et le Sprint
  vers les côtes.
- Prier : E près de l'autel, puis 3 s immobile. Bouger, frapper ou être touché interrompt.
  L'autel dort ensuite 45 s.
- Un seul pouvoir à la fois ; en prendre un autre remplace l'ancien. La mort le fait perdre.

| Pouvoir | Touche | Effet | Coût | Recharge |
|---|---|---|---|---|
| Dash | Ctrl (ou F) | remplace la roulade : 0,2 s au lieu de 0,45, on réattaque plus vite | 12,5 d'endurance (moitié) | aucune |
| Sprint | F | 6 s de course 35 % plus rapide, sans fatigue | rien | 20 s |
| Boule de feu | F | incantation 0,8 s (marche lente), explosion de 3 m, 40 dégâts ; un bouclier l'arrête en partie | 35 | 8 s |

À la manette : RB + LT.

## Le grand saut (tout le monde)

La touche de saut fait l'ancien « bond du renard » : 5 m de haut, environ 13 m en mouvement
(sur place, on monte et retombe au même endroit). Il coûte 15 d'endurance ; sans ce souffle, on
ne fait qu'un petit saut. Un appui, un saut. Ni le rempart (11 m) ni la porte close ne se
franchissent. Les bots s'en servent pour fuir ou fondre sur un ennemi. Chiffres :
`Rules.JUMP` (`src/game/rules.gd`). Le client envoie l'intention « jump », le serveur paie et
accorde la hauteur. Protocole réseau 38.

L'eau freine qui y marche, roule ou chevauche, d'autant plus qu'elle est profonde (moitié de la
vitesse au plus) : `Rules.WADE`.

## Où changer quoi

| Quoi | Où |
|---|---|
| chiffres d'un pouvoir, nombre et zone des autels, durée de prière | `src/powers/power_rules.gd` |
| effets (serveur) | `src/powers/powers.gd` |
| placement des autels | `src/world/altar_plan.gd` |
| usage par les bots | `src/bots/power_use.gd` |
| apparence, panneau à l'écran | `src/view/power_view.gd`, `src/ui/power_panel.gd` |
| couper les autels | réglage de partie « Autels de brume » |

Test : `tests/powers_test.gd` (« pouvoirs » dans `tools/test.sh`). Le serveur décide de tout ;
il n'accepte la vitesse du Sprint que si le pouvoir a été accordé, et la hauteur du grand saut
que s'il l'a payé.
