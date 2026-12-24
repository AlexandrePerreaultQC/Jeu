# Crédits et licences

## Dans le dépôt

Aucune ressource externe : ni image, ni modèle 3D, ni police, ni enregistrement sonore
(vérifié sur la liste des fichiers suivis : scripts, scène, shaders, réglages et textes).

- **Formes et textures** : maillages construits par le code (`src/world/`, `src/view/`),
  matières et ciel par les shaders de `shaders/`.
- **Sons** : synthétisés par le code (`src/audio/`), voir `sons.md`.
- **Airs** : des listes de notes dans `src/audio/tunes.gd`, notées comme composées pour
  ce jeu ; voir `musique.md`.
- **Textes** (interface, paroles des habitants) : écrits pour ce jeu, par des agents pour
  l'essentiel, comme le reste du code.

## Outils et moteur

- **Godot Engine 4.8** (https://godotengine.org), licence MIT. Il n'est pas dans le dépôt,
  mais il est inclus dans le jeu exporté.
- Le texte à l'écran utilise la police par défaut du moteur, fournie par Godot sous sa
  propre licence (SIL Open Font License).
- Une version distribuée du jeu doit joindre les mentions de licence de Godot et de ses
  composants : https://godotengine.org/license et `Engine.get_license_info()`. Ce n'est pas
  encore fait dans le jeu.

## Ajouter une ressource

Seulement des ressources libres de droits : noter ici le fichier, son auteur, sa source et
sa licence.
