"""Les pièces du joueur pour le jeu (éléments 73 à 75, tous gardés) : chaque corps, visage, coiffure, capuchon, pèlerine et sac est bâti à
part, pour aller avec tous les autres dans « Personnaliser ».

python jeu_joueur.py <dossier> <lot>… [brouillon]
  corps_1h … corps_3f       l'habit, du cou aux pieds, avec les bretelles du sac et sans tête (« ailes » : les épaulettes du 2) ; dans le
                            .pkl, ses étoffes : les autres lots s'appuient sur les trois corps, qui se font donc d'abord
  visage_1h … visage_3f     la tête nue, cheveux ras
  poils_1 … poils_3         les coiffures, les barbes et les mèches du front, sur la tête d'homme de la famille : les crânes d'homme sont
                            les mêmes, et une mise à l'échelle les pose sur celui d'une femme (view/player_kit.gd)
  coiffe_1 … coiffe_3       le capuchon, la pèlerine d'homme et le sac
  pelerine_1 … pelerine_3   la pèlerine de femme"""
import contextlib
import os
import pickle
import sys
from types import SimpleNamespace

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import e73_voyageur as E73  # noqa: E402
import e75_capuchon as E75  # noqa: E402
import tetes as TT  # noqa: E402
import voyageur as VO  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402
from voyageur import *  # noqa: E402,F401,F403

FAMILLES = {1: 'brumes', 2: 'bourgs', 3: 'greves'}
COU = {'h': 1.08, 'f': 0.88}                    # le cou le plus large des trois visages : tous entrent dans chaque col
STYLES = ('courts', 'longs', 'queue', 'tresses', 'crete')
BARBES = ('courte', 'pleine', 'longue', 'moustache')
NATTES = (1, 3)                                 # ces tresses passent devant la poitrine : une version pour celle des femmes
RAS = [(-120, -80), (-60, -70), (-10, -30), (16, 18), (46, 50), (74, 78), (100, 86)]       # tetes.rase
RAS_FORCE = {1: 0.50, 2: 0.42, 3: 0.40}
CHUTE = 0.018                                   # une natte tombe à cette distance de l'habit (m ; tetes.devant_buste compte depuis la peau)
EPAIS = 0.007                                   # ce que la pèlerine laisse de place aux bretelles et aux boutons (m)


def nouvelle(k, s, nom, draft, habit=False):
    """La personne de la famille k. habit : son col doit laisser entrer le cou des deux autres visages."""
    face = TT.VISAGES[(k, s)][0]
    sien = face['neck']
    if habit:
        face['neck'] = COU[s]
    try:
        return TT.nouvelle(k, s, nom, draft)
    finally:
        face['neck'] = sien


def finir(h, out, titre, zones, pieces, size, groupes=None, ombres=None):
    """Peint et écrit ces pièces seulement. groupes, ombres : voyageur.GROUPES et OMBRES."""
    h.wrists = h.wrists if 'avant_bras_d' in pieces else lambda *a, **k: None
    h.pieces = {**{n: [] for n in ('bras_d', 'avant_bras_d')}, **{n: h.pieces[n] for n in pieces}}
    peintes = {m.material.name for obs in h.pieces.values() for ob in obs for m in ob.material_slots}
    h.lift = {m: v for m, v in h.lift.items() if m in peintes}
    VO.GROUPES.clear()
    VO.GROUPES.update(groupes or {})
    VO.OMBRES.clear()
    VO.OMBRES.update(ombres or {0: []})
    return VO.finir(h, out, titre, zones, size=size)


# --- Corps -------------------------------------------------------------------------------

def corps(k, s, dossier, out, draft):
    h = nouvelle(k, s, 'corps_%d%s' % (k, s), draft, habit=True)
    TT.tete(h, k, None, None, plein=True)
    h.hands('poing', 'poing', bar=0.0145, bar_left=0.0130, red=0.6, veins=0.3 if s == 'h' else 0.05, dirt=0.12)
    haut, manche = E73.TENUES[k](h, s == 'f')
    env = h.envelope([haut])
    E75.bretelles(h, k, env)
    pickle.dump({'haut': (haut.P, haut.N), 'manche': (manche.P, manche.N), 'dos': dos(env)}, open(out + '.pkl', 'wb'))
    tete = h.pieces.pop('tete')
    ailes = [ob for ob in h.pieces['bras_d'] if ob.name.startswith('epaulettes')]
    groupes = {}
    if ailes:
        h.pieces['bras_d'] = [ob for ob in h.pieces['bras_d'] if ob not in ailes]
        h.pieces['ailes'] = ailes
        groupes['ailes'] = (1, (A.SHOULDER[0], A.SHOULDER[1], 0))
    pieces = [n for n, obs in h.pieces.items() if obs]
    finir(h, out, E73.CHOIX['choix'][k]['titre'], {**TT.ZONES_TETE, **E73.ZONES_TENUE}, pieces, 2048, groupes, {0: tete})
    noter(out, dos=dos(env))


