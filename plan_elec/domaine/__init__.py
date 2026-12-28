"""Cœur métier : entités, validation, règles, matériel, persistance, historique.

Aucune dépendance graphique (ni Qt, ni Matplotlib).
"""

from .assemblage import (
    EPAISSEUR_MUR,
    NIVEAUX,
    accrocher_piece,
    axe_vitrage,
    chevauchements,
    geometrie_porte,
    libelle_niveau,
    normale,
    pieces_placees,
    positions_affichage,
    rectangle,
    traits_murs,
)
from .catalogue import (
    CALIBRES,
    CATALOGUE_EAU,
    CATALOGUE_ELEC,
    CATALOGUE_OUVERTURES,
    SECTIONS,
    USAGES_CIRCUIT,
    libelle,
)
from .circuits import (
    BilanCircuit,
    bilan_circuits,
    cable_par_section,
    chaines_circuits,
    format_nombre,
    remarques,
)
from .entites import (
    HAUTEUR_PLAFOND_DEFAUT,
    MURS,
    PROVENANCES,
    TYPES_ELEC,
    TYPES_EAU,
    TYPES_OUVERTURE,
    Ouverture,
    Piece,
    PointEau,
    PointElectrique,
    ProjetLogement,
    ReglageCircuit,
)
from .historique import Historique
from .materiel import (
    calculer_nomenclature,
    circuits_ordonnes,
    estimer_longueur_cables,
    lister_arrivees,
    ordonner_circuit,
)
from .persistance import charger_json, sauvegarder_json
from .pieces import deplacer_piece, dupliquer_piece, nom_disponible, nouvelle_piece
from .placement import (
    placer_ouverture,
    placer_point,
    point_sur_mur,
    segment_ouverture,
)
from .regles_eau import rayons_volumes, verifier_volumes
from .validation import (
    ErreurSaisie,
    lire_nombre,
    longueur_mur,
    valider_dimensions,
    valider_hauteur,
    valider_ouverture,
    valider_position,
    verifier_coherence,
)
