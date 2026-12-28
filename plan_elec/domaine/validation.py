"""Validation des saisies et contrôle de cohérence géométrique d'une pièce."""

import math
from typing import List

from .catalogue import libelle
from .entites import HAUTEUR_PLAFOND_DEFAUT, MURS, Piece

DIM_MIN, DIM_MAX = 0.5, 50.0  # largeur / longueur d'une pièce (m)
PLAFOND_MIN, PLAFOND_MAX = 1.8, 6.0  # hauteur sous plafond (m)
MARGE = 1e-9


class ErreurSaisie(ValueError):
    """Valeur saisie ou fichier invalide ; le message est destiné à l'utilisateur."""


def lire_nombre(texte, nom: str = "Valeur") -> float:
    """Convertit une saisie en nombre fini. Accepte la virgule décimale ("4,5")."""
    brut = str(texte).strip().replace(",", ".")
    if not brut:
        raise ErreurSaisie(f"{nom} : champ vide.")
    try:
        v = float(brut)
    except ValueError:
        raise ErreurSaisie(f"{nom} : « {texte} » n'est pas un nombre.") from None
    if not math.isfinite(v):
        raise ErreurSaisie(f"{nom} : « {texte} » n'est pas une valeur valide.")
    return v


def valider_dimensions(
    largeur: float, longueur: float, hauteur_plafond: float = HAUTEUR_PLAFOND_DEFAUT
) -> None:
    for nom, v in (("Largeur", largeur), ("Longueur", longueur)):
        if not DIM_MIN <= v <= DIM_MAX:
            raise ErreurSaisie(
                f"{nom} : {v:g} m hors limites (entre {DIM_MIN:g} et {DIM_MAX:g} m)."
            )
    if not PLAFOND_MIN <= hauteur_plafond <= PLAFOND_MAX:
        raise ErreurSaisie(
            f"Hauteur sous plafond : {hauteur_plafond:g} m hors limites"
            f" (entre {PLAFOND_MIN:g} et {PLAFOND_MAX:g} m)."
        )


def valider_position(x: float, y: float, largeur: float, longueur: float, nom: str = "Point") -> None:
    if not (-MARGE <= x <= largeur + MARGE and -MARGE <= y <= longueur + MARGE):
        raise ErreurSaisie(
            f"{nom} : position ({x:g} ; {y:g}) en dehors de la pièce"
            f" ({largeur:g} x {longueur:g} m)."
        )


def valider_hauteur(h: float, hauteur_plafond: float) -> None:
    if not -MARGE <= h <= hauteur_plafond + MARGE:
        raise ErreurSaisie(
            f"Hauteur de pose : {h:g} m hors limites (entre 0 et"
            f" {hauteur_plafond:g} m, hauteur sous plafond)."
        )


def longueur_mur(mur: str, largeur: float, longueur: float) -> float:
    return largeur if mur in ("nord", "sud") else longueur


def valider_ouverture(mur: str, position: float, largeur_ouv: float, largeur: float, longueur: float) -> None:
    if mur not in MURS:
        raise ErreurSaisie(f"Mur inconnu : « {mur} ».")
    if largeur_ouv <= 0:
        raise ErreurSaisie("Largeur de l'ouverture : doit être supérieure à 0.")
    if position < -MARGE:
        raise ErreurSaisie("Position de l'ouverture : ne peut pas être négative.")
    lm = longueur_mur(mur, largeur, longueur)
    if position + largeur_ouv > lm + MARGE:
        raise ErreurSaisie(
            f"L'ouverture ({position:g} + {largeur_ouv:g} m) dépasse la longueur"
            f" du mur {mur} ({lm:g} m)."
        )


def verifier_coherence(piece: Piece) -> List[str]:
    """Éléments incohérents avec la géométrie (hors pièce, ouverture trop grande...).

    Distinct du contrôle des volumes d'eau : ne concerne que la saisie.
    """
    problemes = []
    for o in piece.ouvertures:
        try:
            valider_ouverture(o.mur, o.position, o.largeur, piece.largeur, piece.longueur)
        except ErreurSaisie as e:
            problemes.append(f"{libelle(o.type)} : {e}")
    for el in piece.electricite:
        try:
            valider_position(*el.position, piece.largeur, piece.longueur, el.label or libelle(el.type))
            valider_hauteur(el.hauteur, piece.hauteur_plafond)
        except ErreurSaisie as e:
            problemes.append(str(e))
    for w in piece.eau:
        try:
            valider_position(*w.position, piece.largeur, piece.longueur, w.label or libelle(w.type))
        except ErreurSaisie as e:
            problemes.append(str(e))
    return problemes
