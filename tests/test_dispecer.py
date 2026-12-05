"""Testovi dispečera: ispravnost rasporeda, ponovljivost, brzina i kriterij uspjeha."""

import time

import pytest

from dostava_sim.dispecer import naivni, pametni
from dostava_sim.generator import generiraj
from dostava_sim.provjera import provjeri
from dostava_sim.usporedba import SEEDOVI, izmjeri, usporedi, zadovoljava_kriterij

DISPECERI = {"naivni": naivni, "pametni": pametni}


@pytest.mark.parametrize("ime", DISPECERI)
@pytest.mark.parametrize("seed", SEEDOVI)
def test_raspored_nema_krsenja(ime, seed):
    scenarij = generiraj(seed, 100, 5)
    raspored = DISPECERI[ime].rasporedi(scenarij)
    assert provjeri(scenarij, raspored) == []


@pytest.mark.parametrize("ime", DISPECERI)
@pytest.mark.parametrize("narudzbe, vozila", [(30, 3), (150, 8)])
def test_raspored_nema_krsenja_na_granicama_velicine(ime, narudzbe, vozila):
    scenarij = generiraj(7, narudzbe, vozila)
    assert provjeri(scenarij, DISPECERI[ime].rasporedi(scenarij)) == []


@pytest.mark.parametrize("ime", DISPECERI)
def test_isti_seed_isti_raspored(ime):
    scenarij = generiraj(42, 100, 5)
    assert DISPECERI[ime].rasporedi(scenarij) == DISPECERI[ime].rasporedi(scenarij)


@pytest.mark.parametrize("ime", DISPECERI)
def test_150_narudzbi_ispod_5_sekundi(ime):
    scenarij = generiraj(1, 150, 8)
    pocetak = time.perf_counter()
    DISPECERI[ime].rasporedi(scenarij)
    assert time.perf_counter() - pocetak < 5


@pytest.mark.parametrize("seed", SEEDOVI)
def test_kriterij_uspjeha(seed):
    naivna, pametna = usporedi(seed)
    assert zadovoljava_kriterij(naivna, pametna), (naivna, pametna)


def test_izmjeri_broji_sve_narudzbe():
    scenarij = generiraj(1, 100, 5)
    for dispecer in DISPECERI.values():
        m = izmjeri(dispecer.rasporedi(scenarij))
        assert m.isporucene + m.neisporucene == 100
