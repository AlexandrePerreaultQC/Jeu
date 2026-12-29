"""73. Le corps et la tunique du joueur : trois tenues, chacune pour un homme et une femme, aux couleurs que le joueur choisit
(tunique et parements gris dans l'image, teintés par le jeu). Le milieu de la poitrine reste calme : le jeu y dessine
l'écusson et le motif de la tenue.
python e73_voyageur.py <dossier> <choix>[h|f] [brouillon] ; 73-<choix>h.glb et 73-<choix>f.glb, plus le bord de l'encolure (.pkl), où
les têtes de l'élément 74 sont coupées."""
import os
import pickle
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import tetes as TT  # noqa: E402
from voyageur import *  # noqa: E402,F401,F403
from pnj_03 import ox_horn  # noqa: E402
from pnj_05 import out_at  # noqa: E402

BRUN, NOIR, ROUX, ACIER, LAITON = ((46, 33, 25), (98, 70, 48)), ((30, 26, 24), (70, 60, 52)), ((58, 26, 22), (118, 54, 42)), ((92, 92, 92), (188, 188, 184)), ((104, 76, 34), (206, 164, 84))


# --- Outils --------------------------------------------------------------------------

def galon(h, cloth, piece, nom, mat, large, bord='low', out=0.0016, inside=0.028, step=2):
    """Une bande large cousue au bord d'une étoffe rangée sans ourlet : elle prend sa propre teinte."""
    h.pieces[piece] += maille.hemmed(h.made(cloth, piece), cloth.hem(nom, mat, bord, large, inside, out=out, step=step), h.linings(cloth, piece))


def brode(cloth, large, motif, cell, seed, bord='low', fond=104, fil=188, lisere=70, tissage='serge', maille_=0.0024):
    """Un galon tissé, en gris : le motif suit le bord. motif : clé de matieres.MOTIFS."""
    def peint(t):
        c, hh = Mt.cloth(t, gris(fond), gris(fond - 26), tissage, maille_, wear=0.35, seed=seed)
        at = cloth.hem_at(t, large / 2) if bord == 'low' else cloth.hem_at(t, -large / 2, 0)
        return Mt.embroidery(t, c, hh, at, large * 0.80, motif, gris(fil), None, wide=cloth.wide, cell=cell, edge=gris(lisere), shine=0.12, line=0.085)
    return peint


def pan_de_ceinture(h, env, mat, bout, x, y0, y1, large=0.030, piece='bas', seed=3):
    """Le bout d'une ceinture qui pend sur la jupe, et sa pointe de métal."""
    ys = np.linspace(y0, y1, 7)
    pts = []
    for i, y in enumerate(ys):
        p = env.front(x + 0.006 * math.sin(i * 0.9), y)
        n = env.normal([p], 0.02)[0].astype(float)
        pts.append(p + n * (0.010 if i else 0.012))
    pts = np.array(pts)
    bag = L.Kitbag()
    Q.tail(bag, mat, pts, [large / 2] * 6 + [large * 0.42], (0, 0.05, -1.0), rows=9, seed=seed, thick=0.0040)
    w = L.unit(pts[-1] - pts[-2])
    if bout:
        s = L.unit(np.cross(w, (0, 0.05, -1.0)))
        n = np.cross(s, w) * (1 if np.cross(s, w)[2] < 0 else -1)
        e = pts[-1]
        for a, b, r in ((-0.018, -0.012, 0.55), (-0.012, 0.004, 0.52), (0.004, 0.016, 0.30)):
            L.tube(bag, bout, [e + w * a, e + w * b], [large * 0.55, large * (0.55 if r > 0.4 else 0.16)], 8, flat=0.26, up=n)
    h.add(piece, bag, 'pan_ceinture', 50)


def anneau_plat(bag, mat, c, n, r, fil=0.0036, tours=18, up=(0, 1.0, 0)):
    K.closed_tube(bag, mat, TT.cercle(c, n, r, tours), fil, 6, tuple(L.unit(n)))


def bras(h, radii, fabric, mat, to, y0, y1, r0, r1, cuff, cuff_mat, ease=0.10, stretch=1.10, seed=5, tris=(820, 620)):
    """Une manche serrée sous un brassard. Rend l'étoffe et la surface du brassard (coude)."""
    m = h.arm_cloth(radii, fabric, to=to, ease=ease, stretch=stretch, seed=seed)
    serre = W.cinch(m, y0, y1, r0, r1, EL)
    h.sleeve(m, mat, tris, cuff=cuff, cuff_mat=cuff_mat)
    return m, serre


def guetre(h, mat, top, low, radii, tris=700, plis=0.0010, seed=1):
    """Une jambière souple modelée autour du tibia (repère du genou)."""
    k = h.b['limb']
    s = 0.0022 * h.step
    f = L.Field(L.ticks(-0.095, 0.095, s), L.ticks(low - 0.02, top + 0.03, s), L.ticks(-0.095, 0.110, s))
    ys = np.linspace(top, low, len(radii))
    f.path([(0, y, z) for y, z in zip(ys, np.interp(np.linspace(0, 1, len(radii)), [0, 0.35, 0.7, 1], [0.004, 0.013, 0.014, 0.012]))], np.array(radii) * k, 0.012, 26)
    f.push(lambda P, N: (plis * L.gnoise(P * [22, 60, 22], seed) + 0.0008 * L.gnoise(P * 55, seed + 1)).astype(F))
    f.shape(lambda X, Y, Z: np.maximum(Y - F(top), F(low) - Y) + 0 * X + 0 * Z, [a[0] for a in f.ax], [a[-1] for a in f.ax], 0.005, 'keep')
    h.pieces['tibia_d'].append(f.object('guetre', mat, tris))
    return f


