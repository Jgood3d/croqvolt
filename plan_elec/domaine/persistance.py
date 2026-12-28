"""Sauvegarde et chargement d'un projet au format JSON."""

import json
import math
import os
from dataclasses import asdict

from .assemblage import NIVEAUX
from .catalogue import CALIBRES, SECTIONS, USAGES_CIRCUIT
from .entites import (
    HAUTEUR_PLAFOND_DEFAUT,
    MURS,
    TYPES_EAU,
    TYPES_ELEC,
    TYPES_OUVERTURE,
    Ouverture,
    Piece,
    PointEau,
    PointElectrique,
    ProjetLogement,
    ReglageCircuit,
)
from .validation import ErreurSaisie, valider_dimensions


def sauvegarder_json(projet: ProjetLogement, chemin_fichier: str) -> None:
    """Écrit d'abord un fichier temporaire : en cas d'échec, l'ancien projet reste intact."""
    contenu = json.dumps(asdict(projet), indent=4, ensure_ascii=False)
    temporaire = f"{chemin_fichier}.tmp"
    try:
        with open(temporaire, "w", encoding="utf-8") as f:
            f.write(contenu)
        os.replace(temporaire, chemin_fichier)
    except OSError:
        if os.path.exists(temporaire):
            os.remove(temporaire)
        raise


def charger_json(chemin_fichier: str) -> ProjetLogement:
    """Charge un projet. Lève ErreurSaisie si le fichier est illisible ou invalide."""
    try:
        with open(chemin_fichier, "r", encoding="utf-8") as f:
            data = json.load(f)
        return _projet_depuis_dict(data)
    except ErreurSaisie:
        raise
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError, AttributeError) as e:
        raise ErreurSaisie(
            f"Fichier de projet invalide ou illisible ({type(e).__name__} : {e})."
        ) from e


def _nombre(valeur) -> float:
    v = float(valeur)
    if not math.isfinite(v):
        raise ValueError(f"nombre invalide : {valeur}")
    return v


def _position(valeur):
    x, y = valeur
    return _nombre(x), _nombre(y)


def _type_connu(valeur, types):
    if valeur not in types:
        raise ValueError(f"valeur inconnue : {valeur}")
    return valeur


def _positif(valeur) -> float:
    v = _nombre(valeur)
    if v < 0:
        raise ValueError(f"valeur négative : {valeur}")
    return v


def _reglage_circuit(d) -> ReglageCircuit:
    usage, calibre, section, liaison = (d.get(c) for c in ("usage", "calibre", "section", "liaison"))
    return ReglageCircuit(
        usage=_type_connu(usage, USAGES_CIRCUIT) if usage else "",
        calibre=None if calibre is None else int(_type_connu(calibre, CALIBRES)),
        section=None if section is None else float(_type_connu(section, SECTIONS)),
        liaison=None if liaison is None else _positif(liaison),
    )


def _projet_depuis_dict(data) -> ProjetLogement:
    projet = ProjetLogement(
        nom=str(data.get("nom") or "Mon Logement"),
        circuits={str(cid): _reglage_circuit(d) for cid, d in data.get("circuits", {}).items()},
        marge_cable=_positif(data.get("marge_cable", ProjetLogement.marge_cable)),
        hauteur_etage=_positif(data.get("hauteur_etage", ProjetLogement.hauteur_etage)),
    )
    for p_data in data.get("pieces", []):
        piece = Piece(
            nom=str(p_data["nom"]),
            largeur=_nombre(p_data["largeur"]),
            longueur=_nombre(p_data["longueur"]),
            ouvertures=[
                Ouverture(
                    type=_type_connu(o["type"], TYPES_OUVERTURE),
                    mur=_type_connu(o["mur"], MURS),
                    position=_nombre(o["position"]),
                    largeur=_nombre(o["largeur"]),
                )
                for o in p_data.get("ouvertures", [])
            ],
            electricite=[
                PointElectrique(
                    type=_type_connu(e["type"], TYPES_ELEC),
                    position=_position(e["position"]),
                    label=e.get("label", ""),
                    hauteur=_nombre(e.get("hauteur", 0.3)),
                    circuit_id=e.get("circuit_id", ""),
                    est_arrivee=e.get("est_arrivee", False),
                    provenance=e.get("provenance", ""),
                )
                for e in p_data.get("electricite", [])
            ],
            eau=[
                PointEau(
                    type=_type_connu(w["type"], TYPES_EAU),
                    position=_position(w["position"]),
                    label=w.get("label", ""),
                )
                for w in p_data.get("eau", [])
            ],
            hauteur_plafond=_nombre(p_data.get("hauteur_plafond", HAUTEUR_PLAFOND_DEFAUT)),
            niveau=int(_type_connu(p_data.get("niveau", 0), NIVEAUX)),
            origine=None if p_data.get("origine") is None else _position(p_data["origine"]),
        )
        try:
            valider_dimensions(piece.largeur, piece.longueur, piece.hauteur_plafond)
        except ErreurSaisie as e:
            raise ErreurSaisie(f"Pièce « {piece.nom} » : {e}") from e
        projet.pieces.append(piece)
    return projet
