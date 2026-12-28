"""Bilan des circuits du logement : points, disjoncteur, section, longueur de câble, alertes.

Un circuit est identifié par son nom dans tout le logement : « C1 » dans deux pièces est
le même circuit. Contrôles indicatifs ; les limites sont dans `catalogue.py`.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from .catalogue import CALIBRE_MAX_SECTION, CATALOGUE_ELEC, USAGES_CIRCUIT, UsageCircuit
from .entites import Piece, PointElectrique, ProjetLogement, ReglageCircuit
from .materiel import longueur_trajet, ordonner_circuit

Etape = Tuple[Piece, PointElectrique]


@dataclass
class BilanCircuit:
    id: str
    usage: UsageCircuit
    usage_deduit: UsageCircuit  # proposé d'après les points, si l'usage n'est pas choisi
    nb_points: int
    calibre: int  # A
    section: float  # mm²
    pieces: List[str]
    longueur_pieces: float  # m, trajets dans les pièces
    liaison: Optional[float]  # m, jusqu'au tableau et entre pièces ; None : inconnue
    liaison_calculee: Optional[float]  # None : tableau absent ou pièce pas placée
    marge: float  # %
    alertes: List[str] = field(default_factory=list)

    @property
    def longueur_totale(self) -> float:
        return round((self.longueur_pieces + (self.liaison or 0.0)) * (1 + self.marge / 100), 2)


def format_nombre(v: float) -> str:
    """Nombre court à la française : 2.5 -> « 2,5 »."""
    return f"{v:g}".replace(".", ",")


def _est_tableau(el: PointElectrique) -> bool:
    return el.type == "tableau_elec"


def _points_par_circuit(projet: ProjetLogement) -> Dict[str, List]:
    """{circuit: [(pièce, points)]}. Le tableau seul ne fait pas entrer sa pièce dans un circuit."""
    circuits: Dict[str, List] = {}
    for piece in projet.pieces:
        par_id: Dict[str, List[PointElectrique]] = {}
        for el in piece.electricite:
            if el.circuit_id:
                par_id.setdefault(el.circuit_id, []).append(el)
        for cid, points in par_id.items():
            if any(not _est_tableau(el) for el in points):
                circuits.setdefault(cid, []).append((piece, points))
    return circuits


def _deduire_usage(points: List[PointElectrique]) -> str:
    symboles = {CATALOGUE_ELEC[el.type].symbole for el in points}
    if "prise" in symboles:
        return "prises_20"
    if "sortie_cable" in symboles:
        return "appareil"
    if symboles & {"point_lumineux", "interrupteur"}:
        return "eclairage"
    return "prises_20"


def _distance(projet: ProjetLogement, depart: Etape, arrivee: Etape) -> float:
    """Câble entre deux points, éventuellement de pièces différentes (alors toutes deux
    placées) : trajet horizontal, montées au plafond et changement de niveau."""
    (p, a), (q, b) = depart, arrivee
    if p is q:
        return longueur_trajet([a, b], p.hauteur_plafond)
    return (
        abs(p.origine[0] + a.position[0] - q.origine[0] - b.position[0])
        + abs(p.origine[1] + a.position[1] - q.origine[1] - b.position[1])
        + max(p.hauteur_plafond - a.hauteur, 0.0) + max(q.hauteur_plafond - b.hauteur, 0.0)
        + abs(p.niveau - q.niveau) * projet.hauteur_etage
    )


def _parcours(projet: ProjetLogement, groupes) -> Optional[Tuple[float, List[Etape]]]:
    """(liaison, étapes) d'un circuit parti du tableau : pièce la plus proche d'abord, puis de
    proche en proche. La liaison compte les trajets hors des pièces. None si le tableau
    manque ou si une pièce traversée n'est pas placée dans le plan d'ensemble."""
    tableau = next(
        ((p, el) for p in projet.pieces for el in p.electricite if _est_tableau(el)), None
    )
    if tableau is None:
        return None
    if any(p is not tableau[0] for p, _ in groupes) and any(
        p.origine is None for p in [tableau[0]] + [p for p, _ in groupes]
    ):
        return None
    restants = [[(p, el) for el in ordonner_circuit(points)] for p, points in groupes]
    liaison, etapes = 0.0, [tableau]
    while restants:
        troncon = min(restants, key=lambda t: _distance(projet, etapes[-1], t[0]))
        restants = [t for t in restants if t is not troncon]
        if troncon[0][1] is etapes[-1][1]:
            troncon = troncon[1:]  # le tableau porte le nom du circuit : déjà le départ
        else:
            liaison += _distance(projet, etapes[-1], troncon[0])
        etapes += troncon
    return round(liaison, 2), etapes


def chaines_circuits(projet: ProjetLogement) -> Dict[str, List[List[Etape]]]:
    """Points reliés de chaque circuit, pour le dessin : une chaîne depuis le tableau si le
    parcours est connu, sinon une chaîne par pièce."""
    chaines = {}
    for cid, groupes in _points_par_circuit(projet).items():
        parcours = _parcours(projet, groupes)
        chaines[cid] = [parcours[1]] if parcours else [
            [(p, el) for el in ordonner_circuit(points)] for p, points in groupes
        ]
    return chaines


def _alertes(bilan: BilanCircuit, points: List[PointElectrique]) -> List[str]:
    usage, alertes = bilan.usage, []
    if usage.points_max is not None and bilan.nb_points > usage.points_max:
        alertes.append(
            f"{bilan.nb_points} points pour {usage.points_max} au maximum ({usage.libelle})"
        )
    if bilan.section < usage.section:
        alertes.append(
            f"section de {format_nombre(bilan.section)} mm² : {format_nombre(usage.section)} mm²"
            f" au minimum ({usage.libelle})"
        )
    calibre_max = min(usage.calibre_max, CALIBRE_MAX_SECTION[bilan.section])
    if bilan.calibre > calibre_max:
        alertes.append(
            f"disjoncteur de {bilan.calibre} A : {calibre_max} A au maximum"
            f" ({usage.libelle}, {format_nombre(bilan.section)} mm²)"
        )
    symboles = {CATALOGUE_ELEC[el.type].symbole for el in points}
    if {"prise", "point_lumineux"} <= symboles:
        alertes.append("prises et éclairage sur le même circuit : à vérifier (prise commandée ?)")
    return alertes


def bilan_circuits(projet: ProjetLogement) -> List[BilanCircuit]:
    """Un bilan par circuit, dans l'ordre où ils apparaissent dans le projet."""
    bilans = []
    for cid, groupes in _points_par_circuit(projet).items():
        reglage = projet.circuits.get(cid, ReglageCircuit())
        points = [el for _, pts in groupes for el in pts]
        deduit = USAGES_CIRCUIT[_deduire_usage(points)]
        usage = USAGES_CIRCUIT[reglage.usage] if reglage.usage else deduit
        parcours = _parcours(projet, groupes)
        calculee = parcours[0] if parcours else None
        bilan = BilanCircuit(
            id=cid,
            usage=usage,
            usage_deduit=deduit,
            nb_points=sum(CATALOGUE_ELEC[el.type].points for el in points),
            calibre=usage.calibre if reglage.calibre is None else reglage.calibre,
            section=usage.section if reglage.section is None else reglage.section,
            pieces=[piece.nom for piece, _ in groupes],
            longueur_pieces=round(
                sum(longueur_trajet(ordonner_circuit(pts), p.hauteur_plafond) for p, pts in groupes), 2
            ),
            liaison=calculee if reglage.liaison is None else reglage.liaison,
            liaison_calculee=calculee,
            marge=projet.marge_cable,
        )
        bilan.alertes = _alertes(bilan, points)
        bilans.append(bilan)
    return bilans