def tricot(couleur, colonnes, large, pas, seed, maille_=0.0062, wide=None, calme=None, fond=0.92):
    """Un gros tricot à torsades. colonnes : V du milieu de chaque torsade ; calme(t) : 1 où il reste uni."""
    def peint(t):
        c, hh = Mt.cloth(t, gris(couleur), gris(couleur - 22), 'maillon', maille_, wear=0.35, nap=0.15, seed=seed)
        on = np.ones(len(t), F) if calme is None else 1 - np.asarray(calme(t), F)
        z = np.full(len(t), -1.0, F)
        tone = np.zeros(len(t), F)
        near = np.full(len(t), 9.0, F)
        for j, v0 in enumerate(colonnes):
            d = t.V - v0
            if wide:
                d = (d + wide / 2) % wide - wide / 2
            near = np.minimum(near, np.abs(d) / (large * 0.5))
            ph = math.tau * t.S / pas + j * math.pi
            for s in (0, 1, 2):                                             # trois brins qui se croisent
                q = ph + s * math.tau / 3
                x = np.sin(q) * large * 0.27
                up = 0.5 * np.sin(2 * q)
                r = np.abs(d - x) / (large * 0.215)
                b = np.sqrt(np.clip(1 - r * r, 0, 1))
                v = b * 1.0 + up * 0.9 * (b > 0)
                win = (b > 0) & (v > z)
                k = np.sin(math.tau * (t.S / (maille_ * 1.55) + np.abs(d - x) / (maille_ * 1.7)))
                tone = np.where(win, 0.60 + 0.46 * b + 0.10 * up + 0.09 * k, tone)
                z = np.where(win, v, z)
        z = np.where(on > 0.5, z, -1.0)
        rope = z > -0.9
        inside = (near < 1.12) & (on > 0.5)
        purl = np.sin(math.tau * t.S / (maille_ * 1.1)) * np.sin(math.tau * t.V / (maille_ * 1.6))
        base = np.where(inside, 0.58 + 0.10 * purl, 1.0)
        c = c * np.where(rope, tone * 1.05, base * fond / 0.92)[:, None]
        side = np.exp(-(((near - 1.18) / 0.10) ** 2)) * (on > 0.5)
        c = c * (1 - 0.20 * side)[:, None]
        return np.minimum(c, 255), hh + np.where(rope, 0.0030 * np.clip(z, 0, 1.4), np.where(inside, -0.0010, 0.0)).astype(F)
    return peint


def cotes(couleur, large, seed):
    """Des côtes tricotées, en gris."""
    def peint(t):
        c, hh = Mt.cloth(t, gris(couleur), gris(couleur - 20), 'maillon', large * 0.5, wear=0.35, seed=seed)
        g = np.abs(np.sin(math.pi * t.V / large))
        return c * (0.60 + 0.44 * g)[:, None], hh + (0.0018 * g).astype(F)
    return peint


def phoque(t, seed=1, bas=(50, 47, 43), haut=(104, 97, 84), tache=(28, 27, 27)):
    """Une peau de phoque à poil ras, tachetée."""
    fur = L.pmap(lambda p: L.gnoise(p, seed), np.stack([t.V * 1400, t.S * 130, 0 * t.S], 1).astype(F))
    a = Mt.noise(t, 9, 3, seed + 1)
    d, _, k = L.pmap(lambda p: L.cells(p, 1.0, seed + 2), (t.P * [46, 36, 46]).astype(F))
    spot = L.step(0.46, 0.26, d + 0.22 * Mt.noise(t, 60, 2, seed + 3)) * (k > 0.34)
    c = L.mix(bas, haut, np.clip(0.55 + 0.5 * a + 0.16 * fur, 0, 1))
    c = L.mix(c, tache, spot * 0.80)
    c = c * (1 + 0.10 * fur)[:, None]
    c = L.mix(c, c * 0.62, L.step(-12, -95, t.C2) * 0.5)
    return c, (0.0003 * fur).astype(F)


def cuir(teinte, seed, large=0.0, **more):
    return lambda t: Mt.leather(t, *teinte, large, seed=seed, **more)


def fer(seed, teinte=ACIER, **more):
    return lambda t: Mt.metal(t, *teinte, seed, **{**dict(polish=0.60, amount=0.30, tarnish=(56, 50, 44)), **more})


