"""Placement à la souris : accroche aux murs et arrondis (géométrie pure, sans interface)."""

from typing import Optional, Tuple

from .entites import MURS, Piece
from .validation import MARGE, longueur_mur

DECALAGE_MUR = 0.1  # distance au mur d'un point aligné sur un mur (m)
SEUIL_MUR = 0.3  # en deçà, un point est accroché au mur le plus proche (m)
PAS = 0.05  # arrondi des positions (m)
PAS_FIN = 0.01  # arrondi en placement libre (m)


def _borner(v: float, maxi: float) -> float:
    return min(max(v, 0.0), maxi)


def _arrondir(v: float, pas: float, maxi: float) -> float:
    return round(_borner(round(v / pas) * pas, maxi), 2)


def distances_murs(piece: Piece, x: float, y: float) -> dict:
    return {"sud": y, "nord": piece.longueur - y, "ouest": x, "est": piece.largeur - x}


def point_sur_mur(piece: Piece, mur: str, distance: float) -> Tuple[float, float]:
    """Point aligné sur un mur, à `distance` de son coin ouest ou sud."""
    return {
        "sud": (distance, DECALAGE_MUR),
        "nord": (distance, piece.longueur - DECALAGE_MUR),
        "ouest": (DECALAGE_MUR, distance),
        "est": (piece.largeur - DECALAGE_MUR, distance),
    }[mur]


def placer_point(
    piece: Piece, x: float, y: float, accroche_murs: bool = True, libre: bool = False
) -> Tuple[float, float]:
    """Position retenue pour un point visé en (x, y) : ramenée dans la pièce, accrochée au
    mur le plus proche s'il est voisin, arrondie. `libre` : ni accroche, ni arrondi à 5 cm."""
    l, h = piece.largeur, piece.longueur
    x, y = _borner(x, l), _borner(y, h)
    pas = PAS_FIN if libre else PAS
    ax, ay = _arrondir(x, pas, l), _arrondir(y, pas, h)
    if accroche_murs and not libre:
        distances = distances_murs(piece, x, y)
        mur = min(distances, key=distances.get)
        if distances[mur] <= SEUIL_MUR:
            px, py = point_sur_mur(piece, mur, ax if mur in ("nord", "sud") else ay)
            return round(px, 2), round(py, 2)
    return ax, ay


def placer_ouverture(
    piece: Piece, x: float, y: float, largeur: float, libre: bool = False
) -> Optional[Tuple[str, float]]:
    """(mur, position) d'une ouverture dont le milieu est visé en (x, y) : mur le plus proche
    parmi ceux assez longs. None si elle ne tient sur aucun mur."""
    x, y = _borner(x, piece.largeur), _borner(y, piece.longueur)
    distances = distances_murs(piece, x, y)
    possibles = [
        m for m in MURS if longueur_mur(m, piece.largeur, piece.longueur) + MARGE >= largeur
    ]
    if not possibles:
        return None
    mur = min(possibles, key=distances.get)
    milieu = x if mur in ("nord", "sud") else y
    maxi = longueur_mur(mur, piece.largeur, piece.longueur) - largeur
    position = _arrondir(milieu - largeur / 2, PAS_FIN if libre else PAS, max(maxi, 0.0))
    # L'arrondi ne doit pas faire dépasser l'ouverture du mur.
    return mur, (position if position <= maxi + MARGE else max(maxi, 0.0))


def segment_ouverture(piece: Piece, mur: str, position: float, largeur: float):
    """Extrémités de l'ouverture sur le nu intérieur du mur : ((x0, y0), (x1, y1))."""
    a, b = position, position + largeur
    return {
        "sud": ((a, 0.0), (b, 0.0)),
        "nord": ((a, piece.longueur), (b, piece.longueur)),
        "ouest": ((0.0, a), (0.0, b)),
        "est": ((piece.largeur, a), (piece.largeur, b)),
    }[mur]
