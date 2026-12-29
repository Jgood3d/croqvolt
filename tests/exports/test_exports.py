import shutil
import subprocess
from pathlib import Path
from io import BytesIO

import pytest

from plan_elec import avertissement
from plan_elec.domaine import (
    Ouverture, Piece, PointEau, PointElectrique, ProjetLogement, circuits_ordonnes,
    verifier_volumes,
)


@pytest.fixture
def piece():
    return Piece(
        "Cuisine", 4.0, 3.5,
        ouvertures=[Ouverture("fenetre_1vantail", "nord", 1.5, 1.2),
                    Ouverture("porte_interieure", "sud", 0.5, 0.9)],
        electricite=[
            PointElectrique("arrivee_alim", (0.1, 0.1), circuit_id="C1",
                            est_arrivee=True, provenance="GTL", hauteur=2.5),
            PointElectrique("prise_simple", (0.5, 3.2), label="Plan de travail", circuit_id="C1"),
            PointElectrique("interrupteur_simple", (3, 0.2), circuit_id="C1", hauteur=1.1),
        ],
        eau=[PointEau("lavabo", (0.5, 3.2), label="Évier")],
    )


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext absent")
def test_pdf_contient_l_avertissement_sur_chaque_page(tmp_path, piece):
    from plan_elec.exports.pdf import generer_dossier_pdf

    projet = ProjetLogement("Maison", [piece, Piece("Salon", 5, 4)])
    pdf = tmp_path / "d.pdf"
    generer_dossier_pdf(projet, str(pdf))
    texte = subprocess.run(["pdftotext", "-layout", str(pdf), "-"],
                           capture_output=True, text=True, check=True).stdout
    pages = texte.split("\f")
    pages = [p for p in pages if p.strip()]
    assert len(pages) == 3  # nomenclature + 2 pièces
    assert avertissement.TITRE in pages[0]
    assert all("ne se substitue pas aux règles" in p for p in pages)
    assert "ne vaut pas" not in texte and "Non-conformités NF" not in texte


def test_dxf_contient_la_note(tmp_path, piece):
    ezdxf = pytest.importorskip("ezdxf")
    from plan_elec.exports.dxf import exporter_dxf_piece

    f = tmp_path / "p.dxf"
    exporter_dxf_piece(piece, str(f))
    doc = ezdxf.readfile(str(f))
    textes = [t.dxf.text for t in doc.modelspace().query("TEXT")]
    assert avertissement.TEXTE_DXF in textes


def test_avertissement_de_l_installateur_windows():
    """L'installateur affiche une copie du texte : elle doit suivre avertissement.py."""
    copie = Path(__file__).parents[2] / "packaging" / "windows" / "avertissement.txt"
    attendu = f"{avertissement.TITRE}\n\n{avertissement.TEXTE_LONG}\n"
    assert copie.read_text(encoding="utf-8-sig") == attendu


def test_textes_d_avertissement():
    assert "NF C 15-100" in avertissement.TEXTE_COURT
    assert "pas un guide" in avertissement.TEXTE_LONG
    assert "ne garantit donc pas la conformité" in avertissement.TEXTE_LONG


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext absent")
def test_pdf_tableau_des_arrivees_avec_source(tmp_path, piece):
    from plan_elec.exports.pdf import generer_dossier_pdf

    pdf = tmp_path / "d.pdf"
    generer_dossier_pdf(ProjetLogement("Maison", [piece]), str(pdf))
    page1 = subprocess.run(["pdftotext", "-layout", "-f", "1", "-l", "1", str(pdf), "-"],
                           capture_output=True, text=True, check=True).stdout
    assert "Arrivées d'alimentation" in page1
    ligne = next(l for l in page1.splitlines() if "GTL" in l)
    assert "Cuisine" in ligne and "C1" in ligne


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext absent")
def test_pdf_sans_arrivee_le_dit(tmp_path):
    from plan_elec.exports.pdf import generer_dossier_pdf

    pdf = tmp_path / "d.pdf"
    generer_dossier_pdf(ProjetLogement("M", [Piece("Salon", 5, 4)]), str(pdf))
    texte = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True,
                           text=True, check=True).stdout
    assert "Aucune arrivée d'alimentation saisie" in texte


@pytest.mark.skipif(shutil.which("pdfimages") is None, reason="pdfimages absent")
def test_pdf_plan_agrandi_sur_la_largeur_de_la_page(tmp_path, piece):
    from plan_elec.exports.pdf import generer_dossier_pdf

    pdf = tmp_path / "d.pdf"
    generer_dossier_pdf(ProjetLogement("M", [piece]), str(pdf))
    lignes = subprocess.run(["pdfimages", "-list", str(pdf)], capture_output=True,
                            text=True, check=True).stdout.splitlines()[2:]
    cols = lignes[0].split()
    largeur_px, ppi_x = int(cols[3]), float(cols[12])
    largeur_pt = largeur_px / ppi_x * 72
    assert largeur_pt > 400, largeur_pt  # avant : 400 pt de côté au maximum
    assert largeur_pt <= 515 + 1


def test_pdf_sans_reperes_possible(tmp_path, piece):
    from plan_elec.exports.pdf import generer_dossier_pdf

    pdf = tmp_path / "d.pdf"
    generer_dossier_pdf(ProjetLogement("M", [piece]), str(pdf), reperes=False)
    assert pdf.stat().st_size > 1000


def test_pdf_accepte_les_caracteres_speciaux(tmp_path):
    from plan_elec.exports.pdf import generer_dossier_pdf

    piece = Piece("Cellier <b> & cave", 3, 3, eau=[PointEau("douche", (1, 1))],
                  electricite=[PointElectrique("prise_simple", (1, 1), label="<TV> & box")])
    pdf = tmp_path / "d.pdf"
    generer_dossier_pdf(ProjetLogement("Chez <moi>", [piece]), str(pdf))
    assert pdf.stat().st_size > 1000


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext absent")
def test_pdf_tableau_des_circuits(tmp_path):
    from plan_elec.exports.pdf import generer_dossier_pdf

    points = [PointElectrique("prise_double", (1, 1), circuit_id="C<1>")] * 7
    pdf = tmp_path / "d.pdf"
    generer_dossier_pdf(ProjetLogement("M", [Piece("Salon", 5, 4, electricite=points)]), str(pdf))
    texte = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True,
                           text=True, check=True).stdout
    assert "Circuits du logement" in texte and "14 / 12" in texte and "2,5 mm²" in texte
    assert "14 points pour 12 au maximum" in texte and "Liaison jusqu'au tableau non comptée" in texte


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext absent")
def test_pdf_plan_d_ensemble_par_niveau(tmp_path):
    from plan_elec.exports.pdf import generer_dossier_pdf

    projet = ProjetLogement("M", [Piece("A", 4, 3, origine=(0, 0)), Piece("B", 4, 3, origine=(0, 0), niveau=1), Piece("C", 2, 2)])
    pdf = tmp_path / "d.pdf"
    generer_dossier_pdf(projet, str(pdf))
    texte = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    assert "Plan d'ensemble : Rez-de-chaussée" in texte and "Plan d'ensemble : 1er étage" in texte
    assert "absentes de ce plan : C" in texte
