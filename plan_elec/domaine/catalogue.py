"""Catalogue des types d'éléments : le seul endroit à modifier pour en ajouter un.

Chaque type réunit son libellé affiché, sa hauteur de pose, son symbole et ses règles.
Les clés ("prise_simple"...) sont écrites dans les fichiers de projet : ne pas les renommer.
"""

from dataclasses import dataclass
from typing import Dict, Optional


@dataclass(frozen=True)
class TypeElec:
    libelle: str
    # Hauteur usuelle proposée (m) : valeur de confort modifiable, pas une prescription.
    hauteur: float
    symbole: str  # clé de `rendu.symboles.SYMBOLES`
    interdit_volume2: bool = False  # signalé aussi dans le volume 2 (tous le sont dans le 1)
    points: int = 0  # points comptés sur le circuit (prise double : 2 ; commande : 0)


@dataclass(frozen=True)
class TypeEau:
    libelle: str
    # Rayon du volume 1 (m) ; None : ce point d'eau ne crée pas de volume à lui seul.
    rayon_volume1: Optional[float] = None


@dataclass(frozen=True)
class TypeOuverture:
    libelle: str
    trace: str  # "vitrage" ou "porte"


@dataclass(frozen=True)
class UsageCircuit:
    libelle: str
    section: float  # section minimale des conducteurs en cuivre (mm²), proposée par défaut
    calibre: int  # disjoncteur proposé par défaut (A)
    calibre_max: int  # (A)
    points_max: Optional[int] = None  # None : pas de limite contrôlée


CATALOGUE_ELEC: Dict[str, TypeElec] = {
    "prise_simple": TypeElec("Prise simple", 0.3, "prise", interdit_volume2=True, points=1),
    "prise_double": TypeElec("Prise double", 0.3, "prise", interdit_volume2=True, points=2),
    "interrupteur_simple": TypeElec("Interrupteur simple", 1.1, "interrupteur", interdit_volume2=True),
    "va_et_vient": TypeElec("Va-et-vient", 1.1, "interrupteur", interdit_volume2=True),
    "point_lumineux": TypeElec("Point lumineux", 2.5, "point_lumineux", points=1),
    "sortie_cable": TypeElec("Sortie de câble", 0.3, "sortie_cable", points=1),
    "arrivee_alim": TypeElec("Arrivée d'alimentation", 2.5, "arrivee"),
    "tableau_elec": TypeElec("Tableau électrique", 1.5, "tableau", interdit_volume2=True),
}

CATALOGUE_EAU: Dict[str, TypeEau] = {
    "douche": TypeEau("Douche", 1.2),
    "baignoire": TypeEau("Baignoire", 0.9),
    "lavabo": TypeEau("Lavabo"),
}

CATALOGUE_OUVERTURES: Dict[str, TypeOuverture] = {
    "fenetre_1vantail": TypeOuverture("Fenêtre 1 vantail", "vitrage"),
    "fenetre_2vantaux": TypeOuverture("Fenêtre 2 vantaux", "vitrage"),
    "porte_interieure": TypeOuverture("Porte intérieure", "porte"),
    "baie_vitree": TypeOuverture("Baie vitrée", "vitrage"),
}

# Limites relevées dans le tableau 10-1F de la NF C 15-100 tel que publié par Nexans
# (« Tableau section et calibres », 2022) et dans les guides Legrand (2022 à 2026) :
# à faire valider au regard de la norme en vigueur.
USAGES_CIRCUIT: Dict[str, UsageCircuit] = {
    "eclairage": UsageCircuit("Éclairage", 1.5, 16, 16, points_max=8),
    "prises_16": UsageCircuit("Prises 16 A", 1.5, 16, 16, points_max=8),
    "prises_20": UsageCircuit("Prises 20 A", 2.5, 20, 20, points_max=12),
    "prises_cuisine": UsageCircuit("Prises de cuisine", 2.5, 20, 20, points_max=6),
    "appareil": UsageCircuit("Appareil dédié (four, lave-linge…)", 2.5, 20, 20, points_max=1),
    "plaque": UsageCircuit("Plaque de cuisson (monophasé)", 6.0, 32, 32, points_max=1),
    "chauffe_eau": UsageCircuit("Chauffe-eau", 2.5, 20, 20, points_max=1),
    "chauffage": UsageCircuit("Chauffage (4500 W max.)", 2.5, 20, 20),
    "volets": UsageCircuit("Volets roulants", 1.5, 16, 16),
    "vmc": UsageCircuit("VMC (jusqu'à 16 A selon notice)", 1.5, 2, 16, points_max=1),
}
# Disjoncteur maximal selon la section (même source)
CALIBRE_MAX_SECTION: Dict[float, int] = {1.5: 16, 2.5: 20, 4.0: 25, 6.0: 32}
SECTIONS = tuple(CALIBRE_MAX_SECTION)
CALIBRES = (2, 10, 16, 20, 25, 32)


def libelle(type_: str) -> str:
    """Nom affiché d'un type (électricité, eau ou ouverture)."""
    for catalogue in (CATALOGUE_ELEC, CATALOGUE_EAU, CATALOGUE_OUVERTURES):
        if type_ in catalogue:
            return catalogue[type_].libelle
    return type_
