"""Opérations sur la liste des pièces d'un projet."""

import copy

from .entites import Piece, ProjetLogement


def nom_disponible(projet: ProjetLogement, base: str) -> str:
    """`base` si aucune pièce ne porte ce nom, sinon « base 2 », « base 3 »..."""
    pris = {p.nom for p in projet.pieces}
    nom, n = base, 2
    while nom in pris:
        nom, n = f"{base} {n}", n + 1
    return nom


def dupliquer_piece(projet: ProjetLogement, index: int) -> int:
    """Insère une copie indépendante juste après l'original ; renvoie son indice."""
    copie = copy.deepcopy(projet.pieces[index])
    copie.origine = None  # à placer dans le plan d'ensemble
    copie.nom = nom_disponible(projet, f"{copie.nom} (copie)")
    projet.pieces.insert(index + 1, copie)
    return index + 1


def deplacer_piece(projet: ProjetLogement, index: int, decalage: int) -> int:
    """Déplace une pièce dans la liste (bornée aux extrémités) ; renvoie son indice."""
    cible = min(max(index + decalage, 0), len(projet.pieces) - 1)
    projet.pieces.insert(cible, projet.pieces.pop(index))
    return cible


def nouvelle_piece(projet: ProjetLogement) -> Piece:
    n = len(projet.pieces) + 1
    noms = {p.nom for p in projet.pieces}
    while f"Pièce {n}" in noms:
        n += 1
    return Piece(f"Pièce {n}", 4.0, 3.0)
