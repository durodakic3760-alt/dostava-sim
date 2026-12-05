"""Testovi ravnomjernog dispečera i trećeg stupca usporedbe."""

import time
from collections import Counter

import pytest

from dostava_sim.dispecer import ravnomjerni
from dostava_sim.generator import generiraj
from dostava_sim.modeli import Dostava
from dostava_sim.provjera import provjeri
from dostava_sim.usporedba import (
    SEEDOVI,
    Metrike,
    kriteriji,
    tablica,
    usporedi,
    usporedi_sve,
    zadovoljava_kriterij,
)


@pytest.mark.parametrize("hladnjace", [0, 1])
@pytest.mark.parametrize("seed", SEEDOVI)
def test_raspored_nema_krsenja(seed, hladnjace):
    scenarij = generiraj(seed, 100, 5, broj_hladnjaca=hladnjace)
    assert provjeri(scenarij, ravnomjerni.rasporedi(scenarij)) == []


def test_isti_seed_isti_raspored():
    prvi = ravnomjerni.rasporedi(generiraj(42, 100, 5))
    drugi = ravnomjerni.rasporedi(generiraj(42, 100, 5))
    assert prvi == drugi


@pytest.mark.parametrize("hladnjace", [0, 1])
@pytest.mark.parametrize("seed", [1, 42, 99])
def test_svaka_narudzba_tocno_jednom(seed, hladnjace):
    """Pravilo 6: svaka narudžba je ili isporučena ili neisporučena, točno jednom."""
    scenarij = generiraj(seed, 100, 5, broj_hladnjaca=hladnjace)
    raspored = ravnomjerni.rasporedi(scenarij)
    ids = [k.narudzba.id for r in raspored.rute for k in r.koraci if isinstance(k, Dostava)]
    ids += [n.id for n in raspored.neisporucene]
    brojac = Counter(ids)
    assert set(brojac) == {n.id for n in scenarij.narudzbe}
    assert all(b == 1 for b in brojac.values())


def test_150_narudzbi_ispod_5_sekundi():
    scenarij = generiraj(1, 150, 8)
    pocetak = time.perf_counter()
    raspored = ravnomjerni.rasporedi(scenarij)
    assert time.perf_counter() - pocetak < 5
    assert provjeri(scenarij, raspored) == []


def test_seed_42_svako_vozilo_vozi():
    """Poznata slabost 1: kod pametnog V3 ostaje bez dostava."""
    raspored = ravnomjerni.rasporedi(generiraj(42, 100, 5))
    for ruta in raspored.rute:
        assert any(isinstance(k, Dostava) for k in ruta.koraci), ruta.vozilo.id


def test_rute_u_redoslijedu_vozila():
    scenarij = generiraj(3, 60, 4, broj_hladnjaca=1)
    raspored = ravnomjerni.rasporedi(scenarij)
    assert tuple(r.vozilo for r in raspored.rute) == scenarij.vozila


def _m(km_po, kasnjenja, neisporucene, isporucene=10):
    return Metrike(
        km=km_po * isporucene,
        isporucene=isporucene,
        kasnjenja=kasnjenja,
        prosjek_kasnjenja_min=0.0,
        neisporucene=neisporucene,
        radno_vrijeme_pct=0.0,
        popunjenost_masa_pct=0.0,
    )


def test_kriteriji_redoslijed_parova():
    """Stupci su (P prema N, R prema N, R prema P)."""
    n = _m(30, 10, 5)
    p = _m(10, 2, 0)
    r = _m(12, 1, 0)  # bolji od N, ali više km/narudžbi od P
    assert kriteriji(n, p, r) == (True, True, False)
    assert kriteriji(n, p, _m(9, 2, 0)) == (True, True, True)


def test_usporedi_sve_slaze_se_s_usporedi():
    n, p, r = usporedi_sve(1)
    assert (n, p) == usporedi(1)
    assert r.isporucene + r.neisporucene == 100


def test_tablica_ima_nove_stupce_i_zbroj():
    ispis = tablica(seedovi=[1, 2])
    retci = ispis.splitlines()
    zaglavlje = next(r for r in retci if r.startswith("seed"))
    assert "km N/P/R" in zaglavlje
    assert "| kriterij | kriterij R/N | kriterij R/P" in zaglavlje
    redak_1 = next(r for r in retci if r.strip().startswith("1 |"))
    n, p, r = usporedi_sve(1)
    oznake = ["DA" if k else "NE" for k in kriteriji(n, p, r)]
    assert redak_1.split("|")[-3:] == [f" {oznake[0]:>8} ", f" {oznake[1]:>12} ", f" {oznake[2]:>12}"]
    assert f"{n.kasnjenja}/{p.kasnjenja}/{r.kasnjenja}" in redak_1
    zbroj = retci[-1]
    assert zbroj.startswith("Zbroj DA:")
    assert "/2" in zbroj and "kriterij R/N" in zbroj and "kriterij R/P" in zbroj
    assert zadovoljava_kriterij(n, p) == (oznake[0] == "DA")
