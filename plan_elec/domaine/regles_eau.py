"""Contrôle simplifié des volumes des salles d'eau.

Modèle circulaire approximatif : indicatif, à faire valider au regard de la norme.
Les rayons et les types concernés sont dans `catalogue.py`.
"""

import math
from typing import List, Optional, Tuple

from .catalogue import CATALOGUE_EAU, CATALOGUE_ELEC, libelle
from .entites import Piece, PointElectrique

EPAISSEUR_VOLUME2 = 0.6  # le volume 2 = volume 1 + 60 cm
HAUTEUR_VOLUMES = 2.25  # au-dessus (m, depuis le sol), un point est hors volumes


def rayons_volumes(type_eau: str) -> Optional[Tuple[float, float]]:
    """(rayon volume 1, rayon volume 2), ou None si ce point d'eau ne crée pas de volume."""
    type_ = CATALOGUE_EAU.get(type_eau)
    if type_ is None or type_.rayon_volume1 is None:
        return None
    return type_.rayon_volume1, type_.rayon_volume1 + EPAISSEUR_VOLUME2


def verifier_volumes(piece: Piece) -> List[Tuple[PointElectrique, str]]:
    """Points électriques qui violent le contrôle simplifié des volumes d'eau."""
    anomalies = []
    for p_eau in piece.eau:
        rayons = rayons_volumes(p_eau.type)
        if rayons is None:
            continue
        r_vol1, r_vol2 = rayons
        ex, ey = p_eau.position
        nom_eau = libelle(p_eau.type).lower()

        for el in piece.electricite:
            if el.hauteur > HAUTEUR_VOLUMES:
                continue
            dist = math.hypot(el.position[0] - ex, el.position[1] - ey)
            type_ = CATALOGUE_ELEC.get(el.type)

            if dist < r_vol1:
                anomalies.append((el, f"Interdit (Volume 1 de {nom_eau} à {dist:.2f}m)"))
            elif dist < r_vol2 and type_ is not None and type_.interdit_volume2:
                anomalies.append(
                    (el, f"{type_.libelle} non conforme (Volume 2 de {nom_eau} à {dist:.2f}m)")
                )
    return anomalies
