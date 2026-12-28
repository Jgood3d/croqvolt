"""Plan d'ensemble : position des pièces dans le logement et tracé des murs assemblés.

`Piece.origine` est la position du coin intérieur sud-ouest de la pièce dans le repère du
logement (m), None tant qu'elle n'a pas été placée. Toutes les pièces ont la même
orientation (nord en haut).
"""

from typing import Iterable, List, Optional, Tuple

from .entites import Piece, ProjetLogement
from .placement import PAS, PAS_FIN, segment_ouverture

EPAISSEUR_MUR = 0.2  # m
SEUIL_ACCROCHE = 0.3  # m : en deçà, une pièce s'accroche à sa voisine
ECART_ATTENTE = 1.0  # m entre les pièces pas encore placées, à l'écran
TOLERANCE = 0.03  # m
NIVEAUX = (-1, 0, 1, 2, 3)

Point = Tuple[float, float]
Segment = Tuple[Point, Point]
Rect = Tuple[float, float, float, float]  # x0, y0, x1, y1
Placee = Tuple[Piece, Point]  # pièce et origine à utiliser


def libelle_niveau(n: int) -> str:
    return {-1: "Sous-sol", 0: "Rez-de-chaussée", 1: "1er étage"}.get(n, f"{n}e étage")


def pieces_placees(projet: ProjetLogement, niveau: Optional[int] = None) -> List[Placee]:
    return [
        (p, p.origine) for p in projet.pieces
        if p.origine is not None and (niveau is None or p.niveau == niveau)
    ]


def positions_affichage(projet: ProjetLogement, niveau: int) -> List[Placee]:
    """Pièces du niveau : celles placées, puis les autres alignées à leur droite."""
    placees = pieces_placees(projet, niveau)
    x = max((ox + p.largeur + 2 * ECART_ATTENTE for p, (ox, _) in placees), default=0.0)
    y = min((oy for _, (_, oy) in placees), default=0.0)
    attente = []
    for p in projet.pieces:
        if p.niveau == niveau and p.origine is None:
            attente.append((p, (round(x, 2), y)))
            x += p.largeur + ECART_ATTENTE
    return placees + attente


def rectangle(piece: Piece, origine: Point) -> Rect:
    x, y = origine
    return x, y, x + piece.largeur, y + piece.longueur


# --- placement ---------------------------------------------------------
def _accrocher(v: float, candidats: Iterable[float], pas: float) -> float:
    proche = min(candidats, key=lambda c: abs(c - v), default=None)
    if proche is not None and abs(proche - v) <= SEUIL_ACCROCHE:
        return round(proche, 2)
    return round(round(v / pas) * pas, 2)


def accrocher_piece(piece: Piece, x: float, y: float, voisines: List[Placee], libre: bool = False) -> Point:
    """Origine retenue pour une pièce visée en (x, y) : collée à ses voisines (épaisseur d'un
    mur entre elles) et alignée sur leurs bords. `libre` : au centimètre, sans accroche."""
    if libre:
        return _accrocher(x, (), PAS_FIN), _accrocher(y, (), PAS_FIN)
    xs, ys = [], []
    portee = EPAISSEUR_MUR + SEUIL_ACCROCHE
    a, b = piece.largeur, piece.longueur
    for autre, origine in voisines:
        x0, y0, x1, y1 = rectangle(autre, origine)
        if x > x1 + portee or x + a < x0 - portee or y > y1 + portee or y + b < y0 - portee:
            continue
        xs += [x1 + EPAISSEUR_MUR, x0 - EPAISSEUR_MUR - a, x0, x1 - a]
        ys += [y1 + EPAISSEUR_MUR, y0 - EPAISSEUR_MUR - b, y0, y1 - b]
    return _accrocher(x, xs, PAS), _accrocher(y, ys, PAS)


def chevauchements(projet: ProjetLogement) -> List[Tuple[Piece, Piece]]:
    """Paires de pièces placées dont les intérieurs se recouvrent, au même niveau."""
    paires = []
    placees = pieces_placees(projet)
    for i, (p, o) in enumerate(placees):
        ax0, ay0, ax1, ay1 = rectangle(p, o)
        for q, oq in placees[i + 1:]:
            bx0, by0, bx1, by1 = rectangle(q, oq)
            if p.niveau == q.niveau and (
                min(ax1, bx1) - max(ax0, bx0) > TOLERANCE and min(ay1, by1) - max(ay0, by0) > TOLERANCE
            ):
                paires.append((p, q))
    return paires


