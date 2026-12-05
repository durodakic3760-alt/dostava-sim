"""Testovi izračunatih svojstava rute."""

import pytest

from dostava_sim.modeli import KOMBI, napravi_vozilo

from tests.pomocnici import narudzba, slozi_rutu

KOMBI_1 = napravi_vozilo("V1", KOMBI)


def test_ruta_izvodi_km_kraj_dana_i_ture():
    # Depo → (3, 4) → depo, zatim utovar i depo → (6, 8) → depo.
    ruta = slozi_rutu(KOMBI_1, [
        narudzba("N1", 3, 4), "depo", "utovar", narudzba("N2", 6, 8), "depo",
    ])
    assert ruta.ukupno_km == pytest.approx(6.5 * 2 + 13.0 * 2)
    assert ruta.kraj_dana == ruta.koraci[-1].dolazak
    assert [[d.narudzba.id for d in t] for t in ruta.ture] == [["N1"], ["N2"]]


def test_prazna_ruta():
    ruta = slozi_rutu(KOMBI_1, [])
    assert ruta.ukupno_km == 0
    assert ruta.kraj_dana == ruta.polazak
    assert ruta.ture == ()