def fournitures(h, k):
    """Ce que la tenue de la famille k partage avec sa pèlerine et son sac : métal, os, verre et cordes."""
    if k == 1:
        h.recipes['metal_argent'] = fer(15, ((104, 106, 108), (214, 214, 210)), polish=0.75, amount=0.20, tarnish=(58, 58, 60))
        h.cord_swatch('corde_lien', (70, 58, 42), (150, 128, 94))
    elif k == 2:
        h.recipes['metal_laiton'] = fer(15, LAITON, polish=0.70, amount=0.22, tarnish=(66, 50, 28))
    else:
        h.recipes['os_cabillot'] = lambda t: M.ivory(t, (140, 120, 90), (216, 204, 176), 8)
        h.recipes['verre_flotteur'] = verre_souffle
        h.cord_swatch('corde', (78, 64, 44), (168, 146, 106))
        h.cord_swatch('corde_fine', (70, 58, 42), (150, 130, 96))


def verre_souffle(t):
    """Le verre vert des flotteurs de pêche."""
    w = L.pmap(lambda p: L.fbm(p, 60, 3, 3), t.P)
    up = np.clip(0.5 + 0.5 * t.N[:, 1], 0, 1)
    c = L.mix((30, 74, 72), (110, 176, 160), np.clip(up * 0.8 + 0.4 * w, 0, 1))
    return L.mix(c, (222, 240, 232), L.step(0.86, 0.95, t.N @ np.array([-0.35, 0.75, -0.56], F))), np.zeros(len(t), F)


# --- Les trois tenues -------------------------------------------------------------------

def brumes(h, f_):
    """73.1 : tunique de laine aux larges galons d'entrelacs, ceinture à anneau, bandes de laine aux jambes."""
    bas, taille = (0.548, 0.985) if f_ else (0.585, 0.962)
    G = 0.056
    tunique = h.wear(1.500, bas, belt=(taille, 0.022), neck=E.neckline(-0.026, 0.012, point=0.052), fabric='laine', ease=0.12, stretch=1.03, flare=0.125 if f_ else 0.105, m=136, seed=731)
    h.garment(tunique, 'laine_tunique', (1500, 1700), taille + 0.004, 'tunique', hem=0, collar=0.022, collar_mat='laine_galon_col')
    galon(h, tunique, 'bas', 'tunique_ourlet', 'laine_galon_bas', G)
    h.tuck(tunique)
    manche, serre = bras(h, (0.080, 0.075, 0.069, 0.063, 0.045), 'laine', 'laine_tunique', -0.466, -0.052, -0.146, 0.0535, 0.0450, 0.036, 'laine_galon_poignet', seed=41)
    braie = h.leg_cloth((0.092, 0.092, 0.090, 0.084, 0.060), 'laine', to=-0.520, ease=0.16, stretch=1.14, seed=3)
    h.trousers(braie, 'laine_braie', (460, 380), cuff=0.0)
    C.leg_wraps(h, 'laine_bande', top=-0.082, low=-0.312, radius=(0.0640, 0.0650, 0.0555, 0.0485), gap=0.036, tris=760, seed=2, knots='corde_lien')
    f = C.shoe(h, 'cuir_soulier', 'soulier', 0.106, (1050, 0), width=1.02, loose=0.004, heel=0.004)
    C.laces(h, f, 'lacet', count=4)

    env = h.envelope([tunique])
    h.belt(env, taille, 0.042, 'cuir_ceinture', thick=0.0060)
    p = env.front(0.030, taille)
    n = env.normal([p], 0.03)[0].astype(float)
    bag = L.Kitbag()                                                        # anneau d'argent, et les clous de chaque côté
    c = p + n * 0.0105
    anneau_plat(bag, 'metal_argent', c, n, 0.0270, 0.0040)
    L.tube(bag, 'metal_argent', [c + [-0.026, 0.002, -0.002], c + [0.006, 0.000, -0.0075], c + [0.034, -0.001, -0.004]], [0.0042, 0.0034, 0.0012], 7)
    for a in (-0.42, -0.66, 0.62, 0.86):
        o, _ = out_at(a)
        K.dome(bag, 'metal_argent', env.around(taille, a) + o * 0.0080, o, 0.0068, 0.55, 8, 2)
    h.add('torse', bag, 'fibule_ceinture', 50)
    pan_de_ceinture(h, env, 'cuir_ceinture_pan', 'metal_argent', 0.040, taille - 0.012, taille - 0.235)
    h.pouch(env, taille - 0.018, 0.98, 'cuir_bourse', 380, seed=5, scale=1.0)
    bag = L.Kitbag()                                                        # pierre à aiguiser au bout d'un cordon
    o, s = out_at(-0.82)
    q = env.around(taille - 0.015, -0.82) + o * 0.014
    r = env.around(taille - 0.120, -0.82) + o * 0.012
    K.rope(bag, 'corde_lien', [q + [0, 0.014, 0], (q + r) / 2 + o * 0.006, r], 0.0024, 8, 5)
    L.tube(bag, 'roche_aiguisoir', [r + [0, 0.006, 0], r - [0, 0.040, 0], r - [0, 0.082, 0]], [0.0098, 0.0112, 0.0088], 4, flat=0.62, up=o)
    anneau_plat(bag, 'metal_argent', r + [0, 0.008, 0], (0, 1.0, 0.2), 0.0090, 0.0016, 10)
    h.add('bas', bag, 'aiguisoir', 45)
    bag = L.Kitbag()
    W.bracer(bag, 'cuir_brassard', serre, -0.052, -0.146, 0.0, rim='cuir_passepoil', laces='lacet', seam=2.2)
    h.add('avant_bras_d', bag, 'brassards', 45)

    h.recipes['laine_tunique'] = lambda t: Mt.cloth(t, gris(140), gris(112), 'serge', 0.0030, wear=0.50, dirt=0.22, dirt_at=Mt.low(bas, bas + 0.16), dirt_color=(84, 78, 70), nap=0.35, seed=733)
    h.recipes['laine_galon_bas'] = brode(tunique, G, 'noeuds', 0.050, 734)
    h.recipes['laine_galon_col'] = brode(tunique, 0.022, 'losanges', 0.020, 735, 'high')
    h.recipes['laine_galon_poignet'] = brode(manche, 0.036, 'noeuds', 0.033, 736)
    h.recipes['laine_braie'] = lambda t: Mt.cloth(t, (66, 62, 58), (50, 48, 46), 'serge', 0.0030, wear=0.55, dirt=0.35, seed=737)

    def bande(t):
        s, v = C.spiral_paint(t, 0.036, -0.312, 2)
        c, hh = Mt.cloth(t, (98, 90, 78), (76, 70, 62), 'chevron', 0.0024, wear=0.5, dirt=0.35, seed=738)
        return c * (0.62 + 0.42 * L.step(0.0, 0.16, v) * L.step(1.02, 0.90, v))[:, None], hh
    h.recipes['laine_bande'] = bande
    h.recipes.update({'cuir_soulier': lambda t: Mt.boot(t, (34, 26, 21), (76, 55, 38), 4, mud=0.20, ground=C.GROUND), 'cuir_ceinture': cuir(NOIR, 8, 0.042, stitch=0.011), 'cuir_ceinture_pan': cuir(NOIR, 9), 'cuir_bourse': cuir(BRUN, 12), 'cuir_brassard': cuir(NOIR, 13),
                      'cuir_passepoil': cuir(((24, 20, 18), (58, 48, 42)), 14),
                      'roche_aiguisoir': lambda t: (np.tile(np.array([92, 94, 92], F), (len(t), 1)) * (1 + 0.18 * Mt.noise(t, 60, 3, 4))[:, None], np.zeros(len(t), F))})
    h.cord_swatch('lacet', (44, 34, 27), (112, 86, 60))
    fournitures(h, 1)
    return tunique, manche


