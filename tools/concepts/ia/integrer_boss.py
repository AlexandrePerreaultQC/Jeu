"""Met les boss 22 à 25 choisis par Alexandre dans les sources du jeu, allégés et sous leurs noms.

python sorcier/opus_1.py <copie du jeu> <modèles>/sorcier-1       (de même chevalier/, golem/, dragon/)
python butin/armes.py <copie du jeu> <modèles>/butin              (le butin qu'aucun ne porte déjà)
python butin/reliques.py <copie du jeu> <modèles>/reliques        (celui des boss 22.3, 23.1 et 25.1)
python integrer_boss.py <modèles> <copie du jeu> [familles…]
godot --headless --path <copie du jeu> -s tools/blender/graver.gd -- --seulement=<familles>

Une famille du jeu = un .glb et une image ; ses pièces portent son nom (« sorcier_menhirs_corps »).
"""
import os
import sys

from PIL import Image

import alleger
import projectiles

SIDE = 1024  # côté de l'image rangée dans les sources, celui du jeu (les modèles en ont une de 2048)

# Famille du jeu -> dossier et fichier du modèle, début du nom de ses pièces, triangles en tout, et
# ce qui garde plus de détail : (début du nom d'une matière ou boîte en mètres, part gardée, écart
# permis en mètres pour ce qui est fin).
MODELS = {
    'sorcier_menhirs': dict(source='sorcier-1/monstres', piece='sorcier', goal=16700,
                            keep=[('lueur', 0.9), ('derme_tete', 0.7), ('galet', 0.8), ('cuir_ceinture', 0.45, 0.003)]),
    'sorcier_corbeau': dict(source='sorcier-3/monstres', piece='sorcier', goal=17300,
                            keep=[(((-1, 1.93, -1), (1, 3, 1)), 0.62, 0.002), ('lueur', 1.0), ('os_masque', 0.75), ('galet', 0.6, 0.002)]),
    'chevalier_gisant': dict(source='chevalier-1/monstres', piece='chevalier', goal=16000,
                             keep=[('lueur_oeil', 1.0), ('lueur_vitrail', 1.0), ('lueur_felure', 0.6),
                                   (((-0.14, 1.52, -0.30), (0.14, 1.90, -0.02)), 0.85)]),
    'chevalier_ronces': dict(source='chevalier-2/monstres', piece='chevalier', goal=18000,
                             keep=[(((-1, 1.90, -1), (1, 3, 1)), 0.62, 0.002), ('lueur', 0.8),
                                   (((-0.14, 1.52, -0.30), (0.14, 1.90, -0.02)), 0.8)]),
    'chevalier_epees': dict(source='chevalier-3/monstres', piece='chevalier', goal=16500, keep=[('lueur', 0.7), ('metal_or_masque', 0.8)]),
    'golem_obsidienne': dict(source='golem-2/golem', piece='golem', goal=17000, keep=[('lueur_oeil', 1.0), ('metal_visage', 0.8)]),
    'dragon_roi': dict(source='dragon-1/dragon', piece='dragon', goal=19500, keep=[('lueur', 1.0), ('dent', 0.7), ('ecaille_tete', 0.7)]),
    'dragon_aurores': dict(source='dragon-2/dragon', piece='dragon', goal=19500, keep=[('lueur', 1.0), ('dent', 0.7), ('ecaille_tete', 0.7)]),
    'dragon_colline': dict(source='dragon-3/dragon', piece='dragon', goal=19500, keep=[('lueur', 1.0), ('dent', 0.7), ('ecaille_tete', 0.7)]),
    # Leurs épées ont leur nom à elles : « epee » est celle des joueurs.
    'epee_gisant': dict(source='chevalier-1/armes', piece='epee', goal=1500, side=512),
    'epee_ronces': dict(source='chevalier-2/armes', piece='epee', goal=1700, side=512),
    'epee_neuvieme': dict(source='chevalier-3/armes', piece='epee', goal=1500, side=512),
    # Les quatre pièces du butin (butin/armes.py) partagent une image.
    'butin': dict(source='butin/butin', piece='butin', goal=7000, keep=[('lueur_lave', 1.0), ('lueur_rune_ambre', 1.0), ('lueur', 0.8), ('roche', 1.0), ('verre_noir', 0.9), ('bois_ecorce', 1.0)]),
    # Les trois de butin/reliques.py aussi. Elles n'ont presque rien de trop : on n'ôte que l'invisible
    # et, dans la pierre, l'os et les plumes, ce qui part sans bouger la forme de plus d'un millimètre.
    'reliques': dict(source='reliques/reliques', piece='relique', goal=13000, keep=[
        ('roche', 0.75, 0.001), ('os_bec', 0.75, 0.001), ('plume', 0.75, 0.001), ('', 1.0)]),
}


def main(models, game, wanted):
    style = os.path.join(game, 'assets/style')
    for family, spec in MODELS.items():
        if wanted and family not in wanted:
            continue
        source = os.path.join(models, spec['source'])
        whole_model = pieces = alleger.load(source + '.glb')
        whole = sum(alleger.triangles(s) for s in pieces.values())
        # Un bras et une jambe plient : ce qu'ils cachent peut se montrer.
        pieces = {n: s if n.endswith(('_bras', '_jambe')) else alleger.seen(s) for n, s in pieces.items()}
        left = sum(alleger.triangles(s) for s in pieces.values())
        out, errors = {}, []
        for name, surfaces in pieces.items():
            if not name.startswith(spec['piece']):
                raise ValueError('pièce inattendue : %s' % name)
            out[family + name[len(spec['piece']):]] = alleger.lighten(
                surfaces, alleger.triangles(surfaces) * spec['goal'] / left, spec.get('keep', ()), errors)
        for thing, form in projectiles.THINGS.get(family, {}).items(): # ce que lancent ses attaques
            out['%s_%s' % (family, thing)] = projectiles.extract(whole_model, spec['piece'], form)
        alleger.save(os.path.join(style, family + '.glb'), out)
        side = spec.get('side', SIDE)
        Image.open(source + '.png').convert('RGB').resize((side, side), Image.LANCZOS).save(os.path.join(style, family + '.png'))
        print(family, whole, '->', left, 'visibles ->', sum(alleger.triangles(s) for s in out.values()),
              'écart %.1f mm' % (1000 * max(errors, default=0)), flush=True)


main(sys.argv[1], sys.argv[2], sys.argv[3:])