def cable_par_section(bilans: List[BilanCircuit]) -> Dict[float, float]:
    """Longueur totale de câble (marge comprise) par section, de la plus petite à la plus grande."""
    totaux: Dict[float, float] = {}
    for b in bilans:
        totaux[b.section] = totaux.get(b.section, 0.0) + b.longueur_totale
    return {s: round(totaux[s], 1) for s in sorted(totaux)}


def points_sans_circuit(projet: ProjetLogement) -> List[Piece]:
    """Pièces de chaque point à raccorder qui n'a pas de circuit (une entrée par point)."""
    return [
        piece for piece in projet.pieces for el in piece.electricite
        if not el.circuit_id and not _est_tableau(el)
    ]


def remarques(projet: ProjetLogement, bilans: List[BilanCircuit]) -> List[str]:
    """Ce qui manque pour que le bilan soit complet."""
    lignes = []
    sans = points_sans_circuit(projet)
    if sans:
        noms = ", ".join(dict.fromkeys(p.nom for p in sans))
        lignes.append(f"{len(sans)} point(s) sans circuit, non compté(s) : {noms}")
    inconnues = [b.id for b in bilans if b.liaison is None]
    if inconnues:
        lignes.append(
            f"Liaison jusqu'au tableau non comptée pour : {', '.join(inconnues)}"
            " (placer le tableau et ces pièces dans le plan d'ensemble, ou saisir la longueur)"
        )
    return lignes
