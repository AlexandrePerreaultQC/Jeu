"""Le mannequin choisi (140.1) dans le jeu : ses matières, répétées sur le modèle, sont cuites dans une seule image, celle que le jeu met sur un corps.

  python mannequin_du_jeu.py <dossier des modèles> <dossier des images> <sortie>

<dossier des modèles> contient 140-1.glb (e140_mannequin.py). Écrit <sortie>/mannequin.glb et .png, une pièce par os, que
  godot --headless --path . -s tools/blender/graver.gd -- --depuis=<sortie> --seulement=mannequin
range dans assets/decor. Outils : pip install xatlas numba."""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../nature')]

import numpy as np                                                     # noqa: E402
import xatlas                                                          # noqa: E402
from PIL import Image                                                  # noqa: E402

import barque_du_jeu as B                                              # noqa: E402
from matieres import TILE                                              # noqa: E402
from roches import _tramer                                             # noqa: E402

L, FAMILLE = B.L, B.A.FAMILLE
MODELE, NOM = '140-1.glb', 'mannequin'
COTE = 1536                                                            # côté de l'image ; graver.gd la réduit à la taille du jeu
MARGE = 4                                                              # entre deux morceaux dépliés (points)
METAUX = ('fer', 'forge', 'laiton', 'acier')                           # ce qui luit : la matière « metal… » de graver.gd, dont le jeu rehausse la clarté d'un quart
CREUX = 1.6                                                            # de combien le relief d'une matière assombrit ses creux : le jeu ne le lit pas sur un corps
# Ce que la lumière du jeu ôte à chaque matière, rendu d'avance (facteurs du rouge, du vert et du bleu).
CHAUD = {'toile': (1.24, 1.02, 0.72), 'paille': (1.45, 1.25, 0.95), 'corde': (1.20, 1.12, 1.0), 'chene': (1.30, 1.12, 0.92), 'basane': (1.30, 1.10, 0.95), 'laine': (1.45, 1.10, 1.05),
         'forge': (1.12, 1.0, 0.86)}
RELEVE = (0.5, 0.05)                                                   # de combien, et sous quelle clarté, les teintes sombres sont relevées


def lineaire(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)


def lue(image, uv):
    """L'image, répétée, lue en douceur à ces points (0 à 1)."""
    h, w = image.shape[:2]
    x, y = uv[:, 0] * w - 0.5, uv[:, 1] * h - 0.5
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    a, b = (x - i)[:, None], (y - j)[:, None]
    p = lambda di, dj: image[(j + dj) % h, (i + di) % w]
    return (p(0, 0) * (1 - a) + p(1, 0) * a) * (1 - b) + (p(0, 1) * (1 - a) + p(1, 1) * a) * b


def matiere(images, nom, reduite):
    """La couleur d'une matière (linéaire), l'ombre de ses creux comprise, à la finesse de l'image cuite."""
    ouvre = lambda sorte: Image.open('%s/%s_%s.png' % (images, nom, sorte)).convert('RGB')
    a = lineaire(np.asarray(ouvre('a').resize((reduite, reduite), Image.LANCZOS), np.float32) / 255)
    if os.path.exists('%s/%s_n.png' % (images, nom)):
        n = np.asarray(ouvre('n').resize((reduite, reduite), Image.LANCZOS), np.float32) / 255 * 2 - 1
        a = a * np.clip(1 - CREUX * (1 - n[..., 2:]), 0.45, 1)
    return a


