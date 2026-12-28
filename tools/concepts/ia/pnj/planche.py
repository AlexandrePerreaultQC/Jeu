"""Planche de choix d'un PNJ : une rangée par proposition (de face, gros plan, de dos, en action, la
nuit avec ses lumières).

python planche.py <copie du jeu> <dossier des modèles> <numéro> <dossier de sortie> [monte]

Le dossier des modèles contient NN-k/corps.glb, arme.glb, bouclier.glb. « monte » garde les photos
déjà prises et ne refait que l'assemblage. Tout ce qui change d'un PNJ à l'autre est dans FICHES ;
instant : image du coup que l'on garde, marge_coup : place laissée autour de l'arme tendue."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'
INK, PAPER, STRIP, TAG = (236, 232, 222), (24, 26, 30), (38, 41, 47), (196, 106, 62)
CELL, HEAD, LINE, SHOT = (560, 622), 112, 60, 900
VIEWS = (('face', 'de face'), ('pres', 'gros plan'), ('dos', 'de dos'), ('coup', 'en action'), ('nuit', 'la nuit'))
LUNE = '1.0,2.1,1.5,4.6,1.0,0.45,0.60,1.0'          # contre-jour bleu, commun à toutes les nuits
TORCHE = '-1.0,1.75,-1.15,4.2,1.7,1.0,0.62,0.30'    # une torche hors du cadre

FICHES = {
    11: dict(nom='Garde du château', type='resident', kind='castle_guard', arme='sword', decor='piliers', choix=(
        dict(titre='Le gardien des braises', mots="Un feu brûle dans la cage de son casque et rougeoie derrière la grille de son plastron ; la tour de son écu s'allume.",
             bouclier=2, tete=1.66, rayon=0.40, lampes='0,1.95,-0.15,3.2,2.4,1.0,0.55,0.18;0,1.18,-0.45,2.2,1.2,1.0,0.48,0.14'),
        dict(titre='Le porte-herse', mots="Casque en herse, cuirasse de planches ferrées ; son bouclier est une vraie porte, avec judas et serrure, et son épée finit en clé.",
             bouclier=2, tete=1.58, rayon=0.36, lampes=TORCHE),
        dict(titre='La garde corbeau', mots="Casque à tête de corbeau aux yeux de grenat, collet de plumes noires, épaulières en ailes d'acier.",
             bouclier=2, tete=1.62, rayon=0.36, lampes=TORCHE + ';0,1.62,-0.45,1.6,0.7,1.0,0.16,0.12'))),
    12: dict(nom='Garde du convoi', type='resident', kind='convoy_guard', arme='spear', decor='troncs', instant=9, marge=1.12, marge_coup=0.78, choix=(
        dict(titre='Le vieux routier', mots="Un vétéran à la grosse moustache, la pipe au bec, sa marmite et sa couverture sur le dos ; une lanterne éclaire sa lance.",
             tete=1.60, rayon=0.34, lampes='-0.55,1.05,-0.55,3.4,2.4,1.0,0.66,0.30'),
        dict(titre='La muletière', mots="Elle mène les mules du convoi : fer à cheval au chapeau, collier d'attelage aux épaules, grelots, tresses et foulard rouge.",
             tete=1.60, rayon=0.38, lampes=TORCHE),
        dict(titre="L'éclaireur des neiges", mots="Il vient du nord gelé : lamelles de corne, col de loup, masque fendu contre l'éclat de la neige, pierre de givre qui luit.",
             tete=1.60, rayon=0.38, lampes='0,1.24,-0.50,2.8,1.9,0.42,0.86,1.0;-0.55,1.75,-0.35,2.2,0.9,0.42,0.86,1.0'))),
    13: dict(nom='Seigneur du château', type='resident', kind='lord', arme='lordblade', decor='piliers', instant=16, marge_coup=0.92, choix=(
        dict(titre='Le seigneur de la citadelle noire', mots="Il porte son château sur lui : couronne de fer noir à hautes lames, remparts aux épaules, façade forgée sur la cuirasse, et toutes les fenêtres s'allument.",
             tete=1.62, rayon=0.42, lampes='0,1.90,-0.42,2.8,1.6,1.0,0.80,0.36;0,1.20,-0.55,2.6,1.5,1.0,0.78,0.34'),
        dict(titre="Le roi au masque d'or", mots="Un côté du visage est brûlé, l'autre est un masque d'or fendu ; soleil ardent sur la poitrine, hermine, épée flamboyante.",
             tete=1.62, rayon=0.42, lampes='0,1.17,-0.50,3.0,2.2,1.0,0.56,0.18;-0.10,1.62,-0.42,1.6,0.8,1.0,0.50,0.16'),
        dict(titre='Le seigneur aux freux', mots="Grande cape de plumes noires, couronne de serres qui serre un grenat, et un freux bien vivant sur l'épaule.",
             tete=1.62, rayon=0.42, lampes=TORCHE + ';0,1.75,-0.45,2.0,1.0,1.0,0.14,0.10;0,1.20,-0.50,2.0,0.8,1.0,0.14,0.10'))),
    14: dict(nom='Bandit', type='resident', kind='bandit', arme='axe', decor='troncs', instant=2, choix=(
        dict(titre="L'embusqué", mots="Couvert de feuilles mortes et de boue, il guette au bord du sentier ; un pot de braises rougeoie à sa ceinture.",
             tete=1.60, rayon=0.36, lampes='0.42,0.98,-0.50,2.8,2.2,1.0,0.50,0.16;0.10,1.62,-0.75,1.6,0.6,1.0,0.60,0.30'),
        dict(titre='Le pilleur de tombes', mots="Haut-de-forme et crêpe noir volés à un croque-mort, colliers de perles, pioche de fossoyeur ; un crâne-lanterne luit à sa hanche.",
             tete=1.62, rayon=0.40, lampes='-0.36,0.86,-0.50,1.7,1.7,0.35,1.0,0.45;-0.9,1.7,-1.3,3.6,0.7,0.62,0.80,1.0'),
        dict(titre="L'échappé du gibet", mots="La corde encore au cou, un morceau de carcan sur la nuque, le V des voleurs au front ; il a gardé le fer rouge qui l'a marqué.",
             tete=1.60, rayon=0.38, lampes='0.42,0.72,-0.55,2.8,2.2,1.0,0.46,0.14;' + TORCHE))),
    15: dict(nom='Chef de bandits', type='resident', kind='bandit_chief', arme='sword', decor='troncs', instant=2, choix=(
        dict(titre='Dame Ronce', mots="Elle règne sur la forêt : auréole de ronces aux roses de braise, visage peint au jus de mûre, bouclier d'osier et de ronces, épée épineuse.",
             bouclier=1, tete=1.62, rayon=0.44, lampes='0,1.92,-0.40,2.6,1.4,1.0,0.48,0.20;-0.30,1.10,-0.75,2.2,1.2,1.0,0.46,0.18'),
        dict(titre='Le baron Suaire', mots="Il règne sur le cimetière : masque de crâne, couronne en grille de tombe, cierges allumés aux épaules, couvercle de cercueil pour bouclier.",
             bouclier=1, tete=1.62, rayon=0.44, lampes='0.42,1.66,-0.34,2.6,1.5,1.0,0.66,0.28;-0.42,1.66,-0.34,2.6,1.5,1.0,0.66,0.28;0.44,0.72,-0.38,1.1,0.5,0.35,1.0,0.45'),
        dict(titre='Maître Nœud', mots="Le bourreau du château a changé de camp : il porte sa potence sur le dos, une lanterne au bout de la corde, et son billot sert de bouclier.",
             bouclier=1, tete=1.62, rayon=0.44, lampes='-0.36,1.68,-0.22,3.4,2.6,1.0,0.62,0.26;-0.10,1.30,-1.15,2.6,1.1,1.0,0.68,0.36'))),
    16: dict(nom='Naufrageur', type='resident', kind='bandit', arme='dagger', decor='epave', instant=2, choix=(
        dict(titre="L'allumeur de faux feux", mots="Il trompe les navires avec un feu rouge et un feu vert accrochés à ses épaules : chapeau goudronné, ciré, amarres et crochet au poing.",
             tete=1.60, rayon=0.42, lampes='-0.32,1.62,-0.30,2.4,2.0,1.0,0.16,0.10;0.32,1.62,-0.30,2.4,2.0,0.16,1.0,0.34;0,1.30,-1.3,2.4,0.5,1.0,0.86,0.70'),
        dict(titre='Le plongeur de cloche', mots="Casque taillé dans un vieux chaudron, hublot ouvert, outres d'air dans le dos ; une méduse luit dans sa lanterne et du plomb leste sa jupe.",
             tete=1.62, rayon=0.42, lampes='0,1.12,-0.55,2.0,1.5,0.20,0.95,0.90;0.02,1.62,-0.62,1.1,0.7,0.40,0.95,0.90;0.42,1.60,-0.10,1.2,0.8,0.15,1.0,0.75;-1.1,1.9,-0.9,2.6,1.3,1.0,0.62,0.30'),
        dict(titre='La chasseuse de requins', mots="Elle porte la peau de sa prise, gueule ouverte en capuche, ailerons aux épaules ; harpons dans le dos et braise dans un coquillage.",
             tete=1.66, rayon=0.44, lampes='0.40,0.86,-0.55,2.8,2.2,1.0,0.52,0.18;0,1.62,-1.0,1.8,0.9,1.0,0.66,0.40'))),
    17: dict(nom='Maître naufrageur', type='resident', kind='bandit_chief', arme='sword', decor='epave', instant=2, choix=(
        dict(titre='La Veuve des récifs', mots="Elle attend ses noyés en robe de deuil : couronne de corail, voile en filet de perles, nom du navire à la ceinture, sabre pris dans le corail.",
             tete=1.62, rayon=0.46, lampes='0.46,1.52,-0.24,1.9,1.2,0.26,1.0,0.84;-0.46,1.52,-0.24,1.9,1.2,0.26,1.0,0.84;0.10,0.55,-0.75,1.7,0.8,0.30,1.0,0.86;-0.80,1.95,-1.35,3.6,1.2,1.0,0.84,0.76'),
        dict(titre='Le capitaine Baudroie', mots="Une armure de plongée forgée en poisson des abysses : son visage au fond de la gueule, une lampe qui pend devant, des poissons dans le ventre.",
             tete=1.70, rayon=0.50, lampes='0,1.86,-0.62,3.0,2.6,0.30,0.72,1.0;0,1.17,-0.60,1.8,1.2,0.25,0.75,1.0'),
        dict(titre='Le vieux baleinier', mots="Il a tué la baleine et porte ses os : mâchoire dressée derrière lui, côtes pour cuirasse, dents pour couronne, et le feu Saint-Elme au bout.",
             tete=1.62, rayon=0.46, lampes='0,2.10,-0.35,3.2,2.2,0.52,0.42,1.0;-0.45,1.55,-0.60,2.0,1.1,0.55,0.50,1.0;0.45,1.55,-0.60,2.0,1.1,0.55,0.50,1.0'))),
    18: dict(nom='Gobelin', type='resident', kind='goblin', arme='dagger', decor='stalagmites', instant=2, choix=(
        dict(titre='Le ferrailleur', mots="Il a vidé la cuisine d'une auberge et se bat dedans : une fourchette dans les cheveux ou une crête de couteaux, poêle en plastron, couverts en jupe, et une râpe à fromage pour lanterne.",
             tete=1.58, rayon=0.42, lampes='-0.42,1.70,-0.34,2.8,2.1,1.0,0.64,0.26;0.75,1.30,-1.30,2.6,0.6,1.0,0.60,0.30'),
        dict(titre='Le champignonneur', mots="Il cultive les champignons luisants des grottes, et ils poussent aussi sur lui : grand chapeau qui éclaire son visage, bocaux de spores, dague de silex.",
             tete=1.60, rayon=0.44, lampes='0,1.48,-0.60,2.0,1.5,0.30,1.0,0.86;-0.42,0.85,-0.55,1.6,0.9,0.30,1.0,0.86;0.20,1.55,0.55,1.8,1.0,0.30,1.0,0.86'),
        dict(titre='Le rat des galeries', mots="Il creuse la nuit sous le château et revend ce qui brille : chandelle à miroir sur le front, hotte pleine de cristaux, et son rat apprivoisé sur la tête.",
             tete=1.60, rayon=0.42, lampes='-0.10,1.68,-0.60,2.4,1.7,1.0,0.68,0.30;0.10,1.60,0.48,2.0,1.6,0.62,0.34,1.0;-0.45,0.95,-0.60,1.5,0.9,0.62,0.34,1.0'))),
    19: dict(nom='Gobelin archer', type='resident', kind='goblin_archer', arme='bow', decor='stalagmites', instant=2, choix=(
        dict(titre='Le tireur de fourchettes', mots="Arc en ressorts de charrette, fourchettes pour flèches, culs de bouteille devant les yeux. Une botte au pied, parce que l'autre lui sert de carquois.",
             tete=1.62, rayon=0.44, lampes='0,1.98,-0.42,3.0,2.2,1.0,0.66,0.28;-0.70,1.20,-1.30,2.6,0.7,1.0,0.60,0.30'),
        dict(titre='Le semeur de spores', mots="Coiffé d'un champignon qui fond en encre, il tire des vesses-de-loup luisantes. Bocaux de spores en bandoulière, arc de racines qui bourgeonne encore.",
             tete=1.64, rayon=0.46, lampes='0,1.46,-0.62,1.9,1.4,0.30,1.0,0.86;-0.05,1.10,-0.62,1.7,1.0,0.30,1.0,0.86;-0.20,1.62,0.55,1.9,1.1,0.30,1.0,0.86'),
        dict(titre='Le tireur aveugle', mots="Né au fond des galeries, il vise à l'oreille : cristaux cousus sur le bandeau, arc fait des os d'une aile, et ses chauves-souris dorment sur leur perchoir.",
             tete=1.62, rayon=0.46, lampes='0,1.52,-0.66,2.1,1.6,0.64,0.36,1.0;-0.15,1.72,0.42,2.2,1.5,0.64,0.36,1.0;-0.80,1.70,-1.30,3.4,0.7,1.0,0.80,0.70'))),
    20: dict(nom='Chef gobelin', type='resident', kind='goblin_chief', arme='mace', decor='stalagmites', instant=2, choix=(
        dict(titre='Le roi Casserole', mots="Il a mangé toute l'auberge, puis il a mis la cuisine : lustre en couronne, chaudron en cuirasse, nappe en manteau, plaque de cheminée en bouclier.",
             bouclier=1, tete=1.62, rayon=0.50, lampes='0,1.92,-0.45,2.6,2.0,1.0,0.66,0.28;-0.40,1.05,-0.80,1.8,1.3,1.0,0.42,0.14;0.75,0.95,-0.70,1.7,1.1,1.0,0.50,0.18'),
        dict(titre='La vieille Amanite', mots="La mère du sous-bois : chapeau grand comme un parapluie, robe de champignons, pipe de racine, et ses petits qui regardent derrière elle.",
             bouclier=1, tete=1.62, rayon=0.50, lampes='0,1.46,-0.66,2.0,1.5,0.30,1.0,0.86;-0.42,1.10,-0.80,1.7,1.1,0.30,1.0,0.86;0.75,0.95,-0.70,1.8,1.2,0.30,1.0,0.86'),
        dict(titre='Cœur-de-Géode', mots="Il croque les cristaux de la mine depuis l'enfance, et ils ont fini par percer : couronne, défenses, cœur qui luit. Son rat préféré garde le bouclier.",
             bouclier=1, tete=1.66, rayon=0.52, lampes='0,1.98,-0.40,2.6,1.7,0.64,0.36,1.0;0.05,1.18,-0.62,1.7,1.5,0.64,0.36,1.0;-0.42,1.05,-0.85,1.7,0.9,0.64,0.36,1.0;0.16,0.72,-0.62,1.3,1.1,1.0,0.62,0.26'))),
}


def font(size, bold=True):
    return ImageFont.truetype(FONT % ('-Bold' if bold else ''), size)


def fitted(draw, text, width, size, bold=True):
    while size > 14 and draw.textlength(text, font=font(size, bold)) > width:
        size -= 1
    return font(size, bold)


def photos(game, models, number, sheet):
    """Toutes les vues, quatre appareils à la fois."""
    jobs = []
    for k, c in enumerate(sheet['choix'], 1):
        folder = os.path.join(models, '%d-%d' % (number, k))
        common = ['--type=' + sheet['type'], '--kind=' + sheet['kind'], '--modele=' + folder, '--arme=' + sheet['arme'], '--bouclier=%d' % c.get('bouclier', 0),
                  '--tete=%s' % c['tete'], '--rayon=%s' % c['rayon'], '--taille=%d' % SHOT]
        jobs.append((folder, 'p1', common + ['--out=' + folder + '/v', '--vues=face,pres', '--marge=%s' % c.get('marge', sheet.get('marge', 0.92))]))
        jobs.append((folder, 'p2', common + ['--out=' + folder + '/v', '--vues=dos', '--marge=%s' % c.get('marge', sheet.get('marge', 0.92))]))
        jobs.append((folder, 'p3', common + ['--out=' + folder + '/v', '--vues=coup', '--entier', '--instant=%d' % sheet.get('instant', 11), '--marge=%s' % sheet.get('marge_coup', 0.98)]))
        jobs.append((folder, 'p4', common + ['--out=' + folder + '/n', '--vues=face', '--nuit', '--decor=' + sheet['decor'], '--lampe=' + c['lampes'] + ';' + LUNE, '--marge=%s' % c.get('marge', sheet.get('marge', 0.92))]))

    def shoot(job):
        folder, log, options = job
        out = subprocess.run(['bash', os.path.join(HERE, 'photo.sh'), game, os.path.join(folder, log + '.log')] + options, capture_output=True, text=True)
        if out.returncode or 'ERROR' in out.stdout:
            print(folder, log, out.stdout[-600:], out.stderr[-300:])
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(shoot, jobs))


def monte(models, number, sheet, dest):
    w, h = CELL
    rows = sheet['choix']
    board = Image.new('RGB', (w * len(VIEWS), HEAD + (h + LINE) * len(rows)), PAPER)
    draw = ImageDraw.Draw(board)
    title = "%d. %s : trois propositions d'Opus" % (number, sheet['nom'])
    draw.text((board.width // 2, HEAD // 2), title, font=fitted(draw, title, board.width - 60, 54), fill=INK, anchor='mm')
    for r, c in enumerate(rows):
        n, top = '%d.%d' % (number, r + 1), HEAD + (h + LINE) * r
        draw.rectangle((0, top, board.width, top + LINE), fill=STRIP)
        draw.rectangle((0, top, 128, top + LINE), fill=TAG)
        draw.text((64, top + LINE // 2), n, font=font(34), fill=(255, 255, 255), anchor='mm')
        head = c['titre'] + '.'
        draw.text((146, top + LINE // 2), head, font=font(30), fill=INK, anchor='lm')
        x = 146 + draw.textlength(head, font=font(30)) + 14
        draw.text((x, top + LINE // 2), c['mots'], font=fitted(draw, c['mots'], board.width - x - 16, 27, False), fill=INK, anchor='lm')
        for k, (view, label) in enumerate(VIEWS):
            path = os.path.join(models, '%d-%d' % (number, r + 1), 'n_face.png' if view == 'nuit' else 'v_%s.png' % view)
            board.paste(Image.open(path).convert('RGB').resize((w, h), Image.LANCZOS), (w * k, top + LINE))
            draw.rectangle((w * k, top + LINE, w * k + 58 + int(draw.textlength(label, font=font(21))) + 24, top + LINE + 36), fill=PAPER)
            draw.text((w * k + 10, top + LINE + 18), n, font=font(21), fill=(232, 150, 100), anchor='lm')
            draw.text((w * k + 70, top + LINE + 18), label, font=font(21, False), fill=INK, anchor='lm')
    os.makedirs(dest, exist_ok=True)
    path = os.path.join(dest, '%d-propositions.jpg' % number)
    board.save(path, quality=89)
    print(path, board.size, os.path.getsize(path) // 1024, 'Ko')


if __name__ == '__main__':
    game, models, number, dest = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    if 'monte' not in sys.argv[5:]:
        photos(game, models, number, FICHES[number])
    monte(models, number, FICHES[number], dest)
