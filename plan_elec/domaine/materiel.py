"""Matériel : nomenclature, ordre de câblage et estimation de longueur de câble."""

from typing import Dict, List, Tuple

from .entites import Piece, PointElectrique, ProjetLogement


def calculer_nomenclature(piece: Piece) -> Dict[str, int]:
    """Décompte des points saisis, par type."""
    decompte: Dict[str, int] = {}
    for el in piece.electricite:
        decompte[el.type] = decompte.get(el.type, 0) + 1
    return decompte


def lister_arrivees(projet: ProjetLogement) -> List[Tuple[Piece, PointElectrique]]:
    """Arrivées d'alimentation de tout le projet, dans l'ordre des pièces puis de saisie."""
    return [
        (piece, el)
        for piece in projet.pieces
        for el in piece.electricite
        if el.est_arrivee or el.type == "arrivee_alim"
    ]


def ordonner_circuit(points: List[PointElectrique]) -> List[PointElectrique]:
    """Ordre de câblage d'un circuit : départ à l'arrivée d'alimentation (sinon au
    premier point saisi), puis point le plus proche (distance Manhattan) à chaque
    étape. Le tableau, s'il porte le nom du circuit, est le départ. À distance égale, l'ordre de saisie départage. Heuristique du plus proche
    voisin : elle ne garantit pas le trajet le plus court."""
    restants = list(points)
    if not restants:
        return []
    depart = next(
        (p for p in restants if p.type == "tableau_elec"),
        next((p for p in restants if p.est_arrivee or p.type == "arrivee_alim"), restants[0]),
    )
    restants.remove(depart)
    ordre = [depart]
    while restants:
        cx, cy = ordre[-1].position
        suivant = min(restants, key=lambda p: abs(p.position[0] - cx) + abs(p.position[1] - cy))
        restants.remove(suivant)
        ordre.append(suivant)
    return ordre


def circuits_ordonnes(piece: Piece) -> Dict[str, List[PointElectrique]]:
    """Points de chaque circuit dans l'ordre de câblage retenu (voir ordonner_circuit)."""
    circuits: Dict[str, List[PointElectrique]] = {}
    for el in piece.electricite:
        if el.circuit_id:
            circuits.setdefault(el.circuit_id, []).append(el)
    return {cid: ordonner_circuit(pts) for cid, pts in circuits.items()}


def longueur_trajet(points: List[PointElectrique], hauteur_plafond: float) -> float:
    """Longueur indicative de câble reliant `points` dans l'ordre donné.

    Chaque segment compte le trajet horizontal (distance Manhattan) et la montée/descente
    jusqu'au plafond, où l'on suppose le cheminement : (H - h1) + (H - h2), H étant la
    hauteur sous plafond et h la hauteur de pose de chaque point.
    Aucune marge de raccordement ni chute n'est ajoutée.
    """
    total = 0.0
    for a, b in zip(points, points[1:]):
        horizontal = abs(a.position[0] - b.position[0]) + abs(a.position[1] - b.position[1])
        vertical = max(hauteur_plafond - a.hauteur, 0.0) + max(hauteur_plafond - b.hauteur, 0.0)
        total += horizontal + vertical
    return total


def estimer_longueur_cables(piece: Piece) -> float:
    """Câble dans la pièce, tous circuits compris (hors liaison jusqu'au tableau)."""
    return round(
        sum(longueur_trajet(pts, piece.hauteur_plafond) for pts in circuits_ordonnes(piece).values()), 2
    )
