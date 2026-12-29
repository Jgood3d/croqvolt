"""Vérification du logiciel compilé : `CroqVolt --verifier journal.txt`.

Ouvre la fenêtre, puis produit un PDF et un DXF dans un dossier temporaire. Repère ainsi un
module oublié par PyInstaller. Le résultat est dans le journal (l'exécutable Windows n'a pas de
console) et dans le code de sortie : 0 si tout va bien, 1 sinon.
"""

import tempfile
import traceback
from pathlib import Path


def _verifier():
    from PyQt6.QtCore import QSettings

    from .domaine import Piece, PointEau, PointElectrique, ProjetLogement
    from .exports.dxf import exporter_dxf_logement
    from .exports.pdf import generer_dossier_pdf
    from .gui.fenetre import ICONE, FenetrePrincipale
    from .gui.soutien import IMAGE

    for image in (IMAGE, ICONE):
        if not image.is_file():
            raise FileNotFoundError(image)
    piece = Piece(
        "Séjour", 5.0, 4.0,
        electricite=[PointElectrique("tableau_elec", (0.0, 2.0)), PointElectrique("prise_simple", (5.0, 1.0), circuit_id="C1")],
        eau=[PointEau("lavabo", (2.0, 4.0))],
        origine=(0.0, 0.0),
    )
    projet = ProjetLogement("Vérification", [piece])
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as dossier:
        # Réglages à part : ne pas toucher à ceux de l'utilisateur.
        reglages = QSettings(str(Path(dossier) / "reglages.ini"), QSettings.Format.IniFormat)
        reglages.setValue("avertissement_masque", True)
        fenetre = FenetrePrincipale(reglages)
        fenetre.installer_projet(projet, None)
        fenetre.show()
        for nom, exporter in (("essai.pdf", generer_dossier_pdf), ("essai.dxf", exporter_dxf_logement)):
            chemin = Path(dossier) / nom
            exporter(projet, str(chemin))
            if chemin.stat().st_size < 1000:
                raise RuntimeError(f"{nom} est presque vide")
        fenetre.close()


def verifier(journal: str) -> int:
    try:
        _verifier()
    except Exception:
        Path(journal).write_text(traceback.format_exc(), encoding="utf-8")
        return 1
    Path(journal).write_text("OK\n", encoding="utf-8")
    return 0