def bourgs(h, f_):
    """73.2 : gambison matelassé à col droit, fermé sur le côté, bas crénelé, ceinture rouge à boucle de laiton, bottines."""
    bas, taille = (0.560, 0.990) if f_ else (0.605, 0.965)
    col = 0.030
    gamb = h.wear(1.524, bas, belt=(taille, 0.024), neck=E.neckline(-0.022, 0.006), fabric='drap', ease=0.10, stretch=1.02, flare=0.130 if f_ else 0.095, m=168, seed=741)
    gamb = D.trimmed(gamb, 1 - 0.052 * creneaux(168, 14))
    h.worn[-1] = gamb
    h.garment(gamb, 'drap_tunique', (1700, 1800), taille + 0.004, 'gambison', hem=0, collar=col, collar_mat='drap_galon_col')
    galon(h, gamb, 'bas', 'gambison_ourlet', 'drap_galon_bas', 0.018, out=0.0022, step=1)
    h.tuck(gamb)
    manche, serre = bras(h, (0.090, 0.082, 0.070, 0.063, 0.047), 'drap', 'drap_tunique_manche', -0.466, -0.050, -0.150, 0.0545, 0.0455, 0.032, 'drap_galon_poignet', seed=43)
    braie = h.leg_cloth((0.094, 0.087, 0.076, 0.069, 0.056), 'laine', to=-0.640, ease=0.07, stretch=1.06, seed=4)
    h.trousers(braie, 'laine_chausse', (420, 460), cuff=0.0)
    f = C.shoe(h, 'cuir_bottine', 'botte', 0.176, (900, 420), width=1.00, loose=0.004, cuff=0.030, heel=0.010)

    env = h.envelope([gamb])
    for (ring, a), s in zip(h.armholes(gamb, 'gambison'), (1, -1)):        # épaulettes : des languettes crénelées en haut de la manche
        if s < 0:
            continue
        aileron(h, ring, 'drap_galon_aile')
    h.belt(env, taille, 0.050, 'cuir_ceinture', buckle={'mat': 'metal_laiton', 'x': 0.0, 'r': 0.0040}, thick=0.0062)
    bag = L.Kitbag()
    for a in np.linspace(0.46, math.tau - 0.46, 17):
        o, _ = out_at(a)
        K.dome(bag, 'metal_laiton', env.around(taille, a) + o * 0.0080, o, 0.0074, 0.5, 8, 2)
    ys = np.linspace(1.402, taille + 0.060, 7)                             # boutons de laiton, sur le côté de la poitrine
    for y in ys:
        p = env.front(0.134 - 0.012 * (1.40 - y), y)
        n = env.normal([p], 0.02)[0].astype(float)
        K.dome(bag, 'metal_laiton', p + n * 0.0012, n, 0.0092, 0.62, 10, 2)
    h.add('torse', bag, 'laitons', 55)
    pan_de_ceinture(h, env, 'cuir_ceinture_pan', 'metal_laiton', -0.052, taille - 0.014, taille - 0.205, 0.034)
    aumoniere(h, env, taille - 0.012, 0.95)
    bag = L.Kitbag()
    G = W.bracer(bag, 'cuir_brassard', serre, -0.050, -0.150, 0.0, rim='metal_laiton', laces=None)
    for y in (-0.076, -0.124):                                              # deux sangles bouclées
        K.closed_tube(bag, 'cuir_ceinture_pan', np.array([serre(y, a, 0.0042) for a in np.linspace(0, math.tau, 18, endpoint=False)]), 0.0052, 6, (0, 1.0, 0))
        a = 1.9
        p = serre(y, a, 0.0095)
        o = np.array([math.sin(a), 0, -math.cos(a)])
        K.buckle(bag, 'metal_laiton', p, o, np.cross([0, 1.0, 0], o), 0.017, 0.016, 0.0017)
    h.add('avant_bras_d', bag, 'brassards', 45)
    bag = L.Kitbag()                                                        # la patte de la bottine
    y = C.GROUND + 0.128
    ring = np.array([f.around(y + 0.004 * math.cos(a), a, (0.0, 0.012)) + np.array([math.sin(a), 0, -math.cos(a)]) * 0.0030 for a in np.linspace(0, math.tau, 20, endpoint=False)])
    K.closed_tube(bag, 'cuir_ceinture_pan', ring, 0.0066, 6, (0, 1.0, 0))
    p = ring[4]
    o = np.array([math.sin(4 / 20 * math.tau), 0, -math.cos(4 / 20 * math.tau)])
    K.buckle(bag, 'metal_laiton', p + o * 0.006, o, np.cross([0, 1.0, 0], o), 0.021, 0.019, 0.0021)
    h.add('tibia_d' if y > C.ANKLE + 0.004 else 'pied_d', bag, 'patte_bottine', 45)

    couture = gamb.spot(1.20, 0.72)[1]

    def tunique(t):
        c, hh = Mt.quilt(t, gris(148), gamb.wide / 34, 743, thread=gris(178), puff=0.0034, deep=0.42, wear=0.45, dirt=0.18, dirt_at=Mt.low(bas, bas + 0.14), dirt_color=(84, 78, 70))
        return Mt.seam(t, c, hh, couture, 'V', 0.0022, 0.0, depth=0.0016, wide=gamb.wide, limit=lambda q: (q.P[:, 1] > taille).astype(F))
    h.recipes['drap_tunique'] = tunique
    h.recipes['drap_tunique_manche'] = lambda t: Mt.quilt(t, gris(146), manche.wide / 10, 744, thread=gris(176), puff=0.0030, deep=0.42, wear=0.45)
    h.recipes['drap_galon_bas'] = lambda t: Mt.cloth(t, gris(132), gris(104), 'serge', 0.0022, wear=0.3, seed=745)
    h.recipes['drap_galon_col'] = brode(gamb, col, 'grecque', 0.030, 746, 'high', fond=126, fil=182, lisere=98)
    h.recipes['drap_galon_poignet'] = brode(manche, 0.032, 'grecque', 0.030, 747, fond=126, fil=182, lisere=98)
    h.recipes['drap_galon_aile'] = lambda t: Mt.cloth(t, gris(134), gris(106), 'serge', 0.0022, wear=0.4, seed=748)
    h.recipes['laine_chausse'] = lambda t: Mt.cloth(t, (58, 56, 60), (44, 44, 48), 'serge', 0.0024, wear=0.35, dirt=0.25, seed=749)
    h.recipes.update({'cuir_bottine': lambda t: Mt.boot(t, (44, 22, 18), (96, 50, 37), 4, mud=0.16, ground=C.GROUND), 'cuir_ceinture': cuir(ROUX, 8, 0.050, stitch=0.010), 'cuir_ceinture_pan': cuir(ROUX, 9), 'cuir_bourse': cuir(ROUX, 12), 'cuir_brassard': cuir(BRUN, 13)})
    fournitures(h, 2)
    return gamb, manche


