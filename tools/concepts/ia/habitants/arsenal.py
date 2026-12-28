"""Armes et armures : lames, lances, épées et fourreaux, boucliers, arbalète, casques, plates, mailles
et écailles, pour le milicien et le soldat.
Objet tenu : la poignée est à l'origine, le long de z, la pointe vers -z ; +y est le dos de la main."""
from habitant import *  # noqa: F401,F403
from mathutils.bvhtree import BVHTree

import coiffes as Q
import colportage as CP
import drapes as D
import metiers as J
import objets as O


# --- Lames ---------------------------------------------------------------------------

def blade(bag, mat, at, way, flat, profile, thick=0.0045, fuller=0.0, curve=0.0, single=False):
    """Lame forgée. at : sa base ; way : vers la pointe ; flat : normale du plat ; profile :
    [(distance, demi-largeur, part de l'épaisseur)...] ; fuller : creux de la gouttière (part) ;
    curve : flèche au bout, côté du tranchant (m) ; single : un seul tranchant (couteau)."""
    w = L.unit(np.asarray(way, float))
    n = np.asarray(flat, float)
    n = L.unit(n - w * (n @ w))
    e = np.cross(w, n)
    if single:
        ring = [(-1, 0.0), (-0.1, 0.55), (0.72, 1.0), (1, 0.85), (1, -0.85), (0.72, -1.0), (-0.1, -0.55)]
    elif fuller:
        ring = [(-1, 0), (-0.52, 0.9), (-0.30, 1.0), (0, 1 - fuller), (0.30, 1.0), (0.52, 0.9), (1, 0), (0.52, -0.9), (0.30, -1.0), (0, fuller - 1), (-0.30, -1.0), (-0.52, -0.9)]
    else:
        ring = [(-1, 0), (-0.40, 0.62), (0, 1.0), (0.40, 0.62), (1, 0), (0.40, -0.62), (0, -1.0), (-0.40, -0.62)]
    at, long = np.asarray(at, float), profile[-1][0]
    rows = [[at + w * d + e * (curve * (d / long) ** 2 + x * hw) + n * (y * thick * k) for x, y in ring] for d, hw, k in profile]
    P = np.array(rows)
    V = L.arc_length(np.vstack([P[len(P) // 2], P[len(P) // 2][:1]]))
    bag.grid(mat, P, np.array([d for d, _, _ in profile]), V, closed=True, caps=True)


def spear(bag, butt=0.92, tip=-1.14, leaf=(0.250, 0.029), r=0.0135, wood='bois_hampe', metal='metal_lance', cord=None, wings=0.0, seed=1, sides=8):
    """Lance de guerre : hampe de frêne, douille rivetée, fer en feuille à arête, talon ferré.
    leaf : longueur et demi-largeur du fer ; wings : ailerons d'arrêt (m) ; cord : lien sous la douille."""
    ln, wide = leaf
    base = tip + ln
    O.stick(bag, wood, [(0.002, 0, butt), (-0.004, 0.003, butt * 0.45), (0.003, -0.002, -0.05), (-0.002, 0.003, -0.5), (0, 0, base + 0.09)], r * 1.04, r * 0.90, knots=4, sides=sides, seed=seed, n=15)
    O.lathe(bag, metal, (0, 0, base + 0.128), (0, 0, -1.0), [(r * 0.86, 0.0), (r * 1.20, 0.001), (r * 1.24, 0.007), (r * 1.10, 0.012), (r * 0.98, 0.070), (r * 0.66, 0.118), (r * 0.52, 0.140)], 10)
    for s in (-1, 1):
        K.dome(bag, metal, (0, s * r * 1.02, base + 0.095), (0, s, 0), 0.0036, 0.7, 6, 1)
        if wings:
            blade(bag, metal, (s * r * 0.6, 0, base + 0.062), (s, 0, -0.25), (0, 1.0, 0), [(0, 0.010, 1.0), (wings * 0.6, 0.008, 0.9), (wings, 0.003, 0.4)], 0.0040)
    blade(bag, metal, (0, 0, base + 0.004), (0, 0, -1.0), (0, 1.0, 0), [(0.0, 0.0070, 1.25), (ln * 0.10, 0.0085, 1.15), (ln * 0.24, wide * 0.82, 1.0), (ln * 0.36, wide, 0.95), (ln * 0.55, wide * 0.86, 0.85), (ln * 0.76, wide * 0.55, 0.72), (ln * 0.92, wide * 0.22, 0.50), (ln, 0.0006, 0.10)], 0.0075)
    O.lathe(bag, metal, (0, 0, butt - 0.050), (0, 0, 1.0), [(r * 0.90, 0.0), (r * 1.16, 0.001), (r * 1.12, 0.030), (r * 0.80, 0.058), (0.0006, 0.088)], 9)
    if cord:
        CP.lash(bag, cord, (0, 0, base + 0.150), (0, 0, 1.0), r * 0.96, turns=5, cord=0.0036)


def lashed_knife(bag, butt=0.90, tip=-1.02, r=0.0140, wood='bois_hampe', metal='metal_couteau', handle='bois_manche', cord='corde', seed=1):
    """Lance de fortune : un grand couteau de cuisine ficelé au bout d'un manche."""
    O.stick(bag, wood, [(0.004, 0, butt), (-0.010, 0.004, butt * 0.4), (0.006, -0.004, -0.10), (-0.006, 0.002, -0.48), (0, 0, tip + 0.215)], r * 1.05, r * 0.86, knots=9, sides=8, seed=seed, n=20)
    z = tip + 0.300
    up = r * 0.90 + 0.007
    J.section(bag, handle, [(0, up, z + 0.055), (0, up, z), (0, up, z - 0.062)], [0.0125, 0.0115, 0.0130], [0.0080, 0.0085, 0.0075], (0, 1.0, 0), 8, power=3.0)
    for k in (-0.030, 0.012, 0.040):
        for s in (-1, 1):
            K.dome(bag, metal, (0, up + s * 0.0080, z + k), (0, s, 0), 0.0030, 0.5, 5, 1)
    blade(bag, metal, (0, up, z - 0.060), (0, 0, -1.0), (0, 1.0, 0), [(0, 0.0160, 1.0), (0.018, 0.0225, 1.0), (0.090, 0.0225, 0.9), (0.160, 0.0195, 0.8), (0.205, 0.0125, 0.6), (0.232, 0.0014, 0.25)], 0.0026, curve=0.006, single=True)
    for k in (0.040, 0.004, -0.034):                                         # trois ligatures de corde
        pts = []
        for a in np.linspace(0, math.tau * 3, 34):
            y0 = up * 0.5
            pts.append((math.cos(a) * (r + 0.0045), y0 + math.sin(a) * (up * 0.5 + 0.0125), z + k - 0.0042 * a / math.tau + 0.006))
        L.tube(bag, cord, pts, 0.0030, 4)


def sword(bag, long=0.800, wide=0.0240, grip=0.104, guard=0.098, metal='metal_lame', hilt='metal_garde', leather='cuir_poignee', wire='metal_garde', droop=0.012, fuller=0.45, pommel='disque', scale=1.0):
    """Épée droite à deux tranchants. guard : demi-longueur de la garde ; droop : ses bouts penchent
    vers la lame ; pommel : disque, noix ou poisson."""
    z0 = -grip * 0.50
    blade(bag, metal, (0, 0, z0 - 0.008), (0, 0, -1.0), (0, 1.0, 0), [(0, wide * 1.02, 1.0), (long * 0.12, wide, 1.0), (long * 0.55, wide * 0.84, 0.90), (long * 0.80, wide * 0.68, 0.78), (long * 0.93, wide * 0.44, 0.60), (long, 0.0006, 0.10)], 0.0048, fuller)
    x = np.linspace(-1, 1, 9)
    pts = [(q * guard, 0, z0 - 0.008 - droop * abs(q) ** 2.2) for q in x]
    J.section(bag, hilt, pts, 0.0062 + 0.0034 * np.abs(x) ** 3 + 0.0030 * np.exp(-(x / 0.2) ** 2), 0.0062 + 0.0022 * np.exp(-(x / 0.2) ** 2), (0, 1.0, 0), 8, power=3.2)
    g = np.linspace(0, 1, 9)
    ring = 0.0118 + 0.0016 * np.sin(g * math.pi) + 0.0014 * (np.abs(g - 0.5) < 0.07)
    J.section(bag, leather, [(0, 0, z0 - 0.001 + q * (grip + 0.004)) for q in g], ring, ring * 0.80, (0, 1.0, 0), 9)
    for q in (0.06, 0.50, 0.94):                                             # bagues de fil
        O.lathe(bag, wire, (0, 0, z0 + q * grip - 0.003), (0, 0, 1.0), [(0.0118, 0.0), (0.0146, 0.001), (0.0146, 0.005), (0.0118, 0.006)], 10, (0, 1, 0), wobble=lambda t, k: 1 - 0.17 * np.abs(np.cos(t)))
    z1 = z0 + grip + 0.004
    if pommel == 'disque':
        O.lathe(bag, hilt, (0, -0.0125, z1 + 0.018), (0, 1.0, 0), [(0.0005, 0.0), (0.011, 0.0005), (0.0165, 0.0040), (0.0215, 0.0085), (0.0225, 0.0125), (0.0215, 0.0165), (0.0165, 0.0210), (0.011, 0.0245), (0.0005, 0.0250)], 16, (0, 0, 1.0))
    else:
        O.lathe(bag, hilt, (0, 0, z1 - 0.002), (0, 0, 1.0), [(0.0095, 0.0), (0.0150, 0.006), (0.0200, 0.016), (0.0195, 0.024), (0.0130, 0.034), (0.0060, 0.038), (0.0050, 0.042), (0.0004, 0.044)], 10, (0, 1, 0), wobble=lambda t, k: 1 - 0.16 * np.abs(np.cos(t)))


# Un long fourreau ne plie pas avec l'étoffe : tout ce qui le compose a une matière à ce nom (STIFF, soft_joints.gd).
RAIDE = {'cuir_fourreau': 'cuir_fourreau_long', 'metal_garde': 'metal_fourreau_long', 'cuir_ceinture': 'cuir_fourreau_long_sangle'}
LONG = 0.35


def scabbard(h, env, angle=-1.30, y=0.955, long=0.740, lean=0.34, leather='cuir_fourreau', metal='metal_garde', strap='cuir_ceinture', piece='bas', hilt=None, out=0.030, name='fourreau', wide=0.0285, slings=True):
    """Fourreau pendu au ceinturon. angle : place autour de la taille (négatif : à sa gauche) ; lean :
    la pointe part en arrière ; hilt : lame rengainée (kwargs de sword), sinon il est vide ; slings :
    deux courroies, ou un simple passant (dague)."""
    if long > LONG:
        leather, metal, strap = (RAIDE.get(mat, mat) for mat in (leather, metal, strap))
    n = np.array([math.sin(angle), 0, -math.cos(angle)])
    p = env.around(y, angle) + n * out
    way = L.unit(np.array([n[0] * 0.05, -1.0, lean]))
    q = env.around(max(y - 0.16, env.ax[1][0] + 0.02), angle)
    if q is not None:                                                        # il suit la jupe sans la traverser
        low = q + n * out * 0.8
        way = L.unit(np.array([(low - p)[0] / 0.16, -1.0, lean]))
    bag = L.Kitbag()
    d = np.array([0, 0.10, 0.36, 0.72, 0.94, 1.0]) * long
    w = np.array([1.0, 1.0, 0.92, 0.80, 0.62, 0.40]) * wide
    J.section(bag, leather, [p + way * v for v in d], w, [0.0105, 0.0105, 0.0098, 0.0090, 0.0080, 0.0050], n, 10, power=2.6)
    J.section(bag, metal, [p - way * 0.006, p - way * 0.002, p + way * 0.048, p + way * 0.052], np.array([0.90, 1.12, 1.10, 0.98]) * wide, [0.0095, 0.0128, 0.0126, 0.0105], n, 10, power=2.6)
    e = p + way * long
    J.section(bag, metal, [e - way * 0.110, e - way * 0.106, e - way * 0.02, e + way * 0.006, e + way * 0.014], np.array([0.72, 0.84, 0.58, 0.34, 0.10]) * wide, [0.0090, 0.0108, 0.0085, 0.0070, 0.0030], n, 10, power=2.6)
    side = L.unit(np.cross(n, way))
    if not slings:
        L.tube(bag, strap, [p - way * 0.004 + n * wide * 0.52, p - way * 0.030 + n * wide * 0.30, p - way * 0.046 - n * wide * 0.30], 0.0036, 5, n=5, flat=2.6, up=tuple(side))
    for f, reach in ((0.030, 0.050), (0.150, 0.120)) if slings else ():       # deux courroies vers le ceinturon
        a = p + way * f
        CP.lash(bag, strap, a, way, wide * 0.82, turns=2, cord=0.0070)
        s = 1 if side[2] < 0 else -1
        b = env.around(y + 0.022, angle + (0.22 if f < 0.1 else -0.42) * (1 if angle < 0 else -1))
        if b is not None:
            L.tube(bag, strap, [a + side * s * wide * 0.8 * (1 if f < 0.1 else -1) + n * 0.004, (a + b) / 2 + n * 0.012, b + n * 0.004], 0.0036, 5, n=5, flat=2.4, up=tuple(np.cross(way, n)))
    h.add(piece, bag, name, 45)
    if hilt is not None:
        held = L.Kitbag()
        sword(held, long=0.05, **hilt)
        put(h, piece, held, name + '_poignee', p - way * hilt.get('grip', 0.104) * 0.5, way, n)
    return p, way, n


def put(h, piece, bag, name, at, tip, back, angle=45, sheets=()):
    """Range un objet modelé dans le repère de la main (pointe -z, dos +y) ailleurs sur le corps :
    at, où va son origine ; tip, où regarde sa pointe ; back, où regarde son dos."""
    z = -L.unit(np.asarray(tip, float))
    y = np.asarray(back, float)
    y = L.unit(y - z * (y @ z))
    R = np.stack([np.cross(y, z), y, z], 1)
    obs = h.add(piece, bag, name, angle, sheets=sheets)
    for ob in obs:
        L.set_points(ob, (L.points(ob).astype(float) @ R.T + np.asarray(at, float)).astype(F))
    return obs


def harpoon(bag, butt=0.90, tip=-1.12, r=0.0140, wood='bois_hampe', bone='os_harpon', cord='corde', metal=None, seed=1):
    """Harpon des côtes : tête d'os barbelée, ligaturée, et sa ligne qui court le long de la hampe."""
    O.stick(bag, wood, [(0.003, 0, butt), (-0.004, 0.003, butt * 0.4), (0.004, 0, -0.10), (-0.003, 0.002, -0.50), (0, 0, tip + 0.235)], r * 1.05, r * 0.88, knots=6, sides=8, seed=seed, n=17)
    prof = [(0.0, 0.0085, 1.2), (0.05, 0.0100, 1.2)]
    blade(bag, bone, (0, 0, tip + 0.300), (0, 0, -1.0), (0, 1.0, 0), prof + [(0.12, 0.0125, 1.1), (0.20, 0.0150, 0.95), (0.25, 0.0120, 0.8), (0.285, 0.0070, 0.55), (0.300, 0.0006, 0.2)], 0.0090)
    for k, (s, z) in enumerate(((1, 0.085), (-1, 0.118), (1, 0.150), (-1, 0.182))):       # barbelures, un côté puis l'autre
        p = np.array([s * 0.0085, 0, tip + z])
        blade(bag, bone, p, (s * 0.62, 0, 0.80), (0, 1.0, 0), [(0, 0.0120, 1.0), (0.018, 0.0090, 0.8), (0.040, 0.0008, 0.3)], 0.0062)
    if metal:
        blade(bag, metal, (0, 0, tip + 0.030), (0, 0, -1.0), (0, 1.0, 0), [(0, 0.0080, 1.2), (0.020, 0.0150, 0.9), (0.060, 0.0006, 0.2)], 0.0035)
    CP.lash(bag, cord, (0, 0, tip + 0.262), (0, 0, 1.0), r * 0.92, turns=7, cord=0.0036)
    for z in (-0.32, 0.18):
        CP.lash(bag, cord, (0, 0, z), (0, 0, 1.0), r * 1.0, turns=3, cord=0.0034)
    K.rope(bag, cord, [(r * 0.9, 0.004, tip + 0.24), (r * 1.35, 0.010, tip + 0.34), (r * 1.15, 0.004, -0.52), (r * 1.02, 0.002, -0.33)], 0.0030, 18, 4)


# --- Boucliers -----------------------------------------------------------------------

FACES = ('bois_bouclier', 'bois_ecu', 'bois_pavois', 'bois_dos', 'cuir_dos')       # nappes ouvertes, à donner à h.add(sheets=)


def rim_of(bag, mat, line, r=0.006, sides=6):
    """Bordure ronde le long d'un contour fermé."""
    K.closed_tube(bag, mat, line, r, sides, None)


def round_shield(bag, at, normal, up, r=0.290, bulge=0.12, face='bois_bouclier', boss='metal_umbo', rim='cuir_orle', back='bois_dos', studs='metal_umbo', nails=10, thick=0.011, grip=True, sides=26):
    """Bouclier rond en planches. Peinture de la face : S vers le bas, V à droite, centre en
    (r, 0). boss : umbo (None : aucun) ; studs : clous du bord ; envers : traverses et poignée. Rend
    son repère (droite, haut, dehors)."""
    n = L.unit(np.asarray(normal, float))
    v = np.asarray(up, float)
    v = L.unit(v - n * (v @ n))
    s = np.cross(v, n)
    C = np.asarray(at, float)
    a = np.arange(sides) / sides * math.tau
    ring = lambda q, z: C + n * z + (np.cos(a)[:, None] * s + np.sin(a)[:, None] * v) * r * q

    def plate(mat, prof, out):
        verts = [C + n * prof[0][1]]
        par = [(r, 0.0)]
        for q, z in prof[1:]:
            verts += list(ring(q, z))
            par += [(r - math.sin(b) * r * q, math.cos(b) * r * q) for b in a]
        faces = [(0, 1 + k, 1 + (k + 1) % sides) for k in range(sides)]
        for j in range(len(prof) - 2):
            for k in range(sides):
                l = (k + 1) % sides
                faces.append((1 + j * sides + k, 1 + (j + 1) * sides + k, 1 + (j + 1) * sides + l, 1 + j * sides + l))
        V = np.array(verts)
        f0 = faces[0]
        if np.cross(V[f0[1]] - V[f0[0]], V[f0[2]] - V[f0[0]]) @ out < 0:
            faces = [f[::-1] for f in faces]
        bag.add(mat, V, faces, [par[i] for f in faces for i in f])
    h = bulge * r
    z = lambda q: h * (1 - q * q)
    plate(face, [(0, z(0)), (0.34, z(0.34)), (0.68, z(0.68)), (1.0, z(1.0))], n)
    plate(back, [(0, z(0) - thick), (0.5, z(0.5) - thick), (1.0, z(1.0) - thick)], -n)
    rim_of(bag, rim, ring(1.0, -thick * 0.5), thick * 0.78, 6)
    if boss:
        O.lathe(bag, boss, C + n * (z(0.25) - 0.002), n, [(r * 0.300, 0.0), (r * 0.295, 0.0035), (r * 0.225, 0.0050), (r * 0.205, 0.010), (r * 0.190, 0.026), (r * 0.150, 0.043), (r * 0.080, 0.053), (0.0006, 0.056)], 18, tuple(v))
        for b in np.arange(6) / 6 * math.tau + 0.26:
            K.dome(bag, boss, C + n * (z(0.26) + 0.0020) + (math.cos(b) * s + math.sin(b) * v) * r * 0.262, n, 0.0052, 0.7, 6, 1)
    for b in np.arange(nails) / nails * math.tau:
        K.dome(bag, studs, C + n * z(0.90) + (math.cos(b) * s + math.sin(b) * v) * r * 0.90, n, 0.0056, 0.7, 6, 1)
    if grip:
        for q in (-0.42, 0.42):
            CP.box(bag, 'bois_poignee', C + v * r * q + n * (z(0.75) - thick - 0.006), (r * 0.62, 0.014, 0.006), (s, v, n))
        J.section(bag, 'bois_poignee', [C + v * r * q + n * (z(q) - thick - 0.012) for q in (-0.55, -0.2, 0.0, 0.2, 0.55)], [0.014, 0.012, 0.012, 0.012, 0.014], 0.010, tuple(n), 8)
    return s, v, n


def heater(bag, at, normal, up, half=0.215, tall=0.600, bend=0.050, face='bois_ecu', back='cuir_dos', rim='cuir_orle', straps='cuir_enarmes', thick=0.010, rows=11, cols=11, top=0.40, dip=0.010):
    """Écu en pointe, cintré. at : milieu ; peinture : S du haut (0) vers la pointe, V à droite (0 au
    milieu). dip : le bord du haut se creuse. Rend (point(u, v), contour)."""
    n = L.unit(np.asarray(normal, float))
    v = np.asarray(up, float)
    v = L.unit(v - n * (v @ n))
    s = np.cross(v, n)
    C = np.asarray(at, float)

    def width(q):
        k = np.clip((q - 0.30) / 0.70, 0, 1)
        return half * np.maximum(1 - k ** 2.15, 0.0) ** 0.80 * (1 - 0.015 * np.sin(np.clip(q / 0.3, 0, 1) * math.pi)) + 0.0008

    def point(q, x, off=0.0):
        w = float(width(np.array(q)))
        X = x * w
        return C + s * X + v * (tall * (top - q) - dip * (1 - x * x) * max(1 - q / 0.20, 0)) + n * (bend * (0.45 - (X / half) ** 2) + 0.012 * math.sin(math.pi * q) + off)
    u = np.linspace(0, 1, rows) ** 0.92
    x = np.linspace(-1, 1, cols)
    G = np.array([[point(q, k) for k in x] for q in u])
    B_ = np.array([[point(q, k, -thick) for k in x] for q in u])
    V = np.array([[k * float(width(np.array(q))) for k in x] for q in u])
    for mat, P, out in ((face, G, n), (back, B_, -n)):
        flip = np.cross(P[0, -1] - P[0, 0], P[3, 0] - P[0, 0]) @ out < 0
        faces, uvs = [], []
        for i in range(rows - 1):
            for k in range(cols - 1):
                f = [(i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)]
                f = f[::-1] if flip else f
                faces.append(tuple(a * cols + b for a, b in f))
                uvs += [(u[a] * tall, V[a, b]) for a, b in f]
        bag.add(mat, P.reshape(-1, 3), faces, uvs)
    mid = (G + B_) / 2
    line = np.concatenate([mid[0], mid[1:-1, -1], mid[-1:, cols // 2], mid[1:-1, 0][::-1]])
    rim_of(bag, rim, K.resample(line, 44, True), thick * 0.74, 6)
    for q, w in ((0.20, 0.42), (0.56, 0.42)):                                # énarmes
        a, b = point(q, -w, -thick - 0.002), point(q, w, -thick - 0.002)
        L.tube(bag, straps, [a, a * 0.75 + b * 0.25 - n * 0.040, (a + b) / 2 - n * 0.052, a * 0.25 + b * 0.75 - n * 0.040, b], 0.0040, 6, n=9, flat=3.0, up=tuple(-n))
    return point, line


def pavise(bag, at, normal, up, half=0.225, tall=0.900, bend=0.050, ridge=0.030, face='bois_pavois', back='bois_dos', rim='cuir_orle', thick=0.012, rows=9):
    """Pavois : grand bouclier de siège, haut arrondi, nervure au milieu. Peinture : S du haut vers le
    bas, V à droite (0 au milieu)."""
    n = L.unit(np.asarray(normal, float))
    v = np.asarray(up, float)
    v = L.unit(v - n * (v @ n))
    s = np.cross(v, n)
    C = np.asarray(at, float)
    x = np.array([-1, -0.72, -0.44, -0.20, -0.12, 0.0, 0.12, 0.20, 0.44, 0.72, 1.0])
    prof = -bend * x ** 2 + ridge * np.clip(1 - (np.abs(x) / 0.17) ** 2, 0, 1) ** 0.6
    u = np.linspace(0, 1, rows)

    def sheet(off):
        P = []
        for q in u:
            y = tall * (0.5 - q) - np.where(q < 0.5, 0.060 * np.abs(x) ** 2.6 * (1 - 2 * q), 0.0)
            w = half * (1 - 0.06 * q)
            P.append(C + s * (x * w)[:, None] + v * y[:, None] + n * (prof + off)[:, None])
        return np.array(P)
    G, B_ = sheet(0.0), sheet(-thick)
    import negoce as N
    N.facing(bag, face, G, u * tall, x * half, n)
    N.facing(bag, back, B_, u * tall, x * half, -n)
    mid = (G + B_) / 2
    line = np.concatenate([mid[0], mid[1:-1, -1], mid[-1][::-1], mid[1:-1, 0][::-1]])
    K.closed_tube(bag, rim, K.resample(line, 60, True), thick * 0.72, 6, None)
    return G


# --- Arbalète ------------------------------------------------------------------------

def crossbow(bag, wood='bois_arbrier', steel='metal_arc', horn='os_noix', cord='corde_arc', leather='cuir_etrier', span=0.335, front=-0.420, butt=0.300, loaded=True, bolt=('bois_trait', 'metal_trait', 'plume_trait')):
    """Arbalète de rempart. L'origine est à la poignée, sous la détente ; +y est le dessus."""
    z = np.array([butt, butt - 0.03, 0.12, 0.0, -0.10, -0.20, -0.32, front])
    J.section(bag, wood, [(0, y, q) for q, y in zip(z, (-0.012, -0.012, -0.006, 0.0, 0.004, 0.006, 0.006, 0.006))], [0.0150, 0.0175, 0.0150, 0.0135, 0.0165, 0.0170, 0.0160, 0.0165], [0.0230, 0.0275, 0.0200, 0.0160, 0.0200, 0.0205, 0.0185, 0.0210], (0, 1.0, 0), 10, power=3.4)
    O.lathe(bag, horn, (-0.0115, 0.0235, -0.170), (1.0, 0, 0), [(0.0004, 0.0), (0.0110, 0.0005), (0.0120, 0.003), (0.0120, 0.020), (0.0110, 0.0225), (0.0004, 0.023)], 12, (0, 1, 0))
    for s in (-1, 1):                                                        # platines
        CP.box(bag, steel, (s * 0.0172, 0.004, -0.165), (0.0014, 0.0115, 0.036), ((1.0, 0, 0), (0, 1.0, 0), (0, 0, 1.0)))
        for q in (-0.190, -0.140):
            K.dome(bag, steel, (s * 0.0186, 0.004, q), (s, 0, 0), 0.0036, 0.6, 6, 1)
    L.tube(bag, steel, [(0, -0.016, -0.150), (0, -0.034, -0.110), (0, -0.040, -0.030), (0, -0.044, 0.060), (0, -0.056, 0.130)], [0.0046, 0.0048, 0.0044, 0.0042, 0.0038], 6, n=9, flat=1.8, up=(0, 1, 0))
    k = np.linspace(-1, 1, 15)
    bow = [(q * span, 0.010, front + 0.020 + 0.120 * abs(q) ** 1.75 - 0.018 * max(abs(q) - 0.90, 0) / 0.10) for q in k]
    J.section(bag, steel, bow, 0.0150 - 0.0085 * np.abs(k) ** 1.3, 0.0062 - 0.0026 * np.abs(k), (0, 0, 1.0), 8, power=3.0)
    for s in (-1, 1):                                                        # brides de corde qui tiennent l'arc
        for q in (0.0, 0.0085, 0.0170):
            K.closed_tube(bag, cord, [(s * 0.022 + math.cos(a) * 0.0045, 0.006 + math.sin(a) * 0.0245, front + 0.018 + q + 0.0030 * math.cos(a)) for a in np.linspace(0, math.tau, 12, endpoint=False)], 0.0036, 4, (0, 0, 1.0))
    a, b = np.array(bow[1]) + [0.004, 0.004, 0.003], np.array(bow[-2]) + [-0.004, 0.004, 0.003]
    nut = np.array([0, 0.0320, -0.176]) if loaded else np.array([0, 0.0300, float(a[2]) + 0.004])
    L.tube(bag, cord, [a - [0.018, 0, 0.004], a, nut, b, b + [0.018, 0, -0.004]], [0.0020, 0.0027, 0.0030, 0.0027, 0.0020], 5)
    ring = [(math.cos(q) * 0.034, 0.006, front - 0.012 - 0.050 * (0.5 + 0.5 * math.sin(q)) * 1.25) for q in np.linspace(-math.pi / 2, 1.5 * math.pi, 18, endpoint=False)]
    K.closed_tube(bag, steel, ring, 0.0052, 6, (0, 1.0, 0))
    CP.lash(bag, leather, (0, 0.006, front + 0.006), (0, 0, 1.0), 0.0195, turns=2, cord=0.0055)
    if loaded:
        quarrel(bag, (0, 0.0330, -0.180), (0, 0, -1.0), (0, 1.0, 0), 0.300, *bolt)


def quarrel(bag, at, way, up, long=0.300, wood='bois_trait', metal='metal_trait', vane='plume_trait'):
    """Carreau d'arbalète : at, le talon ; way : vers la pointe."""
    w, u, s = O.basis(way, up)
    at = np.asarray(at, float)
    L.tube(bag, wood, [at, at + w * long * 0.5, at + w * (long - 0.030)], [0.0046, 0.0054, 0.0048], 6)
    O.lathe(bag, metal, at + w * (long - 0.046), w, [(0.0050, 0.0), (0.0064, 0.001), (0.0060, 0.016), (0.0088, 0.022), (0.0070, 0.034), (0.0004, 0.060)], 4, tuple(u))
    for k in (-1, 1):                                                        # ailettes de cuir
        d = L.unit(s * k + u * 0.35)
        P = np.array([[at + w * z + d * (0.004 + y) for y in (0.0, r_)] for z, r_ in ((0.010, 0.004), (0.030, 0.0125), (0.070, 0.0105), (0.092, 0.001))])
        n = np.cross(d, w)
        ring = np.concatenate([P + n * 0.0007, (P - n * 0.0007)[:, ::-1]], 1)
        bag.grid(vane, ring, np.array([0, 0.02, 0.06, 0.082]), np.array([0, 0.011, 0.012, 0.023, 0.024]), closed=True, caps=True)


def quiver(h, env, angle=1.15, y=0.900, tall=0.250, leather='cuir_carquois', metal='metal_garde', bolts=7, piece='bas', lean=0.16, name='carquois', bolt=('bois_trait', 'metal_trait', 'plume_trait'), seed=1):
    """Carquois évasé vers le bas, au ceinturon, plein de carreaux pointe en bas."""
    rnd = np.random.default_rng(seed)
    n = np.array([math.sin(angle), 0, -math.cos(angle)])
    p = env.around(y, angle) + n * 0.044
    q = env.around(max(y - tall, env.ax[1][0] + 0.02), angle)
    low = (q if q is not None else p) + n * 0.052
    way = L.unit(np.array([(low - p)[0], -tall, (low - p)[2] + lean * tall]))
    bag = L.Kitbag()
    J.section(bag, leather, [p, p + way * 0.004, p + way * tall * 0.4, p + way * tall * 0.97, p + way * tall], [0.036, 0.038, 0.042, 0.056, 0.054], [0.022, 0.024, 0.026, 0.032, 0.030], tuple(n), 12, power=2.6)
    J.section(bag, metal, [p + way * 0.001, p + way * 0.003, p + way * 0.018, p + way * 0.020], [0.0370, 0.0405, 0.0412, 0.0385], [0.0230, 0.0262, 0.0268, 0.0245], tuple(n), 12, power=2.6)
    s = L.unit(np.cross(way, n))
    CP.lash(bag, leather, p + way * tall * 0.55, way, 0.044, turns=2, cord=0.0060)
    for k in range(bolts):
        x, d = (k % 4 - 1.5) * 0.0165 + rnd.uniform(-0.002, 0.002), (0.009 if k < 4 else -0.009)
        a = p + s * x + n * d - way * rnd.uniform(0.060, 0.085)
        t = L.unit(way + s * rnd.uniform(-0.06, 0.06) + n * rnd.uniform(-0.03, 0.05))
        L.tube(bag, bolt[0], [a, a + t * 0.10], [0.0046, 0.0052], 5)
        for j in (-1, 1):
            u = L.unit(s * j * 0.8 + n * (0.6 if k % 2 else -0.6))
            P = np.array([[a + t * z + u * (0.004 + y_) for y_ in (0.0, r_)] for z, r_ in ((0.006, 0.004), (0.022, 0.0120), (0.052, 0.0100), (0.066, 0.001))])
            m = np.cross(u, t)
            bag.grid(bolt[2], np.concatenate([P + m * 0.0007, (P - m * 0.0007)[:, ::-1]], 1), np.array([0, 0.016, 0.046, 0.060]), np.array([0, 0.011, 0.012, 0.023, 0.024]), closed=True, caps=True)
    h.add(piece, bag, name, 45)
    return p, way, n


# --- Casques -------------------------------------------------------------------------

def kettle(h, mat='metal_casque', y=46.0, tilt=0.0, roll=0.0, size=1.0, center=(0, -5), under='cuir_coiffe', rivets=12, brim=34.0, drop=17.0, tall=84.0, dents=(), strap='cuir_jugulaire', name='casque', turn=0.4, hang=False, tuck=0.003, over=None):
    """Chapel de fer : timbre à arête, bord en pente, rivets, jugulaire. y : hauteur du bord (mm) ;
    brim, drop : largeur et pente du bord (mm) ; dents : [(angle, hauteur, creux mm)...] ; hang : la
    jugulaire pend, défaite ; over : volume de la barbe, si elle passe dessus. À poser après visage().
    Rend le Crown (peau et cheveux s'arrêtent dessous)."""
    hd = h.head
    k = size
    crown = [(12 * k, tall), (32 * k, tall - 4), (54 * k, tall - 16), (71 * k, tall - 36), (81 * k, tall - 58), (86.5 * k, 6), (88 * k, 1)]

    def shape(a, z):
        q = 5.5 * np.exp(-(np.sin(a) / 0.16) ** 2) * np.clip((z - 6) / 30, 0, 1)              # l'arête, d'avant en arrière
        return q - 0.5 * dint(a, z)

    def dint(a, z):
        q = np.zeros(np.shape(a))
        for b, y1, deep in dents:
            q = q + deep * np.exp(-(((a - b + math.pi) % math.tau - math.pi) / 0.42) ** 2 - ((z - y1) / 15.0) ** 2)
        return q
    edge = 88 * k
    rows = [(edge + 2, -1.0), (edge + brim * 0.30, -drop * 0.30), (edge + brim * 0.72, -drop * 0.78), (edge + brim, -drop)]
    wave = lambda a, part: part * (1.6 * np.sin(2 * a + 0.6) + 1.0 * np.sin(3 * a + 2.0) + 2.5 * np.cos(2 * a) * turn)
    G = Q.brimmed(h, mat, crown, rows, y=y, tilt=tilt, roll=roll, center=center, squash=(0.96, 1.16), wave=wave, dent=shape, dint=dint, under=under, name=name, sides=36, thick=1.8)
    cr = Q.Crown(h, G, 7)
    cr.trim(h, tuck)
    bag = L.Kitbag()
    K.closed_tube(bag, mat, G[-1] - np.array([0, 0.0010, 0]), 0.0032, 5, None)
    base = np.asarray(G[7], float)
    c = base.mean(0)
    for j in range(rivets):
        i = int(j * len(base) / rivets)
        p = (np.asarray(G[6][i], float) + base[i]) / 2
        n = L.unit((p - c) * np.array([1, 0.1, 1]))
        K.dome(bag, mat, p + n * 0.0006, n, 0.0046, 0.65, 6, 1)
    h.add('tete', bag, name + '_rivets', 50)
    if strap:
        bag = L.Kitbag()
        for side in (-1, 1):
            pts = [(side * 78, y - 3, 2), (side * 82, 6, 16), (side * 76, -44, 34), (side * 58, -92, 48)] + ([] if hang else [(side * 26, -122, 58), (0, -128, 62)])
            line = np.array([hd.at(*q) for q in pts])
            o = hd.at(0, -20, 0)
            fit = []
            for q in L.spline(line, 16):                                     # posée sur la joue (ou sur la barbe)
                d = q - o
                far = o + L.unit(d) * 0.22
                hit = (over or hd.field).cast(far, o - far)
                fit.append(q if hit is None else hit + L.unit(d) * (0.0068 if over else 0.0028))
            fit = np.array(fit)
            if hang:
                fit = np.concatenate([fit[:9], [fit[8] + np.array([side * 0.004, -0.030 * j, -0.004 * j]) for j in range(1, 4)]])
            L.tube(bag, strap, K.smooth_line(fit, 2), 0.0021, 6, flat=3.6, up=np.array([L.unit(q - o) for q in K.smooth_line(fit, 2)]))
            K.dome(bag, mat, fit[1], L.unit(fit[1] - o), 0.0050, 0.6, 7, 1)
        if not hang:
            K.buckle(bag, 'metal_boucle', fit[-5] + L.unit(fit[-5] - o) * 0.003, L.unit(fit[-5] - o), L.unit(fit[-4] - fit[-6]), 0.017, 0.020, 0.0016)
        h.add('tete', bag, name + '_jugulaire', 60)
    return cr


def bascinet(h, mat='metal_casque', line=(40.0, 30.0, -58.0), cheek=(0.98, 1.16), low=-64.0, peak=(170.0, -40.0), half=(90.0, 105.0, 107.0), sides=40, rows=15, name='bacinet', trim='metal_garde', under='cuir_coiffe', rivets=9):
    """Bacinet ouvert, forgé d'une pièce : le timbre, en pointe et à arête, descend sur les joues et la
    nuque. line : bord au front, au bord des yeux, sur la nuque (mm) ; cheek : angles (rad) où le bord
    tombe vers la mâchoire ; peak : hauteur et recul de la pointe ; half : demi-largeur, avant, arrière.
    Rend le bord et cachee(points, side), vrai pour ce que le casque couvre ; side : marge (rad) derrière la joue, qu'on voit de biais."""
    hd = h.head
    brow_y = 36.0

    def edge(a):
        b = np.abs((np.asarray(a, float) + math.pi) % math.tau - math.pi)
        t = np.clip((b - cheek[0]) / (cheek[1] - cheek[0]), 0, 1)
        t = t * t * (3 - 2 * t)
        brow = line[0] + (line[1] - line[0]) * np.clip(b / cheek[0], 0, 1) ** 2
        back = low + (line[2] - low) * np.clip((b - cheek[1]) / (math.pi - cheek[1]), 0, 1) ** 1.5
        return brow * (1 - t) + back * t

    def at(y, a, off=0.0):
        """Le dehors du timbre à la hauteur y (mm), à chaque angle ; off : décalage (mm)."""
        u, t = np.clip((y - brow_y) / (peak[0] - brow_y), 0, 1), np.clip((brow_y - y) / 100.0, 0, 1)
        k = (1 - u ** 2.0) ** 0.86                                          # une ogive, dont le sommet recule
        nape = t * t * (3 - 2 * t)
        s, c = np.sin(a), np.cos(a)
        deep = np.where(c > 0, half[1], half[2] - 19.0 * nape)
        r = ((np.abs(s) / (half[0] - 4.0 * nape)) ** 2.2 + (np.abs(c) / deep) ** 2.2) ** (-1 / 2.2) * k
        r = r + 2.2 * np.exp(-(s / 0.13) ** 2) * np.clip(k * 3, 0, 1) + off
        return hd.pts(np.stack([r * s, y, peak[1] * u ** 1.6 + r * c - 5.0], 1).tolist())
    b = np.concatenate([np.linspace(0, cheek[0] - 0.05, sides // 7), np.linspace(cheek[0], cheek[1], 6), np.linspace(cheek[1] + 0.09, math.pi, sides // 3)])
    a = np.concatenate([-b[:0:-1], b[:-1]])                                  # plus de colonnes là où le bord tombe
    e = edge(a)
    way = np.linspace(0, 1, rows)
    way = 0.45 * way + 0.55 * way ** 1.7
    G = np.array([at(peak[0] + (e - peak[0]) * w, a, 2.4 * L.step(0.93, 1.0, w)) for w in way])
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))])
    V = np.concatenate([a, a[:1] + math.tau]) * 0.10 * hd.scale
    bag = L.Kitbag()
    bag.grid(mat, G, S, V, closed=True)
    inner = np.array([G[-1]] + [at(e + up, a, off) for up, off in ((0.5, -1.0), (12.0, -5.0), (34.0, -7.0))])
    bag.grid(under, inner, np.array([0.0, 0.004, 0.016, 0.038]), V, closed=True)
    h.add('tete', bag, name, 60, fix=False)
    bag = L.Kitbag()
    K.closed_tube(bag, trim, at(e + 1.0, a, 3.0), 0.0034, 6, None)
    for q in np.linspace(cheek[1] + 0.12, math.tau - cheek[1] - 0.12, rivets):
        p = at(edge([q]) + 13.0, np.array([q]))[0]
        n = L.unit(p - hd.at(0, float(edge(q)) + 8.0, -5))
        K.dome(bag, trim, p, n, 0.0050, 0.7, 7, 1)
    h.add('tete', bag, name + '_bord', 60)

    def hidden(v, side=0.0):
        q, y, _ = Q.around(hd, np.asarray(v, float))
        b = np.abs((q + math.pi) % math.tau - math.pi)
        return y > edge(np.maximum(b - side, 0)) + 8
    return G[-1], hidden


# --- Plates --------------------------------------------------------------------------

def shell(bag, mat, G, thick=0.0035, rim=None, r=0.0034, flat=None):
    """Plaque d'armure : la grille G (rang, colonne, 3), fermée par-derrière, et son bord roulé. Le
    dehors est du côté de flat (point opposé : le membre)."""
    G = np.asarray(G, float)
    du, dv = np.gradient(G, axis=0), np.gradient(G, axis=1)
    N = L.unit(np.cross(dv, du))
    c = np.asarray(flat, float)
    if (N * (G - c)).sum() < 0:
        G = G[:, ::-1]
        du, dv = np.gradient(G, axis=0), np.gradient(G, axis=1)
        N = L.unit(np.cross(dv, du))
    n, m = G.shape[:2]
    loop = np.concatenate([G, (G - N * thick)[:, ::-1]], 1)
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[:, m // 2], axis=0), axis=1))])
    v = L.arc_length(G[n // 2])
    V = np.concatenate([v, v[-1] + thick + v, [2 * v[-1] + 2 * thick]])
    first, last = loop[:1].copy(), loop[-1:].copy()
    first[0, m:], last[0, m:] = first[0, :m][::-1], last[0, :m][::-1]        # les deux bouts se referment
    bag.grid(mat, np.concatenate([first, loop, last]), np.concatenate([[S[0] - thick], S, [S[-1] + thick]]), V, closed=True)
    if rim:
        line = np.concatenate([G[0], G[1:-1, -1], G[-1][::-1], G[1:-1, 0][::-1]]) - 0.0
        K.closed_tube(bag, rim, line, r, 5, None)
    return N


def over_shoulder(h):
    """Ce qui habille déjà l'épaule droite, buste et haut du bras, dans son repère : loin(origine, sens)
    rend la distance de l'étoffe la plus haute (nan : rien)."""
    first, V, T = 0, [], []
    for piece, at in (('torse', np.asarray(A.SHOULDER, float)), ('bras_d', np.zeros(3))):
        for ob in h.pieces[piece]:
            v, t = maille.triangles(ob)
            v = v - at
            t = t[np.linalg.norm(v[t].mean(1), axis=1) < 0.26]
            if len(t) and not ob.name.endswith('_envers'):
                V.append(v)
                T.append(t + first)
                first += len(v)
    tree = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(T).tolist())

    def far(o, d, reach=0.24):
        p, _, _, s = tree.ray_cast((np.asarray(o) + np.asarray(d) * reach).tolist(), (-np.asarray(d)).tolist(), reach)
        return np.nan if p is None else reach - s
    return far


def spaulder(bag, mat, rim='metal_garde', lames=4, center=(-0.022, -0.020, 0.0), radii=(0.098, 0.088, 0.094), turn=(-0.42, 1.95), half=1.28, k=1.0, cols=11, lap=0.12, flare=0.007, rivet=True, fit=None, room=0.004):
    """Épaulière à lames, dans le repère de l'épaule droite : des bandes qui se recouvrent, du cou vers
    le bras. radii : demi-axes (dehors, haut, avant) ; turn : angles (0 : le dessus) ; half : ouverture
    vers l'avant et l'arrière (rad) ; fit (over_shoulder) : elle épouse ce qui est porté dessous, à room
    près, sans en suivre les plis."""
    C, R = np.asarray(center, float), np.asarray(radii, float) * k
    cuts = np.linspace(turn[0], turn[1], lames + 1)
    phi = np.linspace(-half, half, cols)

    def ray(q, p):
        """D'où part la plaque à l'angle q, dans quel sens, et à quelle distance si rien ne la porte."""
        d = R * np.array([math.sin(min(q, 1.5)) * math.cos(p), math.cos(min(q, 1.5)) * math.cos(p), math.sin(p)])
        low = np.array([-0.10, -1.0, 0]) * max(q - 1.5, 0) * R[1]            # plus bas, les lames suivent le bras
        return C + low, L.unit(d), float(np.linalg.norm(d))
    if fit:
        qs, ps = np.meshgrid(np.linspace(turn[0] - 0.05, turn[1] + 0.05, 17), np.linspace(-half, half, 13), indexing='ij')
        raw = np.array([fit(*ray(q, p)[:2]) for q, p in zip(qs.ravel(), ps.ravel())])
        ok = np.isfinite(raw)
        terms = lambda q, p: np.stack([np.ones_like(q), q, q * q, q ** 3, np.abs(p) ** 2, p, p * p * p, q * p * p, q * p, p ** 4], -1)
        A_, w = terms(qs.ravel()[ok], ps.ravel()[ok]), np.ones(ok.sum())
        for _ in range(12):                                                  # une surface lisse, par-dessus presque tous les plis
            c = np.linalg.lstsq(A_ * w[:, None], raw[ok] * w, rcond=None)[0]
            w = np.where(raw[ok] > A_ @ c, 6.0, 1.0)
        size = lambda q, p: float(terms(np.float64(q), np.float64(p)) @ c) + room
    else:
        size = lambda q, p: ray(q, p)[2]

    def at(q, p, off):
        o, d, _ = ray(q, p)
        return o + d * (size(q, p) + off)
    for j in range(lames):
        a, b = cuts[j] - (0 if j == 0 else lap), cuts[j + 1]
        off = 0.0015 * (lames - j)
        rows = [(a, off), ((a + b) / 2, off + 0.0025), (b - 0.06, off + 0.0035), (b, off + flare)]
        w = 1.0 - 0.10 * abs(j - 1.0)
        G = np.array([[at(q, p * w, o) for p in phi] for q, o in rows])
        shell(bag, mat, G, 0.0032, rim if j == lames - 1 else None, 0.0030, C + np.array([0, -0.03, 0]))
        if rivet and j:
            for p in (-half * 0.84 * w, half * 0.84 * w):
                e = at(cuts[j] - 0.02, p, off + 0.0035)
                K.dome(bag, rim, e, L.unit(e - C), 0.0044, 0.7, 6, 1)


def poleyn(bag, mat, surface, rim='metal_garde', strap='cuir_sangle', y=0.0, tall=0.070, half=1.15, bulge=0.017, wing=0.026):
    """Genouillère, dans le repère du genou droit, posée sur surface(y, angle, écart) : une coquille
    bombée à arête, une aile dehors (wing), deux courroies derrière. tall, half : demi-hauteur (m) et
    demi-ouverture (rad) ; bulge : bombé (m)."""
    u, v = np.linspace(-1.0, 1.0, 9), np.linspace(-1.0, 1.0, 9)
    dome = lambda a, b: bulge * (1 - a * a) ** 0.6 * (1 - b * b) ** 0.5 + 0.005 * math.exp(-(b / 0.14) ** 2) * (1 - a * a)
    base = np.array([[surface(y + a * tall, b * half, 0.0) for b in v] for a in u[::-1]])
    for _ in range(3):                                                       # la plaque ne suit pas les plis
        base[1:-1] = base[1:-1] * 0.4 + (base[:-2] + base[2:]) * 0.3
    way = np.array([[math.sin(b * half), 0, -math.cos(b * half)] for b in v])
    G = base + way[None] * np.array([[0.0055 + dome(a, b) for b in v] for a in u[::-1]])[..., None]
    back = G.mean((0, 1)) + np.array([0, 0, 0.06])
    shell(bag, mat, G, 0.0032, rim, 0.0030, back)
    if wing:                                                                 # aile en éventail, côté dehors
        o = np.asarray(surface(y, half * 0.96, 0.006), float)
        fan = np.array([[o + np.array([0.002 + wing * q * (0.75 + 0.25 * math.cos(3 * b)), math.sin(b) * (0.024 + wing * 0.9 * q), 0.004 + 0.026 * q - math.cos(b) * 0.006]) for b in np.linspace(-1.15, 1.15, 7)] for q in (0.0, 0.5, 1.0)])
        shell(bag, mat, fan, 0.0028, rim, 0.0024, o - np.array([0, 0, -0.10]))
    if strap:
        for dy in (-0.62 * tall, 0.62 * tall):
            pts = np.array([surface(y + dy, b, 0.0035) for b in np.linspace(half * 0.92, math.tau - half * 0.92, 11)])
            c = pts.mean(0)
            L.tube(bag, strap, pts, 0.0032, 6, flat=2.8, up=np.array([L.unit((p - c) * np.array([1, 0, 1]) + 1e-6) for p in pts]))


def on_cloth(cloth, shift=0.0, reach=2):
    """Surface d'une manche ou d'une jambe d'étoffe, pour y poser du cuir ou du métal : point(hauteur,
    angle, écart) ; angle 0 : devant, + : dehors. shift : hauteur du repère voulu dans celui de l'étoffe
    (EL, KN) ; reach : rangs voisins, pour passer par-dessus les plis."""
    axis, P = np.asarray(cloth.axis, float), np.asarray(cloth.P, float)
    o = P - axis[:, None]
    a, r = np.arctan2(o[:, :, 0], -o[:, :, 2]), np.hypot(o[:, :, 0], o[:, :, 2])
    grid = np.linspace(-math.pi, math.pi, 48, endpoint=False)
    R = np.array([np.interp(grid, np.sort(a[i]), r[i][np.argsort(a[i])], period=math.tau) for i in range(len(P))])
    R = np.max([np.roll(R[np.clip(np.arange(len(R)) + d, 0, len(R) - 1)], e, 1) for d in range(-reach, reach + 1) for e in (-1, 0, 1)], 0)
    R = (np.roll(R, 1, 1) + R + np.roll(R, -1, 1)) / 3
    order = np.argsort(axis[:, 1])

    def point(y, b, off=0.0):
        k = np.interp(y + shift, axis[order, 1], order.astype(float))
        i = int(np.clip(math.floor(k), 0, len(P) - 2))
        f = k - i
        rr = (1 - f) * np.interp(b, grid, R[i], period=math.tau) + f * np.interp(b, grid, R[i + 1], period=math.tau)
        c = (1 - f) * axis[i] + f * axis[i + 1]
        return c + np.array([math.sin(b), 0, -math.cos(b)]) * (rr + off) - [0, shift, 0]
    return point


def cinch(cloth, y0, y1, r0, r1, shift=0.0, soft=0.022):
    """Serre une manche sous un brassard, avant h.sleeve : de y0 à y1 (repère voulu) son rayon tombe à
    r0, r1 ; elle regonfle de part et d'autre, sur soft (m). Rend la surface où poser le cuir."""
    axis = np.asarray(cloth.axis, float)
    size = lambda y: np.interp(y, [y1, y0], [r1, r0])
    for i, c in enumerate(axis):
        y = float(c[1]) - shift
        k = float(L.step(soft, 0.0, max(y - y0, y1 - y, 0.0)))
        if k > 0:
            o = np.asarray(cloth.P[i], float) - c
            f = np.minimum(1.0, (size(y) - 0.0030) / np.maximum(np.hypot(o[:, 0], o[:, 2]), 1e-6))
            cloth.P[i] = c + o * np.stack([1 - k + k * f, np.ones(len(o)), 1 - k + k * f], 1)
    D.refresh(cloth)
    order = np.argsort(axis[:, 1])

    def point(y, b, off=0.0):
        c = np.array([np.interp(y + shift, axis[order, 1], axis[order, k]) for k in range(3)])
        return c + np.array([math.sin(b), 0, -math.cos(b)]) * (size(y) + off) - [0, shift, 0]
    return point


def on_field(field, z=0.004, far=0.13, back=0.050, shift=0.0):
    """La même chose sur un volume (tige de botte, bras nu)."""
    def point(y, b, off=0.0):
        c, d = np.array([0.0, y + shift, z]), np.array([math.sin(b), 0, -math.cos(b)])
        p = field.cast(c + d * far, -d)
        return (c + d * back if p is None else np.asarray(p, float)) + d * off - [0, shift, 0]
    return point


def greave(bag, mat, surface, y0=-0.085, y1=-0.330, half=1.55, rows=6, cols=9, lift=0.006, rim='metal_garde', keel=0.005, straps='cuir_sangle'):
    """Grève : plaque sur le devant du tibia, posée sur surface(y, angle) (repère du genou droit)."""
    a = np.linspace(-half, half, cols)
    G = np.array([[surface(y, b, lift + keel * math.exp(-(b / 0.22) ** 2)) for b in a] for y in np.linspace(y0, y1, rows)])
    G[1:-1] = G[1:-1] * 0.4 + (G[:-2] + G[2:]) * 0.3                         # la plaque file droit d'un pli à l'autre
    shell(bag, mat, G, 0.0032, rim, 0.0030, G.mean((0, 1)) + np.array([0, 0, 0.05]))
    if straps:
        for i in (1, rows - 2):
            y = float(G[i, :, 1].mean())
            pts = np.array([surface(y, b, lift * 0.6) for b in np.linspace(half * 0.96, math.tau - half * 0.96, 10)])
            c = pts.mean(0)
            L.tube(bag, straps, pts, 0.0030, 6, flat=2.8, up=np.array([L.unit((p - c) * np.array([1, 0, 1]) + 1e-6) for p in pts]))
    return G


def bracer(bag, mat, surface, y0=-0.060, y1=-0.205, lift=0.006, rows=5, sides=16, rim=None, laces=None, seam=math.pi):
    """Brassard d'avant-bras, posé sur surface(y, angle) (repère du coude). laces : lacet croisé le
    long de la fente (seam : son angle, pi : dessous)."""
    a = np.linspace(0, math.tau, sides, endpoint=False) + seam
    G = np.array([[surface(y, b, lift) for b in a] for y in np.linspace(y0, y1, rows)])
    c = G.mean(1, keepdims=True)
    n = np.concatenate([G[:1] + (c[:1] - G[:1]) * 0.16, G, G[-1:] + (c[-1:] - G[-1:]) * 0.16])
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(n, axis=0), axis=2).mean(1))])
    V = L.arc_length(np.vstack([G[rows // 2], G[rows // 2][:1]]))
    bag.grid(mat, n, S, V, closed=True)
    if rim:
        for i in (0, -1):
            K.closed_tube(bag, rim, G[i], 0.0034, 5, (0, 1.0, 0))
    if laces:
        d = np.array([math.sin(seam), 0, -math.cos(seam)])
        e = np.cross([0, 1.0, 0], d)
        line = np.array([surface(y, seam, lift) for y in np.linspace(y0 - 0.010, y1 + 0.010, 6)])
        for p, q in zip(line, line[1:]):
            for s in (-1, 1):
                L.tube(bag, laces, [p + e * s * 0.011 + d * 0.0014, (p + q) / 2 + d * 0.0042, q - e * s * 0.011 + d * 0.0014], 0.0016, 4)
    return G


def mail_coif(h, mat='metal_camail', opening=(60.0, 80.0, -16.0), thick=6.5, low=-150.0, tris=1500, name='camail'):
    """Camail de mailles, au plus près de la tête, sous un casque."""
    return Q.hood(h, mat, opening=opening, thick=thick, back=4.0, low=low, tris=tris, folds=0.0, name=name)


# --- Peintures -----------------------------------------------------------------------

def scales(low, high, wide=0.030, row=0.023, seed=0, dark=(24, 24, 24), rings=0.4, spots=0.5, shine=(196, 200, 190), stitch=None, tone=0.35):
    """Écailles cousues en rangs, comme un toit : S descend, V fait le tour. rings : stries de
    croissance ; spots : taches ; stitch : couleur du fil en haut de chaque écaille."""
    low, high = np.asarray(low, F), np.asarray(high, F)

    def paint(t):
        n1, n2 = Mt.noise(t, 9, 3, seed + 1), Mt.noise(t, 70, 2, seed + 2)
        c = np.tile(np.asarray(dark, F), (len(t), 1))
        h = np.full(len(t), -0.0012, F)
        done = np.zeros(len(t), bool)
        long = 1.80
        shade = np.ones(len(t), F)
        base = np.floor(t.S / row)
        for back in (1, 0):                                                  # l'écaille du rang d'au-dessus couvre celle-ci
            i = base - back
            y = (t.S - i * row) / (row * long)
            u = t.V / wide + 0.5 * (i % 2)
            j = np.floor(u)
            x = (u - j - 0.5) * 2
            end = 1 - 0.52 * (1 - np.sqrt(np.clip(1 - x * x, 0, 1)))
            d = end - y                                                      # au-dessus du bord arrondi
            on = (d > 0) & ~done
            k = L.gnoise(np.stack([i * 1.37, j * 2.11, 0 * i + seed], 1).astype(F), seed + 3)
            f = np.clip(0.42 + tone * 1.4 * k + 0.22 * n1 + 0.40 * (y - 0.5) + 0.10 * n2, 0, 1)
            q = L.mix(low, high, f)
            if rings:
                q = q * (1 - rings * 0.28 * (0.5 + 0.5 * np.sin(np.hypot(x * 0.9, d * 1.7) * 26)) * L.step(0.03, 0.12, d))[:, None]
            if spots:
                q = L.mix(q, low * 0.45, L.step(0.20, 0.45, Mt.noise(t, 42, 2, seed + 4)) * spots)
            q = L.mix(q, np.asarray(shine, F), np.exp(-((d - 0.055) / 0.040) ** 2) * 0.42)
            q = q * (1 - 0.55 * L.step(0.90, 1.0, np.abs(x)) * (d > 0.1))[:, None]
            if stitch is not None:
                q = L.mix(q, stitch, L.step(0.16, 0.08, np.hypot(x * 0.7, (y - 0.50) * 2.2)) * 0.9)
            c = np.where(on[:, None], q * shade[:, None], c)
            h = np.where(on, 0.0016 * y + 0.0006 * np.sqrt(np.clip(1 - x * x, 0, 1)), h)
            shade = np.where(done | on, shade, 1 - 0.55 * np.exp(-np.clip(-d, 0, 1) / 0.10))           # ombre portée par l'écaille du dessus
            done |= on
        return c.astype(F), h.astype(F)
    return paint


def lamellar(low, high, lace=(40, 58, 84), wide=0.0205, row=0.0560, seed=0, dark=(22, 22, 24), rust=(104, 68, 46), amount=0.25, tone=0.45, laces=(0.0, 0.30, 0.60)):
    """Armure lamellaire : petites plaques debout, lacées en rangs. S descend, V fait le tour. tone : écart
    de teinte d'une plaque à l'autre ; laces : hauteurs des lacets dans un rang (0 : la jointure)."""
    low, high = np.asarray(low, F), np.asarray(high, F)

    def paint(t):
        i = np.floor(t.S / row)
        y = t.S / row - i
        u = t.V / wide + 0.5 * (i % 2)
        j = np.floor(u)
        x = u - j                                                            # chaque lame recouvre le bord de sa voisine
        k = L.gnoise(np.stack([i * 1.7, j * 2.3, 0 * i + seed], 1).astype(F), seed + 1)
        n1, n2 = Mt.noise(t, 24, 3, seed + 2), Mt.noise(t, 160, 2, seed + 3)
        f = np.clip(0.40 + tone * k + 0.55 * np.sin(np.clip(x, 0, 1) * math.pi) - 0.10 + 0.16 * n1 + 0.10 * n2, 0, 1)
        c = L.mix(low, high, f)
        c = L.mix(c, np.asarray(rust, F), L.step(0.76 - amount * 0.5, 1.02 - amount * 0.5, 0.5 + n1) * 0.55)
        gap = L.step(0.09, 0.02, x) + L.step(0.955, 0.985, x)
        top = L.step(0.10, 0.04, y - 0.10 * (2 * x - 1) ** 4) + L.step(0.90, 0.95, y)
        c = L.mix(c, np.asarray(dark, F), np.clip(gap * 0.85 + top * 0.9, 0, 1))
        c = L.mix(c, np.minimum(high * 1.35 + 14, 255), np.exp(-((x - 0.13) / 0.035) ** 2) * (1 - np.clip(top, 0, 1)) * 0.55)
        h = 0.0016 * x + 0.0006 * np.sin(np.clip(x, 0, 1) * math.pi) - 0.0014 * np.clip(top, 0, 1)
        for y0 in laces:                    # les lacets : un trait sur chaque lame
            q = np.minimum(np.abs(y - y0), np.abs(y - y0 - 1))
            on = L.step(0.052, 0.034, q) * (L.step(0.16, 0.24, x) * L.step(0.84, 0.76, x) if y0 else 1.0)
            tw = 0.80 + 0.30 * np.abs(np.sin((t.V + t.S * 0.6) * 1500))
            c = L.mix(c, np.asarray(lace, F) * tw[:, None], on * 0.95)
            h = h + 0.0011 * on
        return c.astype(F), h.astype(F)
    return paint


def riveted(t, c, h, gap=(0.044, 0.056), r=0.0040, color=((118, 88, 46), (214, 176, 108)), seed=0, triple=True, plates=True, s0=0.0, wide=None):
    """Brigandine : rivets par trois sur l'étoffe, et les plaques qu'on devine dessous."""
    a, b = gap
    if wide:
        b = wide / max(round(wide / b), 1)
    i = np.floor((t.S - s0) / a)
    y = ((t.S - s0) / a - i - 0.5) * a
    u = t.V / b + 0.5 * (i % 2)
    x = (u - np.floor(u) - 0.5) * b
    if plates:
        edge = np.minimum(np.abs(y - a / 2), np.abs(y + a / 2))
        k = np.exp(-(edge / 0.0030) ** 2)
        c, h = c * (1 - 0.34 * k)[:, None] * (1 + 0.10 * y / a)[:, None], h - 0.0010 * k + 0.0006 * np.cos(y / a * math.pi)
    d = np.full(len(t), 9.0, F)
    for ox, oy in (((0, -0.0075), (-0.0072, 0.0052), (0.0072, 0.0052)) if triple else ((0, 0),)):
        d = np.minimum(d, np.hypot(x - ox, y - oy) / r)
    on = L.step(1.05, 0.88, d)
    lit = np.clip(0.55 + 0.55 * np.clip(1 - d, 0, 1), 0, 1)
    c = L.mix(c * (1 - 0.45 * L.step(1.55, 1.05, d))[:, None], L.mix(color[0], color[1], lit), on)
    return c, h + 0.0012 * np.sqrt(np.clip(1 - np.minimum(d, 1) ** 2, 0, 1))


def field_of(paint_, wood=((92, 64, 42), (148, 108, 70)), plank=0.062, chip=0.32, cuts=5, seed=1, span=0.30, center=(0.0, 0.0), boards=True):
    """Face de bouclier en bois peint. paint_(x, y, t) : couleur (n, 3) selon la place sur la face (m ;
    x à droite, y vers le haut, depuis center en S, V). chip : peinture partie ; cuts : entailles."""
    rnd = np.random.default_rng(seed)
    marks = [(rnd.uniform(-0.7, 0.7) * span, rnd.uniform(-0.7, 0.7) * span, rnd.uniform(0, math.pi), rnd.uniform(0.05, 0.13)) for _ in range(cuts)]

    def paint(t):
        x, y = t.V - center[1], center[0] - t.S
        bois, hb = Mt.planks(Q.with_coords(t, t.S, t.V), wood[0], wood[1], plank if boards else 9.0, seed)
        c = np.asarray(paint_(x, y, t), F)
        n = Mt.noise(t, 26, 4, seed + 5)
        g = L.pmap(lambda p: L.fbm(p, 1.0, 3, seed + 6), np.stack([t.V * 90, t.S * 20, 0 * t.S], 1).astype(F))
        gone = L.step(0.62 - chip, 0.70 - chip, 0.45 * n + 0.45 * g + np.clip(t.C1, 0, 300) * 0.0012 + 0.22 * np.hypot(x, y) / span)
        c = c * (0.90 + 0.16 * Mt.noise(t, 9, 3, seed + 7) + 0.05 * g)[:, None]
        h = hb * 0.45 + 0.0005
        if boards:
            v = np.abs(((t.V / plank) % 1) - 0.5) * 2
            c = c * (1 - 0.42 * L.step(0.93, 0.99, v))[:, None]
        for mx, my, a, ln in marks:
            u, w = (x - mx) * math.cos(a) + (y - my) * math.sin(a), -(x - mx) * math.sin(a) + (y - my) * math.cos(a)
            k = L.step(0.0024, 0.0010, np.abs(w) + 0.0010 * np.abs(n)) * L.step(ln / 2, ln / 2 - 0.02, np.abs(u))
            gone = np.maximum(gone, k)
            h = h - 0.0016 * k
        dirt = L.step(0.1, 0.7, Mt.noise(t, 6, 3, seed + 8) + 0.5 * (-y) / span)
        c = L.mix(c, bois, gone)
        return L.mix(c, (74, 62, 48), dirt * 0.25), h - 0.0005 * gone
    return paint


def tower(x, y, size=0.10, line=0.0):
    """Tour crénelée, pour les armes de la milice : 1 dedans, 0 dehors. Centre au milieu. line :
    épaisseur du trait (m), pour une tour dessinée plutôt que pleine."""
    x, y = x / size, y / size
    box = lambda x0, x1, y0, y1: np.maximum(np.maximum(x0 - x, x - x1), np.maximum(y0 - y, y - y1))
    body = np.maximum(np.abs(x) - (0.50 - 0.07 * np.clip(y, -1, 1)), np.abs(y + 0.10) - 0.90)
    d = np.minimum(body, box(-0.66, 0.66, 0.62, 0.98))
    for q in (-0.50, 0.0, 0.50):                                             # merlons
        d = np.minimum(d, box(q - 0.16, q + 0.16, 0.90, 1.26))
    gate = np.minimum(np.maximum(np.abs(x) - 0.20, np.maximum(-1.1 - y, y + 0.52)), np.maximum(np.hypot(x, y + 0.52) - 0.20, -9))
    slit = np.maximum(np.abs(x) - 0.055, np.abs(y - 0.16) - 0.20)
    d = np.maximum(d, -np.minimum(gate, slit))
    if line:
        return L.step(line * 0.62, line * 0.38, np.abs(d) * size)
    return L.step(0.02, -0.02, d)


def crest(x, y, size=0.20):
    """L'emblème de la haute ville (montagne enneigée sur deux vagues) pour une face peinte : 1 dedans,
    0 dehors. Le même dessin que pnj_01.crete, cousu sur les surcots."""
    x, y = x / size, -y / size
    peak = np.minimum(-0.46 + np.abs(x + 0.10) * 1.30, -0.22 + np.abs(x - 0.24) * 1.15)
    snow = -0.24 + 0.055 * np.sign(np.sin(x * 34)) * np.abs(np.sin(x * 34))
    d = np.maximum(np.maximum(peak - y, y - 0.10), 0.022 - np.abs(y - snow))
    for k in (0.22, 0.36):
        d = np.minimum(d, np.maximum(np.abs(y - k - 0.035 * np.sin(x * 15 + k * 9)) - 0.030, np.abs(x) - 0.50))
    return L.step(0.012, -0.012, d)


# --- Recettes courantes --------------------------------------------------------------

ACIER = ((78, 74, 70), (152, 144, 134))
ROUILLE = (94, 60, 40)
LAITON = ((112, 82, 40), (222, 178, 100))


def forge(h, steel=ACIER, rust=0.40, clean=0.0, leather=((54, 36, 25), (108, 76, 50)), wood=((92, 66, 42), (160, 122, 80)), seed=0):
    """Matières des armes et des plates, communes au milicien et au soldat. clean : acier poli (0 : fer
    brut, 1 : acier de garnison) ; ce que le modèle donne déjà n'est pas touché."""
    def fer(k, amount=rust, low=steel[0], high=steel[1]):
        if clean:
            return lambda t: Mt.metal(t, low, np.asarray(high) * (1 + 0.10 * clean), seed + k, polish=0.35 + 0.45 * clean, tarnish=ROUILLE, amount=amount * 0.8, hammered=0.5)
        return lambda t: M.iron(t, low, high, rust=ROUILLE, amount=amount, seed=seed + k)
    maille_ = lambda t: Mt.mail(t, (98, 95, 91), rust=0.06 + rust * 0.25, seed=seed + 11, bright=1.35)
    cuir = lambda k, width=0.0, f=1.0: (lambda t: Mt.leather(t, tuple(np.asarray(leather[0]) * f), tuple(np.asarray(leather[1]) * f), width, seed=seed + k))
    bois = lambda k, axis=2, f=1.0, rings=130: (lambda t: M.timber(t, tuple(np.asarray(wood[0]) * f), tuple(np.asarray(wood[1]) * f), seed + k, axis=axis, rings=rings, crack=0.5))
    table = {
        'metal_casque': fer(1), 'metal_lance': fer(2, rust * 0.5), 'metal_lame': lambda t: Mt.metal(t, (96, 92, 88), (196, 190, 180), seed + 3, polish=0.75, tarnish=ROUILLE, amount=0.15),
        'metal_couteau': fer(4, rust * 0.4), 'metal_umbo': fer(5, rust * 0.7), 'metal_arc': fer(6, rust * 0.4), 'metal_trait': fer(7), 'metal_plate': fer(8, rust * 0.5), 'metal_boucle': fer(9, 0.25),
        'metal_garde': lambda t: Mt.metal(t, *LAITON, seed + 10), 'metal_maille': maille_, 'metal_camail': Q.painted(Q.cloth_coords(h.head), maille_),
        'bois_hampe': bois(12), 'bois_manche': bois(13, 2, 0.72), 'bois_dos': bois(14, 1, 0.86, 80), 'bois_poignee': bois(15, 0, 0.7), 'bois_arbrier': bois(16, 2, 0.80), 'bois_trait': bois(17, 1, 1.12, 200),
        'cuir_poignee': cuir(18), 'cuir_fourreau': cuir(19), 'cuir_orle': cuir(20), 'cuir_dos': cuir(21, 0.0, 1.35), 'cuir_enarmes': cuir(22), 'cuir_etrier': cuir(23), 'cuir_carquois': cuir(24),
        'cuir_coiffe': cuir(25, 0.0, 1.1), 'cuir_jugulaire': cuir(26, 0.0, 0.9), 'cuir_sangle': cuir(27), 'cuir_ceinture': cuir(28, 0.044),
        'plume_trait': lambda t: Mt.leather(t, (150, 138, 116), (206, 194, 170), 0.0, seed=seed + 29), 'os_noix': lambda t: ivory(t, seed + 30), 'os_harpon': lambda t: ivory(t, seed + 31),
    }
    for name, stiff in RAIDE.items():
        table[stiff] = h.recipes.get(name, table[name])
    for name, recipe in table.items():
        h.recipes.setdefault(name, recipe)
    for name in ('corde', 'corde_arc'):
        if name not in h.recipes and name not in h.swatches:
            h.cord_swatch(name, (84, 66, 44), (168, 142, 102)) if name == 'corde' else h.cord_swatch(name, (120, 104, 80), (206, 190, 158))


def ivory(t, seed=0, low=(150, 126, 90), high=(214, 200, 168)):
    """Os poli par les mains : jaune dans les creux, stries fines, éclats."""
    a, b = Mt.noise(t, 14, 3, seed + 1), Mt.noise(t, 90, 3, seed + 2)
    c = L.mix(low, high, np.clip(0.55 + 0.45 * a + 0.12 * b + np.clip(t.C1, -120, 120) * 0.0030, 0, 1))
    n = L.step(0.55, 0.75, 0.5 + 0.5 * Mt.noise(t, 40, 2, seed + 3))
    return L.mix(c, (108, 82, 54), n * 0.45), 0.0002 * b
