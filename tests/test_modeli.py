"""Testovi izračunatih svojstava rute."""

import pytest

from dostava_sim.modeli import KAMION, KOMBI, napravi_vozilo

from tests.pomocnici import narudzba, slozi_rutu

KOMBI_1 = napravi_vozilo("V1", KOMBI)
KAMION_1 = napravi_vozilo("V2", KAMION)


def test_ruta_izvodi_km_kraj_dana_i_ture():
    # Depo → (3, 4) → depo, zatim utovar i depo → (6, 8) → depo.
    ruta = slozi_rutu(KOMBI_1, [
        narudzba("N1", 3, 4), "depo", "utovar", narudzba("N2", 6, 8), "depo",
    ])
    assert ruta.ukupno_km == pytest.approx(6.5 * 2 + 13.0 * 2)
    assert ruta.kraj_dana == ruta.koraci[-1].dolazak
    assert [[d.narudzba.id for d in t] for t in ruta.ture] == [["N1"], ["N2"]]


def test_pauza_ne_mijenja_mjesto_za_km():
    # Depo → (3, 4), pauza na adresi, → (6, 8) → depo.
    # Pauza je ondje gdje je kamion stao, pa iduća vožnja kreće s (3, 4), a ne iz depoa.
    ruta = slozi_rutu(KAMION_1, [
        narudzba("N1", 3, 4), "pauza", narudzba("N2", 6, 8), "depo",
    ])
    assert ruta.ukupno_km == pytest.approx(6.5 + 6.5 + 13.0)


def test_prazna_ruta():
    ruta = slozi_rutu(KOMBI_1, [])
    assert ruta.ukupno_km == 0
    assert ruta.kraj_dana == ruta.polazak
    assert ruta.ture == ()