def creneaux(m, dents, part=0.46):
    """0 sur un merlon, 1 dans un créneau, colonne par colonne."""
    return ((np.arange(m) / m * dents) % 1 < part).astype(float)


def aileron(h, ring, mat, long_=0.040, creux=0.021, dents=6, epais=0.0052):
    """Une aile crénelée cousue en haut de la manche, d'un bout à l'autre de l'épaule."""
    c = ring.mean(0)
    top = [i for i in range(len(ring)) if ring[i][1] > c[1] + 0.004]
    line = L.spline(ring[sorted(top, key=lambda i: ring[i][2])], 60)
    pas = []                                                                # les bords des merlons sont francs : deux colonnes au même endroit
    for j in range(dents):
        a, b = (j + 0.10) / dents, (j + 0.90) / dents
        pas += [(a - 0.012 / dents, creux), (a, long_), ((a + b) / 2, long_ * 1.04), (b, long_), (b + 0.012 / dents, creux)]
    rows = []
    for u, ln in pas:
        p = np.array([np.interp(u, np.linspace(0, 1, 60), line[:, k]) for k in range(3)])
        o = L.unit((p - c) * [0.25, 1.0, 1.0])
        d = np.array([1.0, -0.34, 0.0])
        d = L.unit(d - o * (d @ o))
        at = lambda l, e: p + d * (l - 0.010) + o * (0.0035 + 0.010 * math.sin(min(l / 0.040, 1) * math.pi * 0.62) + e)
        rows.append([at(0.0, 0.0), at(ln * 0.5, 0.0), at(ln, 0.0), at(ln + 0.0012, epais * 0.5), at(ln, epais), at(ln * 0.5, epais), at(0.0, epais * 0.6)])
    G = np.array(rows)
    bag = L.Kitbag()
    bag.grid(mat, G, L.arc_length(G[:, 4]), np.array([0, 0.02, 0.04, 0.043, 0.046, 0.066, 0.086, 0.09]), closed=True, caps=True)
    h.add('bras_d', bag_to(bag, A.SHOULDER), 'epaulettes', 40)


