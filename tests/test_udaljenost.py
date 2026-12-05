"""Testovi udaljenosti i vremena vožnje."""

import pytest

from dostava_sim.modeli import DEPO, Lokacija
from dostava_sim.udaljenost import km, minute


def test_trokut_3_4_5():
    cilj = Lokacija(3.0, 4.0)
    # Zračna linija je 5 km, cesta 5 × 1,3 = 6,5 km.
    assert km(DEPO, cilj) == pytest.approx(6.5)
    # 6,5 km pri 50 km/h = 7,8 min, zaokruženo naviše = 8 min.
    assert minute(DEPO, cilj) == 8


def test_ista_tocka_je_nula():
    assert km(DEPO, DEPO) == 0
    assert minute(DEPO, DEPO) == 0


def test_udaljenost_je_simetricna():
    a, b = Lokacija(-12.3, 4.5), Lokacija(7.0, -20.1)
    assert km(a, b) == km(b, a)
    assert minute(a, b) == minute(b, a)
