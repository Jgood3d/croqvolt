"""Exports DXF (R2010, unités en mètres) : une pièce, ou le logement assemblé.

Calques : MURS, OUVERTURES, ELEC, EAU, VOLUMES_EAU, CIRCUITS, TEXTES, NOTES. Chaque type
d'appareillage est un bloc réutilisable (« ELEC_PRISE »...).
"""

import math

from ..avertissement import TEXTE_DXF
from ..domaine import (
    CATALOGUE_ELEC,
    CATALOGUE_OUVERTURES,
    Piece,
    ProjetLogement,
    axe_vitrage,
    chaines_circuits,
    circuits_ordonnes,
    format_nombre,
    geometrie_porte,
    libelle,
    libelle_niveau,
    pieces_placees,
    rayons_volumes,
    rectangle,
    traits_murs,
)

CALQUES = {  # nom : couleur AutoCAD
    "MURS": 7, "OUVERTURES": 5, "ELEC": 30, "EAU": 4, "VOLUMES_EAU": 1, "CIRCUITS": 3,
    "TEXTES": 8, "NOTES": 1,
}
COULEURS_CIRCUITS = (30, 3, 5, 6, 4, 1)
R = 0.10  # demi-taille d'un symbole (m), comme à l'écran
ECART_NIVEAUX = 3.0  # m entre deux niveaux, côte à côte


def _nouveau():
    import ezdxf  # import différé : lib lourde, utile seulement pour l'export DXF
    from ezdxf import units

    doc = ezdxf.new(dxfversion="R2010", setup=["linetypes"])
    doc.units = units.M
    for nom, couleur in CALQUES.items():
        doc.layers.add(nom, color=couleur)
    _creer_symboles(doc)
    return doc


def _creer_symboles(doc) -> None:
    """Un bloc par symbole, dessiné sur le calque 0 : il prend la couleur du calque d'insertion."""
    def carre(b, l, h):
        b.add_lwpolyline([(-l, -h), (l, -h), (l, h), (-l, h)], close=True)

    b = doc.blocks.new("ELEC_PRISE")
    b.add_arc((0, 0), R, 0, 180)
    b.add_line((-R, 0), (R, 0))
    b.add_line((0, 0), (0, 1.2 * R))

    b = doc.blocks.new("ELEC_INTERRUPTEUR")
    b.add_circle((0, 0), 0.7 * R)
    b.add_line((0, 0), (1.2 * R, 1.2 * R))

    b = doc.blocks.new("ELEC_POINT_LUMINEUX")
    b.add_circle((0, 0), R)
    d = 0.707 * R
    b.add_line((-d, -d), (d, d))
    b.add_line((-d, d), (d, -d))

    b = doc.blocks.new("ELEC_SORTIE_CABLE")
    carre(b, 0.8 * R, 0.8 * R)
    b.add_circle((0, 0), 0.25 * R)

    b = doc.blocks.new("ELEC_ARRIVEE")
    carre(b, R, R)
    b.add_line((-R, -R), (R, R))
    b.add_line((-R, R), (R, -R))

    b = doc.blocks.new("ELEC_TABLEAU")
    l = 1.6 * R
    carre(b, l, R)
    b.add_solid([(-l, -R), (l, -R), (l, R)])

    b = doc.blocks.new("POINT_EAU")
    b.add_lwpolyline([(-R, R), (R, R), (0, -R)], close=True)


def _texte(msp, texte: str, position, hauteur: float = 0.1, calque: str = "TEXTES") -> None:
    msp.add_text(texte, dxfattribs={"height": hauteur, "layer": calque}).set_placement(position)