def bag_to(bag, at):
    """Un sac de pièces construites au repère du corps, ramenées à celui d'une articulation."""
    at = np.asarray(at, F)
    for vs, _, _, _ in bag.parts.values():
        vs[:] = [v - at for v in vs]
    return bag


def aumoniere(h, env, y, angle):
    """Une bourse plate à rabat, au fermoir de laiton."""
    o, s = out_at(angle)
    p = env.around(y - 0.055, angle) + o * 0.024
    bag = L.Kitbag()
    up = np.array([0, 1.0, 0])
    prof = [(-0.062, 0.030, 0.012), (-0.050, 0.047, 0.020), (-0.020, 0.054, 0.024), (0.020, 0.052, 0.021), (0.046, 0.046, 0.014), (0.052, 0.040, 0.006)]
    a = np.linspace(0, math.tau, 16, endpoint=False)
    rows = [np.array([p + up * q[0] + s * q[1] * np.sign(math.cos(b)) * abs(math.cos(b)) ** 0.7 + o * q[2] * math.sin(b) for b in a]) for q in prof]
    rows = [np.repeat(rows[0].mean(0)[None], 16, 0)] + rows + [np.repeat(rows[-1].mean(0)[None], 16, 0)]
    bag.grid('cuir_bourse', np.array(rows), np.linspace(0, 0.13, len(rows)), np.linspace(0, 0.20, 17), closed=True)
    flap = []                                                               # le rabat, un peu décollé
    for q, w, d in ((0.054, 0.046, 0.004), (0.050, 0.055, 0.020), (0.022, 0.058, 0.0275), (-0.008, 0.050, 0.0285), (-0.024, 0.030, 0.0265)):
        flap.append([p + up * (q - 0.010 * (x * x) * (q < 0.03)) + s * w * x + o * (d - 0.010 * x * x) for x in np.linspace(-1, 1, 9)])
    bag.grid('cuir_rabat', np.array(flap), np.linspace(0, 0.09, 5), np.linspace(-0.05, 0.05, 9))
    c = p - up * 0.010 + o * 0.0310
    K.dome(bag, 'metal_laiton', c, o, 0.0098, 0.45, 10, 2)
    for x in (-0.028, 0.028):                                               # deux passants
        L.tube(bag, 'cuir_ceinture_pan', [p + s * x + up * 0.044 + o * 0.012, p + s * x + up * 0.072 + o * 0.006, p + s * x + up * 0.086 - o * 0.012], [0.0085, 0.0085, 0.0085], 6, flat=0.35, up=o)
    h.add('bas', bag, 'aumoniere', 50, sheets=())
    h.recipes['cuir_rabat'] = cuir(((50, 24, 20), (106, 50, 40)), 16, 0.112, stitch=0.009)


