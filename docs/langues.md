# Langues

Le jeu se lit en français ou en anglais : bouton « Langue » de l'écran de départ, ou
`-- --langue=en`. Le français est la langue du code ; il sert de clé aux traductions.

## Ajouter un texte

1. L'écrire en français dans le code ou les données, comme d'habitude.
2. S'il est composé (`%d`, `%s`, `{touche}`), le passer par `Language.t()` **avant** de le
   remplir : `Language.t("Vie : %d") % vie`. Un nom tiré d'une table aussi :
   `Language.t(Rules.WEAPONS[key].name)`. Un texte fixe donné à un Label ou à un Button est
   traduit tout seul.
3. Ajouter sa traduction dans `src/text/en/`, avec la phrase française exacte comme clé et
   les mêmes `%d` et `%s`, dans le même ordre.

| Fichier de `src/text/en/` | Textes |
| --- | --- |
| `interface.gd` | menus, écran de jeu, touches |
| `reseau.gd` | salle, invitation, connexion |
| `jeu.gd` | armes, objets, créatures, défis, tenues, statistiques, réglages |
| `entrainement.gd` | leçons |
| `paroles.gd` | répliques des habitants |

`tests/langue_test.gd` nomme chaque texte français qui n'a pas de traduction. Une chaîne qui
n'est jamais affichée (nom de nœud, journal du serveur) va dans son tableau `NOT_SHOWN`.

## À respecter

- Le serveur n'envoie jamais de phrase, seulement des clés : hôte et invités peuvent avoir
  chacun leur langue.
- Ne jamais comparer un texte traduit : comparer la clé (`"sword"`, pas « Épée »).
- Un nom choisi par un joueur n'est pas traduit : `auto_translate_mode` à
  `AUTO_TRANSLATE_MODE_DISABLED` sur le Label qui le montre seul.
- Nombres à virgule : `Language.decimal(valeur)`.

## Ajouter une langue

Une entrée dans `LANGUAGES` (`src/text/language.gd`) et ses tables.
