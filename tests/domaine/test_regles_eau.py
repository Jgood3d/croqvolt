import pytest

from plan_elec.domaine import (
    Piece, PointEau, PointElectrique, rayons_volumes, verifier_volumes,
)


def pt(type_, pos, **kw):
    return PointElectrique(type=type_, position=pos, **kw)


# --- Volumes d'eau (modèle circulaire actuel, voir Architecture.md §8) ---

def test_pas_d_eau_pas_d_anomalie():
    p = Piece("Salon", 5, 4, electricite=[pt("prise_simple", (1, 1))])
    assert verifier_volumes(p) == []


def test_prise_dans_volume_1_douche():
    p = Piece("SdB", 3, 3, eau=[PointEau("douche", (1, 1))],
              electricite=[pt("prise_simple", (1.5, 1))])
    anomalies = verifier_volumes(p)
    assert len(anomalies) == 1
    assert "Volume 1" in anomalies[0][1]


def test_prise_dans_volume_2_seulement():
    # baignoire : volume 1 = 0.9 m, volume 2 = 1.5 m
    p = Piece("SdB", 3, 3, eau=[PointEau("baignoire", (1, 1))],
              electricite=[pt("prise_simple", (2.2, 1))])
    anomalies = verifier_volumes(p)
    assert len(anomalies) == 1
    assert "Volume 2" in anomalies[0][1]


@pytest.mark.parametrize("type_", ["interrupteur_simple", "va_et_vient", "tableau_elec"])
def test_appareillage_signale_en_volume_2(type_):
    p = Piece("SdB", 3, 3, eau=[PointEau("douche", (1, 1))],
              electricite=[pt(type_, (2.5, 1), hauteur=1.1)])
    assert "Volume 2" in verifier_volumes(p)[0][1]


def test_lavabo_ne_cree_pas_de_volume():
    p = Piece("SdB", 3, 3, eau=[PointEau("lavabo", (1, 1))],
              electricite=[pt("prise_simple", (1.1, 1))])
    assert rayons_volumes("lavabo") is None
    assert verifier_volumes(p) == []


@pytest.mark.parametrize("hauteur, attendu", [(2.25, 1), (2.5, 0)])
def test_hors_volumes_au_dessus_de_2m25(hauteur, attendu):
    p = Piece("SdB", 3, 3, eau=[PointEau("douche", (1, 1))],
              electricite=[pt("point_lumineux", (1.5, 1), hauteur=hauteur)])
    assert len(verifier_volumes(p)) == attendu


def test_prise_hors_volumes():
    p = Piece("SdB", 5, 5, eau=[PointEau("douche", (1, 1))],
              electricite=[pt("prise_simple", (4, 4))])
    assert verifier_volumes(p) == []


def test_tableau_signale_en_volume_1():
    p = Piece("SdB", 3, 3, eau=[PointEau("douche", (1, 1))],
              electricite=[pt("tableau_elec", (1.1, 1), hauteur=1.5)])
    assert "Volume 1" in verifier_volumes(p)[0][1]
