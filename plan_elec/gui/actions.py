"""Actions du menu Fichier : projet (JSON) et exports (PDF, DXF)."""

import os
import re
import subprocess
import sys

from PyQt6.QtCore import QStandardPaths
from PyQt6.QtWidgets import QFileDialog, QMessageBox

from ..domaine import ErreurSaisie, ProjetLogement, charger_json, sauvegarder_json

FILTRE_PROJET = "Projet (*.json)"


# --- choix de fichiers ------------------------------------------------
def nom_de_fichier(nom: str) -> str:
    """Remplace les caractères interdits dans un nom de fichier Windows."""
    return re.sub(r'[\\/:*?"<>|]', "-", nom).strip(" .") or "Sans nom"


def _dossier(fenetre) -> str:
    """Dossier du projet, sinon le dernier utilisé, sinon Documents."""
    if fenetre.chemin_projet:
        return os.path.dirname(fenetre.chemin_projet)
    dernier = fenetre.settings.value("dernier_dossier", "", type=str)
    if dernier and os.path.isdir(dernier):
        return dernier
    return QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)


def choisir_sortie(fenetre, titre: str, nom: str, extension: str, filtre: str) -> str:
    """Demande où écrire un fichier ; chaîne vide si l'utilisateur renonce."""
    dialogue = QFileDialog(fenetre, titre, _dossier(fenetre), filtre)
    dialogue.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
    dialogue.setDefaultSuffix(extension)
    dialogue.selectFile(f"{nom_de_fichier(nom)}.{extension}")
    if not dialogue.exec():
        return ""
    chemin = dialogue.selectedFiles()[0]
    fenetre.settings.setValue("dernier_dossier", os.path.dirname(chemin))
    return chemin


def choisir_projet(fenetre) -> str:
    chemin, _ = QFileDialog.getOpenFileName(
        fenetre, "Ouvrir un projet", _dossier(fenetre), FILTRE_PROJET
    )
    if chemin:
        fenetre.settings.setValue("dernier_dossier", os.path.dirname(chemin))
    return chemin


# --- projet -----------------------------------------------------------
def demander_enregistrement(fenetre) -> str:
    """« enregistrer », « abandonner » ou « annuler »."""
    boite = QMessageBox(fenetre)
    boite.setIcon(QMessageBox.Icon.Question)
    boite.setWindowTitle("Modifications non enregistrées")
    boite.setText(f"Enregistrer les modifications de « {fenetre.projet.nom} » ?")
    oui = boite.addButton("Enregistrer", QMessageBox.ButtonRole.AcceptRole)
    non = boite.addButton("Ne pas enregistrer", QMessageBox.ButtonRole.DestructiveRole)
    retour = boite.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
    boite.setDefaultButton(oui)
    boite.setEscapeButton(retour)
    boite.exec()
    return {oui: "enregistrer", non: "abandonner"}.get(boite.clickedButton(), "annuler")


def confirmer_abandon(fenetre) -> bool:
    """Vrai si l'on peut quitter le projet courant sans perdre de travail à l'insu de l'utilisateur."""
    if not fenetre.valider_saisie_en_cours():
        return False
    if not fenetre.est_modifie:
        return True
    choix = demander_enregistrement(fenetre)
    if choix == "enregistrer":
        return enregistrer_projet(fenetre)
    return choix == "abandonner"


def nouveau_projet(fenetre):
    from .fenetre import projet_vierge

    if confirmer_abandon(fenetre):
        fenetre.installer_projet(projet_vierge(), None)


def ouvrir_projet(fenetre):
    if not confirmer_abandon(fenetre):
        return
    chemin = choisir_projet(fenetre)
    if not chemin:
        return
    try:
        projet: ProjetLogement = charger_json(chemin)
    except ErreurSaisie as exc:
        QMessageBox.critical(fenetre, "Ouverture impossible", str(exc))
        return
    if not projet.pieces:
        QMessageBox.warning(fenetre, "Ouverture", "Ce projet ne contient aucune pièce.")
        return
    fenetre.installer_projet(projet, chemin)


def enregistrer_projet(fenetre) -> bool:
    """Enregistre dans le fichier du projet. Vrai si c'est fait."""
    if not fenetre.chemin_projet:
        return enregistrer_projet_sous(fenetre)
    return fenetre.valider_saisie_en_cours() and _ecrire_projet(fenetre, fenetre.chemin_projet)


