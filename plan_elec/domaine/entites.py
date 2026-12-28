"""Entités du logement (données pures, sans règle métier ni dépendance graphique)."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from .catalogue import CATALOGUE_EAU, CATALOGUE_ELEC, CATALOGUE_OUVERTURES

HAUTEUR_PLAFOND_DEFAUT = 2.5

MURS = ("nord", "sud", "est", "ouest")
TYPES_OUVERTURE = tuple(CATALOGUE_OUVERTURES)
TYPES_ELEC = tuple(CATALOGUE_ELEC)
TYPES_EAU = tuple(CATALOGUE_EAU)
PROVENANCES = ("Grenier", "Sous-sol", "Tableau Général", "GTL", "Pièce Adjacente")


@dataclass
class Ouverture:
    type: str  # voir TYPES_OUVERTURE
    mur: str  # voir MURS
    position: float  # distance depuis le coin (ouest ou sud) le long du mur
    largeur: float


@dataclass
class PointElectrique:
    type: str  # voir TYPES_ELEC
    position: Tuple[float, float]
    label: str = ""
    hauteur: float = 0.3
    circuit_id: str = ""
    est_arrivee: bool = False
    provenance: str = ""  # source de l'alimentation (pour une arrivée)


@dataclass
class PointEau:
    type: str  # voir TYPES_EAU
    position: Tuple[float, float]
    label: str = ""


@dataclass
class Piece:
    """Repère : origine en bas à gauche, X vers l'est, Y vers le nord (mètres)."""

    nom: str
    largeur: float
    longueur: float
    ouvertures: List[Ouverture] = field(default_factory=list)
    electricite: List[PointElectrique] = field(default_factory=list)
    eau: List[PointEau] = field(default_factory=list)
    hauteur_plafond: float = HAUTEUR_PLAFOND_DEFAUT
    niveau: int = 0  # 0 : rez-de-chaussée ; voir assemblage.NIVEAUX
    # Coin intérieur sud-ouest dans le plan d'ensemble (m) ; None : pas encore placée.
    origine: Optional[Tuple[float, float]] = None


@dataclass
class ReglageCircuit:
    """Choix de l'utilisateur pour un circuit ; vide ou None : valeur automatique."""

    usage: str = ""  # voir USAGES_CIRCUIT
    calibre: Optional[int] = None  # A
    section: Optional[float] = None  # mm²
    liaison: Optional[float] = None  # câble jusqu'au tableau et entre pièces (m), si saisi


@dataclass
class ProjetLogement:
    nom: str = "Mon Logement"
    pieces: List[Piece] = field(default_factory=list)
    circuits: Dict[str, ReglageCircuit] = field(default_factory=dict)  # par nom de circuit
    marge_cable: float = 10.0  # % ajoutés aux longueurs (chutes, raccordements)
    hauteur_etage: float = 2.8  # m, plancher compris : câbles d'un niveau à l'autre