def _dessiner_contenu(msp, piece: Piece, origine) -> None:
    """Ouvertures, eau et appareillage d'une pièce (les murs sont tracés tous ensemble)."""
    ox, oy = origine

    def g(p):
        return p[0] + ox, p[1] + oy

    for o in piece.ouvertures:
        attribs = {"layer": "OUVERTURES"}
        if CATALOGUE_OUVERTURES[o.type].trace == "vitrage":
            msp.add_line(*map(g, axe_vitrage(piece, o)), dxfattribs=attribs)
        else:
            gond, ouvert, ferme = map(g, geometrie_porte(piece, o))
            msp.add_line(gond, ouvert, dxfattribs=attribs)
            # Un arc DXF tourne dans le sens direct : ordonner ses extrémités.
            a, b = (ferme[0] - gond[0], ferme[1] - gond[1]), (ouvert[0] - gond[0], ouvert[1] - gond[1])
            direct = a[0] * b[1] - a[1] * b[0] > 0
            debut, fin = (a, b) if direct else (b, a)
            msp.add_arc(gond, o.largeur, _angle(debut), _angle(fin), dxfattribs=attribs)

    for w in piece.eau:
        p = g(w.position)
        msp.add_blockref("POINT_EAU", p, dxfattribs={"layer": "EAU"})
        _texte(msp, w.label or libelle(w.type), (p[0] + 0.15, p[1] - 0.05))
        for r in rayons_volumes(w.type) or ():
            msp.add_circle(p, r, dxfattribs={"layer": "VOLUMES_EAU", "linetype": "DASHED", "ltscale": 0.2})

    for el in piece.electricite:
        p = g(el.position)
        symbole = "arrivee" if el.est_arrivee else CATALOGUE_ELEC[el.type].symbole
        msp.add_blockref(f"ELEC_{symbole.upper()}", p, dxfattribs={"layer": "ELEC"})
        texte = el.label or libelle(el.type)
        if el.circuit_id:
            texte += f" ({el.circuit_id})"
        _texte(msp, f"{texte} h={format_nombre(el.hauteur)} m", (p[0] + 0.2, p[1] + 0.05))


def _angle(v) -> float:
    return math.degrees(math.atan2(v[1], v[0]))


def _lier(msp, points, numero: int) -> None:
    attribs = {"layer": "CIRCUITS", "linetype": "DASHED", "ltscale": 0.2,
               "color": COULEURS_CIRCUITS[numero % len(COULEURS_CIRCUITS)]}
    for a, b in zip(points, points[1:]):
        msp.add_line(a, b, dxfattribs=attribs)


def _murs(msp, placees) -> None:
    for a, b in traits_murs(placees):
        msp.add_line(a, b, dxfattribs={"layer": "MURS"})


def exporter_dxf_piece(piece: Piece, chemin_dxf: str) -> None:
    doc = _nouveau()
    msp = doc.modelspace()
    _murs(msp, [(piece, (0.0, 0.0))])
    _dessiner_contenu(msp, piece, (0.0, 0.0))
    for i, points in enumerate(circuits_ordonnes(piece).values()):
        _lier(msp, [el.position for el in points], i)
    _texte(msp, piece.nom, (0, piece.longueur + 0.4), 0.2)
    _texte(msp, TEXTE_DXF, (0, -0.5), calque="NOTES")
    doc.saveas(chemin_dxf)


def exporter_dxf_logement(projet: ProjetLogement, chemin_dxf: str) -> None:
    """Pièces placées dans le plan d'ensemble ; les niveaux sont dessinés côte à côte."""
    doc = _nouveau()
    msp = doc.modelspace()
    origines = {}  # id(pièce) -> (niveau, origine dans le dessin)
    x_libre, bas = 0.0, 0.0
    for niveau in sorted({p.niveau for p, _ in pieces_placees(projet)}):
        rects = [rectangle(p, o) for p, o in pieces_placees(projet, niveau)]
        dx = x_libre - min(r[0] for r in rects)
        placees = [(p, (o[0] + dx, o[1])) for p, o in pieces_placees(projet, niveau)]
        _murs(msp, placees)
        for piece, origine in placees:
            origines[id(piece)] = (niveau, origine)
            _dessiner_contenu(msp, piece, origine)
            _texte(msp, piece.nom, (origine[0] + 0.3, origine[1] + piece.longueur - 0.55), 0.2)
        _texte(msp, libelle_niveau(niveau), (x_libre, max(r[3] for r in rects) + 0.5), 0.3)
        x_libre += max(r[2] for r in rects) - min(r[0] for r in rects) + ECART_NIVEAUX
        bas = min([bas] + [r[1] for r in rects])

    for i, chaines in enumerate(chaines_circuits(projet).values()):
        for chaine in chaines:
            for (p, a), (q, b) in zip(chaine, chaine[1:]):
                op, oq = origines.get(id(p)), origines.get(id(q))
                if op and oq and op[0] == oq[0]:  # pas de trait d'un niveau à l'autre
                    _lier(msp, [(o[1][0] + el.position[0], o[1][1] + el.position[1])
                                for o, el in ((op, a), (oq, b))], i)
    _texte(msp, TEXTE_DXF, (0, bas - 0.6), calque="NOTES")
    doc.saveas(chemin_dxf)
