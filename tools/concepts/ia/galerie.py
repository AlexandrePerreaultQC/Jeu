"""Monte une page web de planches à choisir : un résumé en vignettes, puis chaque proposition en grand.
python galerie.py <dossier de sortie> "<titre des planches>" <module>:<dossier des planches> …
Le module est celui de l'élément (eNN_nom, avec son CHOIX et ses VUES) ; son dossier contient NN-choix.jpg (village/planche.py).
PYTHONPATH doit mener aux ateliers. La sortie (index.html et images/) se publie telle quelle ; relancer remplace tout."""
import html
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, 'village'), os.path.join(HERE, 'armes')]

from PIL import Image  # noqa: E402

import planche as P  # noqa: E402

TETE, LIGNE = 104, 62                    # hauteurs du bandeau de titre et de celui d'un choix (planche.board)
GRAND, VIGNETTE = 1800, 420              # largeurs des images de la page
STYLE = """
body{margin:0;background:#15181c;color:#ece6da;color-scheme:dark;font:17px/1.5 'Alegreya Sans',system-ui,sans-serif;overflow-x:clip}
*{box-sizing:border-box;min-width:0}html{scroll-padding-top:16px}
main{max-width:1240px;margin:auto;padding:clamp(20px,4vw,48px) 16px 64px}
h1,h2,h3{font-family:Grenze,'Alegreya Sans',serif;font-weight:600;line-height:1.08;margin:0;text-wrap:balance}
h1{font-size:clamp(32px,6vw,50px)}h2{font-size:clamp(27px,4.4vw,38px)}h3{font-size:clamp(21px,3vw,27px)}
p{margin:8px 0 0;max-width:68ch;color:#bdb7ab}img{display:block;width:100%;height:auto}a{color:inherit}
nav{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px 8px;margin-top:26px}
nav h2{grid-column:1/-1;font-size:21px;margin-top:6px}
nav a{display:block;text-decoration:none;background:#23272d}nav a:hover b,nav a:focus-visible b{background:#e07a4c}
b{display:inline-block;background:#c1633a;color:#fff;padding:3px 10px;font-weight:700}
section{margin-top:clamp(48px,7vw,84px)}
header{display:flex;gap:16px;align-items:end;justify-content:space-between}
figure{margin:0;flex:none;width:clamp(110px,18vw,180px)}figcaption{font-size:14px;color:#a7a196;margin-top:4px}
article{margin-top:28px;background:#23272d}article>div{padding:14px 16px}article h3{display:inline;margin-left:10px;vertical-align:middle}
button{all:unset;display:block;width:100%;cursor:zoom-in}button:focus-visible,a:focus-visible{outline:3px solid #ffb48e;outline-offset:2px}
dialog{border:0;padding:0;width:100vw;height:100dvh;max-width:none;max-height:none;background:#0d0f12;overflow:auto;cursor:zoom-out}
dialog img{width:1800px;max-width:none}
"""
SCRIPT = """
{ const vue = document.querySelector('dialog'), image = vue.querySelector('img');
  for (const b of document.querySelectorAll('button')) b.onclick = e => {
    const petite = b.firstElementChild, r = petite.getBoundingClientRect(), k = 1800 / r.width;
    image.src = petite.src; image.alt = petite.alt; vue.showModal();
    vue.scrollTo((e.clientX - r.left) * k - innerWidth / 2, (e.clientY - r.top) * k - innerHeight / 2); };
  vue.onclick = () => vue.close(); }
"""