def dos(env, low=1.062, high=1.38):
    """Le plus loin que va le dos, là où s'appuie le sac (z, m)."""
    return max(float(env.back(x, y)[2]) for x in (-0.10, 0.0, 0.10) for y in np.linspace(low, high, 9))


def noter(out, **more):
    """Ajoute des mesures à la fiche du modèle."""
    card = json.load(open(out + '.json'))
    card.update(more)
    json.dump(card, open(out + '.json', 'w'), ensure_ascii=False, indent=1)


def surface(P, N):
    return SimpleNamespace(P=P, N=N, tree=cKDTree(P.reshape(-1, 3)))


def etoffes(dossier, s, k):
    return pickle.load(open(os.path.join(dossier, 'corps_%d%s.pkl' % (k, s)), 'rb'))


def habits(dossier, s, manches=True):
    """Le buste et les manches des trois corps, pour habiller par-dessus."""
    out = []
    for k in FAMILLES:
        q = etoffes(dossier, s, k)
        out.append(surface(*q['haut']))
        if manches:
            P_, N_ = q['manche']
            for x in (1.0, -1.0):
                out.append(surface((P_ + A.SHOULDER) * [x, 1, 1], N_ * [x, 1, 1]))
    return out


# --- Têtes -------------------------------------------------------------------------------

def visage(k, s, dossier, out, draft):
    h = nouvelle(k, s, 'visage_%d%s' % (k, s), draft)
    P_, N_ = etoffes(dossier, s, 1)['haut']                                 # l'encolure la plus ouverte des trois
    TT.tete(h, k, None, None, encolure={'P': P_[:4], 'N': N_[:4]})
    h.recipes['derme_visage'] = TT.ras(h.recipes['derme_visage'], h.head, RAS, RAS_FORCE[k])
    finir(h, out, 'Visage %s' % FAMILLES[k], TT.ZONES_TETE, ['tete'], 1024)


@contextlib.contextmanager
def noms(prefixe):
    """Pendant ce temps, nattes et barbes prennent un nom à elles : deux coiffures d'une famille n'ont pas les mêmes."""
    natte, barbe = TT.natte, Q.beard
    TT.natte = lambda h, nom, *a, **k: natte(h, prefixe + '_' + nom, *a, **k)
    Q.beard = lambda h, nom, *a, **k: barbe(h, prefixe + '_' + nom, *a, **k)
    try:
        yield
    finally:
        TT.natte, Q.beard = natte, barbe


class Buste:
    """Ce que tetes.devant_buste demande du corps : le devant des trois habits. femme : vu d'une tête d'homme mise à l'échelle."""

    def __init__(self, h, dossier, s, femme=None):
        self.env, self.femme = h.envelope(habits(dossier, s, manches=False)), femme

    def front(self, x, y):
        k, c, d = self.femme or (np.ones(3), np.zeros(3), np.zeros(3))
        q = (np.array([x, y, 0.0]) - c) * k + c + d
        p = self.env.front(float(q[0]), float(q[1]))
        if p is None:
            return None
        p = np.asarray(p, float) + [0, 0, 0.034 - CHUTE]
        return (p - c - d) / k + c


# D'une tête d'homme à une tête de femme : échelle, centre et décalage (m) mesurés sur les crânes de la famille.
FEMME = {k: ((0.943 if k != 2 else 0.927, 0.9756, 0.963), (-0.0018, 1.7575, 0.0383), (0.0001, -0.0039, -0.0012)) for k in FAMILLES}


def poils(k, dossier, out, draft):
    h = nouvelle(k, 'h', 'poils_%d' % k, draft)
    h.visage(**TT.VISAGES[(k, 'h')][1])
    nue, h.pieces['tete'] = h.pieces['tete'], []
    derme = h.recipes['derme_visage']

    def coiffer(piece, style, buste):
        h.nu = buste
        with noms(piece), TT.naissance(h.head) if (style, k) in TT.TIRES else contextlib.nullcontext():
            TT.range_(h, piece, lambda: TT.COIFFURES[style](h, k))
        TT.sans_miettes(h, piece)
        h.recipes['derme_visage'] = derme                                   # les cheveux ras sont déjà peints sur les visages
    homme = Buste(h, dossier, 'h')
    for style in STYLES:
        coiffer(style, style, homme)
    if k in NATTES:
        coiffer('tresses_f', 'tresses', Buste(h, dossier, 'f', tuple(np.array(q) for q in FEMME[k])))
    for genre in BARBES:
        with noms(genre):
            TT.range_(h, genre, lambda: TT.barbe(h, k, genre))
    for s, long_ in (('h', 0.044), ('f', 0.058)):
        TT.range_(h, 'meches_' + s, lambda: TT.meches_du_front(h, long_, 'meches_' + s))
    if k == 1:
        tatouage(h)
    TT.matieres(h)
    pieces = [n for n, obs in h.pieces.items() if obs]
    groupes = {n: (10 + i, (0, 0, 0)) for i, n in enumerate(pieces)}
    finir(h, out, 'Coiffures et barbes %s' % FAMILLES[k], {**TT.ZONES_TETE, 'encre': 0}, pieces, 2048, groupes, {g: nue for g, _ in groupes.values()})