def enregistrer_projet_sous(fenetre) -> bool:
    if not fenetre.valider_saisie_en_cours():
        return False
    chemin = choisir_sortie(
        fenetre, "Enregistrer le projet", fenetre.projet.nom, "json", FILTRE_PROJET
    )
    return bool(chemin) and _ecrire_projet(fenetre, chemin)


def _ecrire_projet(fenetre, chemin: str) -> bool:
    try:
        sauvegarder_json(fenetre.projet, chemin)
    except OSError as exc:
        QMessageBox.critical(fenetre, "Erreur", f"Enregistrement impossible : {exc}")
        return False
    fenetre.marquer_enregistre(chemin)
    fenetre.statusBar().showMessage(f"Projet enregistré : {chemin}", 5000)
    return True


# --- exports ----------------------------------------------------------
def ouvrir_avec_le_systeme(chemin: str) -> None:
    if sys.platform.startswith("win"):
        os.startfile(chemin)
    elif sys.platform.startswith("darwin"):
        subprocess.run(["open", chemin], check=True)
    else:
        subprocess.run(["xdg-open", chemin], check=True)


def _exporter(fenetre, chemin: str, ecrire) -> bool:
    try:
        ecrire()
    except PermissionError:
        QMessageBox.critical(
            fenetre, "Export impossible",
            f"Impossible d'écrire {chemin}.\nS'il est ouvert dans un autre logiciel,"
            " fermez-le puis recommencez.",
        )
        return False
    except Exception as exc:
        QMessageBox.critical(fenetre, "Export impossible", f"L'export a échoué : {exc}")
        return False
    fenetre.statusBar().showMessage(f"Fichier créé : {chemin}", 8000)
    return True


def generer_pdf(fenetre):
    if not fenetre.valider_saisie_en_cours():
        return
    chemin = choisir_sortie(
        fenetre, "Exporter le dossier PDF", f"Dossier_Elec_{fenetre.projet.nom}", "pdf", "PDF (*.pdf)"
    )
    if not chemin:
        return

    def ecrire():
        from ..exports.pdf import generer_dossier_pdf  # import différé (reportlab)

        generer_dossier_pdf(
            fenetre.projet, chemin, reperes=fenetre.panneau_plan.chk_reperes.isChecked()
        )

    if _exporter(fenetre, chemin, ecrire):
        try:
            ouvrir_avec_le_systeme(chemin)
        except (OSError, subprocess.CalledProcessError) as exc:
            QMessageBox.warning(
                fenetre, "PDF créé", f"Le PDF est créé mais n'a pas pu être ouvert : {exc}"
            )


def exporter_dxf(fenetre):
    if not fenetre.valider_saisie_en_cours():
        return
    chemin = choisir_sortie(
        fenetre, "Exporter la pièce en DXF", fenetre.piece_active.nom, "dxf", "DXF (*.dxf)"
    )
    if not chemin:
        return

    def ecrire():
        from ..exports.dxf import exporter_dxf_piece

        exporter_dxf_piece(fenetre.piece_active, chemin)

    _exporter(fenetre, chemin, ecrire)


def exporter_dxf_logement(fenetre):
    if not fenetre.valider_saisie_en_cours():
        return
    absentes = [p.nom for p in fenetre.projet.pieces if p.origine is None]
    if len(absentes) == len(fenetre.projet.pieces):
        QMessageBox.warning(
            fenetre, "Export DXF", "Placez d'abord les pièces dans l'onglet « Plan d'ensemble »."
        )
        return
    chemin = choisir_sortie(
        fenetre, "Exporter le logement en DXF", fenetre.projet.nom, "dxf", "DXF (*.dxf)"
    )
    if not chemin:
        return

    def ecrire():
        from ..exports.dxf import exporter_dxf_logement as exporter

        exporter(fenetre.projet, chemin)

    if _exporter(fenetre, chemin, ecrire) and absentes:
        QMessageBox.warning(
            fenetre, "Export DXF",
            f"Fichier créé, sans les pièces qui ne sont pas placées : {', '.join(absentes)}.",
        )