def images(mod, dossier, sortie):
    """Une grande image et une vignette par choix, et ce que le jeu montre aujourd'hui."""
    n, choix = mod.CHOIX['numero'], sorted(mod.CHOIX['choix'])
    feuille = Image.open(os.path.join(dossier, '%d-choix.jpg' % n)).convert('RGB')
    rangs = mod.VUES['rangs']
    haut = LIGNE + sum(h + P.GAP for h, _ in rangs)
    for i, k in enumerate(choix):
        y = TETE + haut * i + LIGNE
        q = feuille.crop((0, y, feuille.width, y + haut - LIGNE - P.GAP))
        q.resize((GRAND, round(q.height * GRAND / q.width)), Image.LANCZOS).save(os.path.join(sortie, '%d-%d.jpg' % (n, k)), quality=86)
        _, x, large, hauteur, _, _ = next(iter(P.A.rangees(mod, k)))
        v = q.crop((x, 0, x + large, hauteur))
        v.resize((VIGNETTE, round(v.height * VIGNETTE / v.width)), Image.LANCZOS).save(os.path.join(sortie, '%d-%d-petite.jpg' % (n, k)), quality=84)
    feuille.crop((feuille.width - 200, 3, feuille.width - 4, 101)).resize((392, 196), Image.LANCZOS).save(os.path.join(sortie, '%d-actuel.jpg' % n), quality=88)
    return n, choix


def image(chemin, sortie, texte, tard=True):
    w, h = Image.open(os.path.join(sortie, chemin)).size
    return '<img src="%s" width="%d" height="%d" alt="%s"%s>' % (chemin, w, h, html.escape(texte), ' loading="lazy"' if tard else '')


def main(argv):
    sortie, titre = argv[1], argv[2]
    os.makedirs(os.path.join(sortie, 'images'), exist_ok=True)
    resume, pages = '', ''
    for un in argv[3:]:
        nom, dossier = un.split(':')
        mod = importlib.import_module(nom)
        n, choix = images(mod, dossier, os.path.join(sortie, 'images'))
        c = mod.CHOIX
        resume += '<h2>%d. %s</h2>' % (n, html.escape(c['element']))
        pages += '<section id="e%d"><header><h2>%d. %s</h2><figure>%s<figcaption>dans le jeu aujourd\'hui</figcaption></figure></header>' % (
            n, n, html.escape(c['element']), image('images/%d-actuel.jpg' % n, sortie, "Ce que le jeu montre aujourd'hui"))
        for k in choix:
            t, d = c['choix'][k]['titre'], c['choix'][k]['texte']
            resume += '<a href="#e%d-%d">%s<b>%d.%d</b></a>' % (n, k, image('images/%d-%d-petite.jpg' % (n, k), sortie, t, False), n, k)
            pages += '<article id="e%d-%d"><div><b>%d.%d</b><h3>%s</h3><p>%s</p></div><button aria-label="Agrandir %d.%d">%s</button></article>' % (
                n, k, n, k, html.escape(t), html.escape(d[0].upper() + d[1:] + '.'), n, k, image('images/%d-%d.jpg' % (n, k), sortie, '%d.%d, %s' % (n, k, t)))
        pages += '</section>'
    page = """<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>%s</title>
<meta name="claude:search" content="Planches de modèles 3D d'un jeu à comparer : trois propositions numérotées par élément, en vignettes puis en grandes images qu'on touche pour agrandir. Page sombre, en français, sorte de catalogue ou de galerie de concepts.">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Alegreya+Sans:wght@400;700&family=Grenze:wght@600&display=swap">
<style>%s</style></head><body><main><h1>%s</h1><p>Trois propositions par élément. Touchez une vignette pour aller à sa planche, puis la planche pour la voir en taille réelle. Répondez dans la discussion avec les numéros qui vous plaisent.</p>
<nav aria-label="Toutes les propositions">%s</nav>%s</main><dialog><img alt=""></dialog><script>%s</script></body></html>""" % (html.escape(titre), STYLE, html.escape(titre), resume, pages, SCRIPT)
    with open(os.path.join(sortie, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(page)
    poids = sum(os.path.getsize(os.path.join(r, x)) for r, _, fs in os.walk(sortie) for x in fs)
    print(sortie, '%d Ko' % (poids // 1024))


if __name__ == '__main__':
    main(sys.argv)