def tatouage(h, haut=34.0, demi=11.0, onde=46.0):
    """Une bande tressée tatouée d'une tempe à l'autre, par-derrière : de l'encre en rubans, à un cheveu de la peau."""
    hd = h.head
    c = hd.at(0, 0, -14)
    k = hd.scale / 1000.0
    n = 150
    tour = np.linspace(-2.25, 2.25, n)                                      # 0 : la nuque ; ± : vers les tempes
    long_ = (tour - tour[0]) * 82.0

    def pose(a, y):
        d = np.array([math.sin(a), 0.0, math.cos(a)])
        o = c + [0, (haut + y) * k + 0.016 * abs(math.sin(a / 2)) ** 3, 0]
        return hd.field.cast(o + d * 0.20, -d)
    bag = L.Kitbag()
    traits = [(lambda u: demi + 4.0, 0.8), (lambda u: -demi - 4.0, 0.8), (lambda u: demi * 0.72 * math.sin(math.tau * u / onde), 1.7), (lambda u: -demi * 0.72 * math.sin(math.tau * u / onde), 1.7)]
    for f, large in traits:
        ligne = np.array([pose(a, f(u)) for a, u in zip(tour, long_)])
        nor = hd.field.normal(ligne, 0.004).astype(float)
        t = L.unit(np.gradient(ligne, axis=0))
        w = np.cross(nor, t) * (large * k * np.interp(np.arange(n), [0, 8, n - 9, n - 1], [0.15, 1, 1, 0.15]))[:, None]
        G = np.stack([ligne - w, ligne + w], 1) + nor[:, None] * 0.0007
        bag.grid('encre', G, L.arc_length(ligne), np.array([0.0, 2 * large * k]))
    h.pieces['tatouage'] = []
    h.add('tatouage', bag, 'tatouage', 60, fix=False, sheets=('encre',))
    h.recipes['encre'] = lambda t: (np.tile(np.array([46, 60, 74], F), (len(t), 1)) * (1 + 0.16 * Mt.noise(t, 240, 2, 5))[:, None], np.zeros(len(t), F))


# --- Capuchon, pèlerine, sac ---------------------------------------------------------------

def couvrir(h, k, dossier, s):
    """La pèlerine de la famille k, posée sur les trois habits à la fois. Rend (étoffe, volume qui la compte)."""
    dessous = habits(dossier, s)
    env = h.envelope(dessous)
    large = env.copy()
    large.d = large.d - F(EPAIS)
    pel = E75.pelerine(h, k, env, lift=0.011 + EPAIS, extra=[E.collider(large, 7000)])
    return pel, h.envelope([*dessous, pel])


def coiffe(k, dossier, out, draft):
    h = nouvelle(k, 'h', 'coiffe_%d' % k, draft)
    h.visage(**TT.VISAGES[(k, 'h')][1])
    nue = h.pieces['tete']
    TT.matieres(h)
    E73.fournitures(h, k)
    h.recipes['cuir_bretelle'] = E73.cuir((E73.NOIR, E73.ROUX, E73.BRUN)[k - 1], 50, 0.028, stitch=0.010)
    pel, env = couvrir(h, k, dossier, 'h')
    vol, rim = E75.capuchon(h, k)
    E75.asseoir(h, vol.queue, pel)
    h.add('capuchon', E75.embout(k, vol.queue), 'embout', 50)
    h.add('torse', E75.agrafe(k, env), 'pelerine_agrafe', 50)
    q = CP.Pack(env, low=1.062, high=1.38, gap=-0.026, lean=0.045)
    E75.SACS[k](h, q)
    E75.peindre(h, k, pel)
    h.pieces['pelerine'] = h.pieces.pop('torse')
    finir(h, out, E75.CHOIX['choix'][k]['titre'], E75.ZONES, ['capuchon', 'pelerine', 'sac'], 2048, ombres={0: nue})
    noter(out, dos=dos(env), sac=[float(v) for v in q.at], bord=[[round(float(v), 4) for v in p] for p in rim])


def pelerine(k, dossier, out, draft):
    h = nouvelle(k, 'f', 'pelerine_%d' % k, draft)
    E73.fournitures(h, k)
    pel, env = couvrir(h, k, dossier, 'f')
    h.add('torse', E75.agrafe(k, env), 'pelerine_agrafe', 50)
    E75.peindre(h, k, pel)
    h.pieces['pelerine'] = h.pieces.pop('torse')
    finir(h, out, E75.CHOIX['choix'][k]['titre'], E75.ZONES, ['pelerine'], 1024)
    noter(out, dos=dos(env))


LOTS = {'corps': corps, 'visage': visage, 'poils': poils, 'coiffe': coiffe, 'pelerine': pelerine}

if __name__ == '__main__':
    dossier = sys.argv[1]
    os.makedirs(dossier, exist_ok=True)
    for lot in [a for a in sys.argv[2:] if a != 'brouillon']:
        genre, _, qui = lot.partition('_')
        LOTS[genre](int(qui[0]), *qui[1:], dossier, os.path.join(dossier, lot), 'brouillon' in sys.argv)