def greves(h, f_):
    """73.3 : long chandail à torsades sur une jupe de toile à voile, ceinture de corde, guêtres de phoque."""
    bas, taille = (0.600, 0.980) if f_ else (0.655, 0.955)
    toile = h.wear(1.440, bas - 0.090, belt=(taille, 0.020), fabric='lin', ease=0.10, stretch=1.02, flare=0.125 if f_ else 0.105, m=128, seed=751)
    h.garment(toile, 'lin_voile', (0, 1100), name='toile', hem=0.012, collar=0, show=0.800, hem_mat='lin_voile_ourlet')
    env0 = h.envelope([toile])
    pull = h.wear(1.500, bas, belt=(taille, 0.022), over=env0, neck=E.neckline(-0.016, 0.012), fabric='laine', ease=0.12, stretch=1.05, flare=0.110 if f_ else 0.085, m=136, seed=752, lift=0.010)
    h.garment(pull, 'laine_tunique', (1700, 1600), taille + 0.004, 'chandail', hem=0, collar=0.034, collar_mat='laine_galon_col')
    galon(h, pull, 'bas', 'chandail_ourlet', 'laine_galon_bas', 0.060, out=0.0028)
    h.tuck(pull)
    manche, serre = bras(h, (0.084, 0.080, 0.074, 0.067, 0.048), 'laine', 'laine_tunique_manche', -0.468, -0.050, -0.132, 0.0550, 0.0480, 0.044, 'laine_galon_poignet', ease=0.12, seed=45)
    braie = h.leg_cloth((0.096, 0.099, 0.100, 0.094, 0.060), 'lin', to=-0.545, ease=0.20, stretch=1.16, seed=6)
    h.trousers(braie, 'lin_braie', (480, 420), cuff=0.0)
    g = guetre(h, 'phoque_guetre', -0.112, -0.306, (0.0660, 0.0640, 0.0570, 0.0520), 640, seed=3)
    bag = L.Kitbag()                                                        # liens croisés autour de la guêtre
    for s, ph in ((1, 0.0), (-1, math.pi)):
        pts = []
        for i in range(25):
            u = i / 24
            y = -0.126 - 0.166 * u
            a = ph + s * math.tau * 1.5 * u
            p = g.around(y, a, (0.0, 0.013))
            if p is not None:
                pts.append(p + np.array([math.sin(a), 0, -math.cos(a)]) * 0.0018)
        L.tube(bag, 'corde', np.array(pts), 0.0030, 5, ref=K.CORD)
    for y in (-0.122, -0.296):
        K.coil(bag, 'corde', g, y, y - 0.010, 2.0, 0.0030, center=(0.0, 0.013), sides=5, seed=2, ref=K.CORD)
    h.add('tibia_d', bag, 'liens_guetre', 55)
    f = C.shoe(h, 'phoque_soulier', 'soulier', 0.100, (1000, 0), width=1.05, loose=0.005, heel=0.0)
    C.laces(h, f, 'lacet', count=4)

    env = h.envelope([toile, pull])
    h.rope_belt(env, taille, 0.0066, 'corde', turns=3, knot=0.22, ends=(0.230, 0.180))
    bag = L.Kitbag()
    p = env.front(-0.045, taille)
    n = env.normal([p], 0.03)[0].astype(float)
    a, b = p + n * 0.020 + [-0.030, 0.010, 0], p + n * 0.020 + [0.030, -0.010, 0]
    L.tube(bag, 'os_cabillot', [a, a * 0.75 + b * 0.25, (a + b) / 2, a * 0.25 + b * 0.75, b], [0.0050, 0.0082, 0.0066, 0.0082, 0.0050], 8)
    h.add('torse', bag, 'cabillot', 50)
    h.pouch(env, taille - 0.018, 1.02, 'phoque_bourse', 380, seed=7, scale=1.05)
    bag = L.Kitbag()                                                        # un flotteur de verre dans son filet
    o, s = out_at(-0.92)
    c = env.around(taille - 0.105, -0.92) + o * 0.040
    K.ball(bag, 'verre_flotteur', c, 0.031, (0, 1.0, 0), 9, 14)
    for m in range(4):
        ang = m * math.pi / 4
        u = np.array([math.cos(ang), 0, math.sin(ang)])
        K.closed_tube(bag, 'corde_fine', [c + (u * math.cos(q) + np.array([0, 1.0, 0]) * math.sin(q)) * 0.0325 for q in np.linspace(0, math.tau, 18, endpoint=False)], 0.0014, 4, None)
    K.closed_tube(bag, 'corde_fine', TT.cercle(c, (0, 1.0, 0), 0.0326, 18), 0.0014, 4, None)
    q = env.around(taille - 0.006, -0.92) + o * 0.016
    K.rope(bag, 'corde', [q, (q + c) / 2 + o * 0.006 + [0, 0.014, 0], c + [0, 0.030, 0]], 0.0030, 8, 5)
    h.add('bas', bag, 'flotteur', 60)
    bag = L.Kitbag()                                                        # corde enroulée aux avant-bras
    tours = 7
    line = [serre(-0.052 - 0.080 * u, math.tau * tours * u, 0.0030) for u in np.linspace(0, 1, tours * 13)]
    L.tube(bag, 'corde', np.array(line), 0.0056, 6, ref=K.CORD)
    h.add('avant_bras_d', bag, 'brassards', 60)

    k = pull.wide
    v = lambda a: float(pull.spot(1.15, a)[1])
    cols = [v(a) for a in (0.98, 1.50, 2.02, 2.60, -0.98, -1.50, -2.02, -2.60)]
    calme = lambda t: (np.abs((t.V - v(0.0) + k / 2) % k - k / 2) < 0.125).astype(F)
    h.recipes['laine_tunique'] = tricot(142, cols, 0.052, 0.086, 753, wide=k, calme=calme)
    h.recipes['laine_tunique_manche'] = tricot(140, [manche.wide * 0.25, manche.wide * 0.75, 0.0, manche.wide * 0.5], 0.044, 0.076, 754, wide=manche.wide)
    h.recipes['laine_galon_bas'] = cotes(140, 0.0125, 755)
    h.recipes['laine_galon_col'] = cotes(142, 0.0115, 756)
    h.recipes['laine_galon_poignet'] = cotes(140, 0.0115, 757)
    h.recipes['lin_voile'] = lambda t: Mt.cloth(t, (150, 138, 112), (128, 118, 96), 'toile', 0.0026, wear=0.55, dirt=0.45, dirt_at=Mt.low(bas - 0.09, bas + 0.03), seed=758)
    h.recipes['lin_voile_ourlet'] = lambda t: Mt.cloth(t, (128, 116, 92), (108, 98, 78), 'toile', 0.0026, wear=0.5, dirt=0.5, seed=759)
    h.recipes['lin_braie'] = lambda t: Mt.cloth(t, (84, 82, 76), (66, 64, 60), 'toile', 0.0028, wear=0.6, dirt=0.40, seed=760)
    h.recipes['phoque_guetre'] = lambda t: phoque(t, 3)
    h.recipes['phoque_bourse'] = lambda t: phoque(t, 5, (62, 57, 50), (118, 108, 92))
    h.recipes['phoque_soulier'] = lambda t: Mt.boot(t, (42, 34, 27), (88, 69, 50), 6, mud=0.18, ground=C.GROUND)
    fournitures(h, 3)
    h.cord_swatch('lacet', (50, 40, 30), (124, 98, 70))
    return pull, manche


