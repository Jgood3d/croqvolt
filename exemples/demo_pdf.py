import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from plan_elec.domaine import Ouverture, Piece, PointEau, PointElectrique, ProjetLogement  # noqa: E402
from plan_elec.exports.pdf import generer_dossier_pdf  # noqa: E402

# Exemple : une cuisine et un salon, puis génération du dossier PDF.
cuisine = Piece(
    nom="Cuisine",
    largeur=4.0,
    longueur=3.5,
    ouvertures=[
        Ouverture(type="fenetre_1vantail", mur="nord", position=1.5, largeur=1.2)
    ],
    electricite=[
        PointElectrique(
            type="prise_simple",
            position=(0.5, 3.2),
            label="Plan de travail",
            circuit_id="C1",
        ),
        PointElectrique(
            type="interrupteur_simple",
            position=(0.2, 0.2),
            label="Entrée",
            circuit_id="C1",
        ),
    ],
    eau=[PointEau(type="lavabo", position=(0.5, 3.2), label="Évier")],
)

salon = Piece(
    nom="Salon",
    largeur=6.0,
    longueur=4.5,
    ouvertures=[
        Ouverture(type="baie_vitree", mur="sud", position=1.0, largeur=2.4)
    ],
    electricite=[
        PointElectrique(type="prise_double", position=(5.5, 0.3), label="TV")
    ],
)

if __name__ == "__main__":
    projet = ProjetLogement(nom="Maison", pieces=[cuisine, salon])
    generer_dossier_pdf(projet, "Dossier_Maison.pdf")
    print("Dossier_Maison.pdf généré")
