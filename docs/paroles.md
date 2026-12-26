# Paroles des habitants

Fermiers, villageois, miliciens, soldats, colporteurs et riches marchands parlent : ils
saluent, causent entre eux, conseillent le calme, préviennent avant un vol, appellent au
troc, commentent le temps et la partie. Tout se passe chez le joueur, d'après ce que son
client sait déjà : rien de plus sur le réseau, le serveur et les bots n'en savent rien.

**B** (ou le bouton de l'écran de départ) : bulles et voix, bulles seules, coupées.

## Où changer quoi

| Pour changer | Fichier |
| --- | --- |
| Ce qu'ils disent, les conversations, les métiers | `src/dialogue/lines.gd` |
| Prénoms, caractères, voix | `src/dialogue/characters.gd` |
| Portées, délais, fréquence, nombre de bulles, priorité de chaque situation | `src/dialogue/talk_rules.gd` |
| Le réglage et sa touche | `src/dialogue/talk_settings.gd` |
| Qui parle et quand | `src/dialogue/director.gd` |
| Les bulles | `src/view/speech_view.gd` |
| La voix : syllabes, mélodie, émotions, volume, portée, nombre à la fois, rebond de la bulle | `src/dialogue/voice_rules.gd` |
| La suite de syllabes d'une réplique | `src/dialogue/voice.gd` |
| La lecture des voix | `src/audio/talk_voice.gd` |

## Ajouter une réplique

Une ligne dans `LINES`, sous la situation et le rôle (`any` : tous les rôles concernés).
Pour un caractère seulement : dans `TRAIT_LINES`. Une conversation : une entrée de
`CHATTER`, de 2 à 4 répliques dites l'un après l'autre ; sans `who` ni `with`, elle
revient aux gens qui se tutoient (`FAMILIAR`, sans les riches marchands).

Une réplique que la situation peut contredire (beau temps de nuit, château déjà ouvert) a
une entrée dans `WHEN` : ses conditions, définies dans `NEEDS` (`talk_rules.gd`) : `day`,
`dry`, `clear`, `gates_closed`. Une conversation se tait si l'une de ses répliques ne tient
pas. Les autres répliques ne nomment pas l'arme (elle peut être un arc) ni de monnaie.

Règles d'écriture : 56 signes au plus (`MAX_LENGTH`), rien qui s'accorde au genre de celui
qui parle (les prénoms sont mêlés), pas de vulgarité.

## Ajouter un caractère

Une entrée dans `TRAITS` (nom, hauteur de voix, débit, mélodie, entrain), et ses répliques
dans `TRAIT_LINES`.

## Ajouter une situation

Une entrée dans `SITUATIONS` (priorité, portée à laquelle l'habitant doit me percevoir,
rôles, `cry` si on peut la crier en courant), ses répliques dans `LINES`, et la ligne qui
la déclenche dans `director.gd`.

## Ajouter un habitant qui parle

Sa sorte dans `ROLES`, avec son rôle. Le rôle `rich` (bourgeois) n'a pas encore d'habitant
à lui : les riches marchands y puisent en plus de leurs répliques de métier.

## La voix

Un charabia sans mots : une douzaine de syllabes (son `talk` du catalogue, une variante
par syllabe), tirées de cris et de grognements enregistrés (`sons.md` ; sans fichier, la
synthèse), enchaînées selon la
réplique française, donc la même dans les deux langues. La bulle en est le sous-titre.
Le nombre de syllabes suit la longueur (14 au plus), la ponctuation fait les pauses, « ? »
fait monter la fin, « ! » rend plus fort et plus vif. Le caractère et le prénom donnent
hauteur et débit ; la situation donne l'émotion (`SITUATION_EMOTIONS`). Elle dure 2,6 s au
plus et finit avant la bulle. Deux voix à la fois, sous tous les autres sons : pas et
combat ne sont jamais remplacés par elle. Nouvelle situation émue : une ligne dans
`SITUATION_EMOTIONS`. Écouter :

    godot --headless --path . -s tools/export_talk.gd -- --wav=captures/voix

## Ce qui ne doit pas changer

- Seul mon personnage est interpellé, et seulement s'il est perçu comme par un témoin :
  pas caché, devant l'habitant ou tout près, sans mur ; accroupi, de deux fois plus près.
- Un avertissement de garde prévient avant le crime et ne change rien à la réputation. La
  nuit et le temps ne le raccourcissent pas. Devant le bien d'autrui, il porte aussi loin
  que la vue d'un témoin (`WITNESS_SIGHT`). Le vol passe avant l'arme (`WARNINGS`), et
  chaque sorte a ses propres délais.
- Le cri suit le crime : `theft` pour un vol, `assault` pour un coup ou un meurtre.
- Qui fuit ou se bat se tait ; seuls les cris (vol vu, joueur recherché) se disent en
  courant. Les morts, les bandits et la garnison du château ne disent rien.
- Le corps affiché se tourne de 60° au plus vers son interlocuteur (la tête fait le
  reste) : le vrai cap, celui qui juge les témoins, reste celui du serveur.
- Les remarques et les conversations sont tirées du numéro d'île, de la partie, de
  l'habitant et de l'heure : deux joueurs voisins lisent le plus souvent les mêmes. La
  mémoire anti-redite est propre à chacun, elles peuvent donc parfois différer.

## Essais

`tests/dialogue_test.gd`. Images : `tools/capture_talk.gd`. Trois minutes d'écoute dans un
village, en texte :

    godot --headless --path . -s tools/export_talk.gd -- --seed=1 --tier=2

## Taverne

Rôles `patron` et `musician` ; situations `music` (un joueur joue près de là) et `music_armed` (il joue avec une arme au dos).