TENUES = {1: brumes, 2: bourgs, 3: greves}
ZONES_TENUE = {'laine_tunique': TUNIQUE, 'drap_tunique': TUNIQUE, 'laine_galon': GALON, 'drap_galon': GALON}
COUPE = {1: ('crete', 'pleine', 'tresses'), 2: ('courts', 'courte', 'queue'), 3: ('courts', 'pleine', 'longs')}      # sa tête à lui, sur ce modèle


def corps(k, sexe, out, draft):
    h = TT.nouvelle(k, sexe, '73-%d%s' % (k, sexe), draft)
    TT.tete(h, k, COUPE[k][0 if sexe == 'h' else 2], COUPE[k][1] if sexe == 'h' else None, plein=True)
    h.hands('poing', 'poing', bar=0.0145, bar_left=0.0130, red=0.6, veins=0.3 if sexe == 'h' else 0.05, dirt=0.12)
    haut, _ = TENUES[k](h, sexe == 'f')
    pickle.dump({c: np.asarray(getattr(haut, c)[:4], float) for c in 'PN'}, open(out + '.pkl', 'wb'))
    return finir(h, out, CHOIX['choix'][k]['titre'], {**TT.ZONES_TETE, **ZONES_TENUE})


# --- La planche --------------------------------------------------------------------------

def vu(sexe, tenue, peau, cheveux, cap, tete=None, **more):
    return {'personne': '/tmp/w/73/73-{k}' + sexe, 'teinte': {'tenue': tenue, 'peau': peau, 'cheveux': cheveux}, 'fond': 'ardoise', 'main': 'fists', 'cap': cap, 'look': [0, 0.90, 0], 'half': 1.00, **({'tete': '/tmp/w/74/74-{k}_' + tete} if tete else {}), **more}


VUES = {
    'groupe': [('r0_0', 0.5), ('r0_1', 0.5)], 'groupe_haut': 600,
    'rangs': [(900, [vu('h', 'grenat', 'halee', 'chatain', -28, 'h_courts'), vu('f', 'lagon', 'claire', 'roux', 28, 'f_tresses'), vu('h', 'azur', 'brune', 'noir', 152, 'h_longs'), vu('f', 'ivoire', 'doree', 'noir', -150, 'f_queue')]),
              (480, [vu('h', 'grenat', 'halee', 'chatain', -18, 'h_courts', look=[0, 1.18, 0], half=0.34), vu('h', 'azur', 'brune', 'noir', 38, look=[0, 0.86, 0], half=0.30), vu('f', 'lagon', 'claire', 'roux', 30, look=[0, 0.66, 0], half=0.30), vu('h', 'grenat', 'halee', 'chatain', -40, look=[0, 0.24, 0], half=0.30)])],
    'jeu': {'main': 'fists', 'armure': 0, 'qui': 3, 'fond': 'ardoise', 'cap': -28, 'look': [0, 0.93, 0], 'half': 1.02},
}
CHOIX = {'numero': 73, 'element': 'Le corps et la tunique du joueur', 'choix': {
    1: {'titre': 'Le voyageur des brumes', 'texte': "tunique de laine à larges galons d'entrelacs, ceinture à anneau d'argent, brassards lacés, bandes de laine aux jambes"},
    2: {'titre': 'Le voyageur des bourgs', 'texte': 'gambison matelassé à col droit, boutons de laiton sur le côté, bas crénelé, aumônière et bottines à boucle'},
    3: {'titre': 'Le voyageur des grèves', 'texte': 'long chandail à torsades sur une toile de voile, ceinture de corde, flotteur de verre, guêtres de phoque'}}}


if __name__ == '__main__':
    for q in sys.argv[2].split(','):
        for sexe in (q[1:] or 'hf'):
            corps(int(q[0]), sexe, os.path.join(sys.argv[1], '73-%s%s' % (q[0], sexe)), 'brouillon' in sys.argv)
