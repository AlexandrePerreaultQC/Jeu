# Crédits et licences

## Dans le dépôt

Aucune ressource externe : ni image, ni modèle 3D, ni police, ni enregistrement sonore
(vérifié sur la liste des fichiers suivis : scripts, scène, shaders, réglages et textes).
Le seul fichier de son, `assets/music/intro.ogg`, sort de notre propre programme (ci-dessous).

- **Formes et textures** : maillages construits par le code (`src/world/`, `src/view/`),
  matières et ciel par les shaders de `shaders/`.
- **Sons** : synthétisés par le code (`src/audio/`), voir `sons.md`.
- **Airs** : des listes de notes dans `src/audio/tunes.gd`, notées comme composées pour
  ce jeu ; voir `musique.md`.
- **Musique de la vidéo d'intro** (`assets/music/intro.ogg`) : composée pour ce jeu et
  calculée par `tools/music/compose_intro.py`, sans échantillon ni morceau existant.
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

## Modèles et textures

`assets/style/` et `assets/decor/` : modèles et textures créés par code pour ce projet (`tools/blender/`), sans
ressource externe. Blender sert seulement d'outil.

## Ajouter une ressource

Seulement des ressources libres de droits : noter ici le fichier, son auteur, sa source et
sa licence.