def cuire(pieces, images):
    """Déplie toutes les pièces dans une image et l'y peint. Rend pour chacune (places, normales, points d'image, faces, métal), et l'image."""
    atlas = xatlas.Atlas()
    for at, normal, _, _, _, tris in pieces:
        atlas.add_mesh(at, tris.astype(np.uint32), normal)
    range_ = xatlas.PackOptions()
    range_.resolution, range_.padding, range_.bilinear, range_.rotate_charts = COTE, MARGE, True, True
    atlas.generate(xatlas.ChartOptions(), range_)
    print('%d morceaux, %d x %d, remplie à %.0f %%' % (atlas.chart_count, atlas.width, atlas.height, 100 * atlas.utilization))
    cote = max(atlas.width, atlas.height)
    couleur, peint, sorties = np.zeros((cote, cote, 3), np.float32), np.zeros((cote, cote), bool), []
    for k, (at, normal, uv, tint, layer, _) in enumerate(pieces):
        de, faces, place = atlas[k]
        place = np.asarray(place, np.float64) * (atlas.width / cote, atlas.height / cote)
        faces = faces.astype(np.int64)
        qui, a, b = _tramer(place, faces, cote)
        ou = (qui >= 0) & ~peint
        t = de[faces[qui[ou]]]
        poids = np.stack([a[ou], b[ou], 1 - a[ou] - b[ou]], 1)
        melange = lambda v: np.einsum('ij,ijk->ik', poids, v[t])
        point, teinte, sorte = melange(uv.astype(np.float64)), melange(tint.astype(np.float64)), layer[t[:, 0]]
        c = np.zeros((len(t), 3))
        for m in np.unique(sorte):
            nom, mine = FAMILLE[m], sorte == m
            c[mine] = lue(matiere(images, nom, 512), point[mine] / np.array(TILE[nom]))
        couleur[ou], peint[ou] = c * teinte, True
        sorties.append((at[de], normal[de], place.astype(np.float32), faces, np.isin(layer[de[faces[:, 0]]], [FAMILLE.index(m) for m in METAUX])))
    # Autour des morceaux, leur couleur déborde : de loin, l'image réduite n'y prend pas de noir.
    while not peint.all():
        plus, poids = np.zeros_like(couleur), np.zeros(peint.shape, np.float32)
        for d, axe in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            voisin = np.roll(peint, d, axe)
            plus += np.roll(couleur, d, axe) * voisin[..., None]
            poids += voisin
        neuf = ~peint & (poids > 0)
        couleur[neuf], peint = plus[neuf] / poids[neuf][:, None], peint | neuf
    return sorties, Image.fromarray((srgb(couleur) * 255 + 0.5).astype(np.uint8))


def ecrire(path, noms, sorties):
    """Un .glb : une pièce par os, en deux matières, ce qui luit et le reste."""
    blob, vues, lus, mailles = bytearray(), [], [], []

    def ranger(a, sorte, **plus):
        vues.append(dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes))
        blob.extend(a.tobytes())
        lus.append(dict(bufferView=len(vues) - 1, componentType=5125 if a.dtype == np.uint32 else 5126, count=len(a), type=sorte, **plus))
        return len(lus) - 1
    for at, normal, uv, faces, metal in sorties:
        attributs = dict(POSITION=ranger(at, 'VEC3', min=at.min(0).tolist(), max=at.max(0).tolist()), NORMAL=ranger(normal, 'VEC3'), TEXCOORD_0=ranger(uv, 'VEC2'))
        mailles.append(dict(primitives=[dict(attributes=attributs, indices=ranger(faces[part].ravel().astype(np.uint32), 'SCALAR'), material=int(m))
                                        for m, part in enumerate((~metal, metal)) if part.any()]))
    doc = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=list(range(len(noms))))], nodes=[dict(name='%s_%s' % (NOM, n), mesh=k) for k, n in enumerate(noms)],
               meshes=mailles, materials=[dict(name=NOM), dict(name='metal_' + NOM)], accessors=lus, bufferViews=vues, buffers=[dict(byteLength=len(blob))])
    text = json.dumps(doc).encode()
    text += b' ' * (-len(text) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(blob)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(blob), b'BIN\0') + blob)


if __name__ == '__main__':
    modeles, images, sortie = map(os.path.abspath, sys.argv[1:4])
    os.makedirs(sortie, exist_ok=True)
    path = os.path.join(modeles, MODELE)
    lire = B.teintes(L.read_glb, B.clartes(images), chaud=CHAUD, releve=RELEVE)
    noms = B.noms(path)
    pieces = []
    for nom in noms:
        at, normal, uv, tint, layer, tris = lire(path, FAMILLE, nom)
        pieces.append((at, normal, uv, tint, layer, L.righted(at, normal, tris)))
    sorties, image = cuire(pieces, images)
    image.save('%s/%s.png' % (sortie, NOM))
    ecrire('%s/%s.glb' % (sortie, NOM), noms, sorties)
    print('%s : %d triangles, %d pièces' % (NOM, sum(len(s[3]) for s in sorties), len(noms)))
