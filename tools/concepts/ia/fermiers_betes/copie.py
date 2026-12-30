"""Une copie du jeu où nos bêtes vivent, le temps des photos : le mouton y quitte sa maille faite par le code, le chien y
devient une bête à quatre pattes, avec le vrai mouvement du jeu (animal_view.gd). Le jeu lui-même n'est pas touché.
python copie.py <dossier de la copie>     (à faire une fois ; relancer remet la copie d'accord avec ces réglages)"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, '../../../..'))
BEFORE = '123f6d43'               # le jeu juste avant qu'elles y entrent : ses fichiers ont les lignes que main() change
MODELS = {'sheep': ['134-1', '134-2', '134-3'], 'dog': ['135-1-chien', '135-2-chien', '135-3-chien']}
## Le chien du jeu est une boîte : la même taille, en forme d'animal_view.gd. Lu aussi par e135_poules_chiens.py.
DOG = {'leg': 0.34, 'long': 0.78, 'wide': 0.28, 'deep': 0.26, 'hump': 0.02, 'neck': [0.13, 0.12], 'head': [0.18, 0.18, 0.22], 'snout': [0.09, 0.08, 0.15],
       'thick': 0.067, 'gait': 1.4, 'hop': 0.07, 'pastern': 0.05}
FLEX = {'sheep': '"sheep": {"muzzle": Vector2(0.055, -0.44), "tail": [Vector2(0.80, 0.50), Vector2(0.52, 0.58)],\n\t\t\t"rump": [Vector2(0.0, 1.0), 0.04, 0.02], "ears": [Vector2(0.155, -0.155), 0.10, 0.055]},',
        'dog': '"dog": {"muzzle": Vector2(0.07, -0.385), "tail": [Vector2(0.545, 0.375), Vector2(0.62, 0.58)],\n\t\t\t"rump": [Vector2(-0.2, 0.98), 0.03, 0.0]},'}
MANNERS = '"dog": ["wolf", {"tail": [0.35, 0.40, 0.45, 0.5], "neck": [0.10, -0.05, -0.20, -0.40]}],'


def edit(path, change):
    text = open(path, encoding='utf-8').read()
    new = change(text)
    if new != text:
        open(path, 'w', encoding='utf-8').write(new)


def main(copy):
    if not os.path.isdir(os.path.join(copy, '.git')):
        subprocess.check_call(['git', 'clone', '-q', '--shared', GAME, copy])
        subprocess.check_call(['git', '-C', copy, 'checkout', '-q', '--detach', BEFORE])
    if os.path.realpath(copy) == os.path.realpath(GAME):
        raise SystemExit('jamais sur le jeu lui-même')
    subprocess.check_call(['git', '-C', copy, 'checkout', '-q', '--', 'src'])
    src = lambda name: os.path.join(copy, 'src', name)
    shape = '\t"dog": {%s},\n' % ', '.join('"%s": %s' % (k, v) for k, v in DOG.items())
    edit(src('view/animal_view.gd'), lambda s: s.replace('"sheep": {"built": true, ', '"sheep": {').replace('const SHAPES := {\n', 'const SHAPES := {\n' + shape))
    edit(src('view/beast_flex.gd'), lambda s: re.sub(r'"sheep": \{"muzzle"[^\n]*\n', lambda m: FLEX['sheep'] + '\n\t' + FLEX['dog'] + '\n', s))
    edit(src('view/beast_manners.gd'), lambda s: s.replace('const LIKE := {\n', 'const LIKE := {\n\t' + MANNERS + '\n'))
    edit(src('creatures/breeds.gd'), lambda s: s.replace('const BREEDS := {\n', 'const BREEDS := {\n' + ''.join('\t"%s": [%s],\n' % (k, ', '.join('{"model": "%s"}' % m for m in v)) for k, v in MODELS.items())))
    link = os.path.join(copy, 'tools/concepts/ia/fermiers_betes')
    if not os.path.islink(link):
        os.symlink(HERE, link)
    print('copie prête :', copy)


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]))