# --- murs ---------------------------------------------------------------
def normale(mur: str) -> Point:
    """Direction de l'intérieur de la pièce, depuis ce mur."""
    return {"sud": (0, 1), "nord": (0, -1), "ouest": (1, 0), "est": (-1, 0)}[mur]


def _decaler(p: Point, direction: Point, d: float) -> Point:
    return p[0] + direction[0] * d, p[1] + direction[1] * d


def _rect_ouverture(piece: Piece, origine: Point, o) -> Rect:
    """Emprise de l'ouverture dans l'épaisseur du mur, élargie de la tolérance à travers."""
    a, b = segment_ouverture(piece, o.mur, o.position, o.largeur)
    n = normale(o.mur)
    p, q = _decaler(a, n, TOLERANCE), _decaler(b, n, -EPAISSEUR_MUR - TOLERANCE)
    xs, ys = sorted((p[0], q[0])), sorted((p[1], q[1]))
    return xs[0] + origine[0], ys[0] + origine[1], xs[1] + origine[0], ys[1] + origine[1]


def _retirer(segment: Segment, rects: List[Rect]) -> List[Segment]:
    """Morceaux d'un segment horizontal ou vertical situés hors des rectangles."""
    (x0, y0), (x1, y1) = segment
    horizontal = y0 == y1
    fixe = y0 if horizontal else x0
    reste = [tuple(sorted((x0, x1) if horizontal else (y0, y1)))]
    for rx0, ry0, rx1, ry1 in rects:
        a, b, c, d = (rx0, rx1, ry0, ry1) if horizontal else (ry0, ry1, rx0, rx1)
        if not c < fixe < d:
            continue
        reste = [
            (u, v) for s, t in reste for u, v in ((s, min(t, a)), (max(s, b), t)) if v - u > 1e-6
        ]
    if horizontal:
        return [((u, fixe), (v, fixe)) for u, v in reste]
    return [((fixe, u), (fixe, v)) for u, v in reste]


def traits_murs(placees: List[Placee]) -> List[Segment]:
    """Faces intérieures et extérieures des murs, interrompues aux portes et fenêtres.

    Une ouverture perce aussi le mur de la pièce voisine, et la face extérieure d'un mur ne
    traverse pas l'intérieur d'une autre pièce."""
    ouvertures = [_rect_ouverture(p, o, ouv) for p, o in placees for ouv in p.ouvertures]
    t, ep = TOLERANCE, EPAISSEUR_MUR
    traits = []
    for i, (piece, origine) in enumerate(placees):
        interieurs = []
        for j, (q, oq) in enumerate(placees):
            if j != i:
                x0, y0, x1, y1 = rectangle(q, oq)
                interieurs.append((x0 + t, y0 + t, x1 - t, y1 - t))
        x0, y0, x1, y1 = rectangle(piece, origine)
        for d in (0.0, ep):
            a, b, c, e = x0 - d, y0 - d, x1 + d, y1 + d
            for segment in (((a, b), (c, b)), ((a, e), (c, e)), ((a, b), (a, e)), ((c, b), (c, e))):
                traits += _retirer(segment, ouvertures + (interieurs if d else []))
        for ouv in piece.ouvertures:  # tableaux de part et d'autre de l'ouverture
            for p in segment_ouverture(piece, ouv.mur, ouv.position, ouv.largeur):
                p = (p[0] + x0, p[1] + y0)
                traits.append((p, _decaler(p, normale(ouv.mur), -ep)))
    return traits


def geometrie_porte(piece: Piece, o) -> Tuple[Point, Point, Point]:
    """(gond, bout du vantail ouvert, bout du vantail fermé) d'une porte ouvrant vers l'intérieur."""
    gond, ferme = segment_ouverture(piece, o.mur, o.position, o.largeur)
    return gond, _decaler(gond, normale(o.mur), o.largeur), ferme


def axe_vitrage(piece: Piece, o) -> Segment:
    """Trait d'une fenêtre, au milieu de l'épaisseur du mur."""
    a, b = segment_ouverture(piece, o.mur, o.position, o.largeur)
    n = normale(o.mur)
    return _decaler(a, n, -EPAISSEUR_MUR / 2), _decaler(b, n, -EPAISSEUR_MUR / 2)
