"""Refait en pleine qualité les propositions 1 à 38, dont il ne restait que la planche, et range chacune à côté d'elle en
.glb complet (garder.py) : habitants 1 à 10, soldats et bandits 11 à 20, les neuf trolls 21, bêtes et montures 26 à 38.

  python refaire.py <copie du jeu> <dossier des planches> <dossier de travail> <combien à la fois> [NN, NN-k…]

Une à cinq minutes et un à deux Go de mémoire par modèle. Un modèle déjà rangé n'est pas refait : on peut s'arrêter et
reprendre. Une bête et un troll sont rangés debout, à la taille du jeu ; une arme ou un bouclier a son propre fichier.
Les numéros 51 et suivants ont garder.py ; les boss 22 à 25 sont dans le jeu."""
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'betes'), os.path.join(HERE, 'pnj')]
import garder  # noqa: E402
from choix import BETES, CHOIX, TETES  # noqa: E402
from planche import FICHES  # noqa: E402

HABITANTS = range(1, 11)
GENS = {11: 'garde_chateau', 12: 'garde_convoi', 13: 'seigneur', 14: 'bandit', 15: 'chef_bandits', 16: 'naufrageur',
        17: 'maitre_naufrageur', 18: 'gobelin', 19: 'gobelin_archer', 20: 'chef_gobelin'}
TROLLS = ('opus', 'sonnet', 'fable')
WHOLE = ('corps', 'betes', 'monstres')                     # le fichier qui porte le nom du modèle tout court
CALLED = {'armes': 'massue'}
ZONES = {'': 0, 'metal': 7, 'lueur': 8}                    # leur image est déjà en couleurs : rien à teindre
SIZE, ARM, LEG = 2.55, (0.52, 1.35), (0.22, 0.70)          # le troll : boss_view.gd, SHAPES
LIMIT = 1500                                               # s : au-delà, le modèle est abandonné


def _at(x=0.0, y=0.0, side=1.0):
    return [SIZE * side, 0, 0, 0, 0, SIZE, 0, 0, 0, 0, SIZE, 0, SIZE * x * side, SIZE * y, 0, 1]


STANCE = [['troll_corps', 'corps', _at()]] + [['troll_' + limb, '%s_%s' % (limb, end), _at(*joint, side)]
                                              for limb, joint in (('bras', ARM), ('jambe', LEG)) for end, side in (('d', 1.0), ('g', -1.0))]


def works(game, out):
    """Chaque modèle : (nom, début du nom de son dossier, script et ses mots, titre et texte, fiches en plus)."""
    for n in HABITANTS:
        for k in (1, 2, 3):
            q = '%02d-%d' % (n, k)
            yield q, '%02d' % n, ['habitants/pnj_%02d.py' % n, str(k), os.path.join(out, q, 'corps')], (), {}
    for n, script in GENS.items():
        for k, how in enumerate(FICHES[n]['choix'], 1):
            q = '%d-%d' % (n, k)
            yield q, str(n), ['pnj/%s.py' % script, game, os.path.join(out, q), str(k)], (how['titre'], how['mots']), {'corps': {'paires': True}}
    for who in TROLLS:
        for k in (1, 2, 3):
            q, script = '21-%s-%d' % (who, k), 'troll/%s_%d.py' % (who, k)
            text = re.match(r'"""(.+?)\n\n', open(os.path.join(HERE, script), encoding='utf-8').read(), re.S).group(1)
            yield q, '21', [script, game, os.path.join(out, q)], ('Troll %d de %s' % (k, who.capitalize()), ' '.join(text.split())), {'monstres': {'stance': STANCE}}
    for q, told in {**CHOIX, **TETES}.items():
        n, name = int(q.split('.')[0]), q.replace('.', '-')
        yield name, '36-cheval-tetes' if q in TETES else str(n), ['betes/' + BETES[n][3], game, os.path.join(out, name), q], told, {}


def redo(job, sheets, out):
    name, folder, command, told, cards = job
    to = os.path.join(sheets, next(d for d in sorted(os.listdir(sheets)) if d == folder or re.match(folder + '-[a-z]', d)))
    if os.path.exists(os.path.join(to, name + '.glb')):
        return
    here, start, kept = os.path.join(out, name), time.time(), []
    os.makedirs(here, exist_ok=True)
    if not any(os.path.exists(os.path.join(here, w + '.glb')) for w in WHOLE):
        script = os.path.join(HERE, command[0])
        with open(here + '.log', 'w') as log:
            subprocess.run([sys.executable, script, *command[1:]], stdout=log, stderr=subprocess.STDOUT, cwd=os.path.dirname(script), timeout=LIMIT)
    for part in sorted(f[:-4] for f in os.listdir(here) if f.endswith('.glb')):
        source = os.path.join(here, part)
        card = json.load(open(source + '.json')) if os.path.exists(source + '.json') else {}
        with open(source + '.json', 'w') as f:
            json.dump({**card, 'zones': ZONES, **cards.get(part, {})}, f)
        kept.append(name + ('' if part in WHOLE else '-' + CALLED.get(part, part)) + '.glb')
        garder.keep(source, os.path.join(to, kept[-1]), {'numero': name, **dict(zip(('titre', 'texte'), told))})
    print('%s : %s, %d s' % (name, ' '.join(kept) or 'RATÉ, voir %s.log' % here, time.time() - start), flush=True)


def main(argv):
    game, sheets, out, many = argv[1:5]
    wanted = [j for j in works(game, out) if len(argv) < 6 or any(j[0] == w or j[0].startswith(w + '-') for w in argv[5:])]
    with ThreadPoolExecutor(int(many)) as crew:
        list(crew.map(lambda job: redo(job, sheets, out), wanted))
    print('fini', flush=True)


if __name__ == '__main__':
    main(sys.argv)
