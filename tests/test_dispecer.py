"""Testovi dispečera: ispravnost rasporeda, ponovljivost, brzina i kriterij uspjeha."""

import time

import pytest

from dostava_sim.dispecer import naivni, pametni
from dostava_sim.generator import generiraj
from dostava_sim.izvjestaj import tekst, zapisi_csv
from dostava_sim.modeli import HLADNJACA, Dostava, Scenarij, napravi_vozilo
from dostava_sim.provjera import provjeri
from dostava_sim.usporedba import SEEDOVI, izmjeri, usporedi, zadovoljava_kriterij

from tests.pomocnici import narudzba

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


def _cijeli_tok(ime, seed, narudzbe, vozila, mapa):
    """Generator → dispečer → provjera → izvještaj u tekstu i CSV-u."""
    scenarij = generiraj(seed, narudzbe, vozila)
    raspored = DISPECERI[ime].rasporedi(scenarij)
    krsenja = provjeri(scenarij, raspored)
    ispis = tekst(raspored, "naslov", krsenja)
    csv_datoteke = zapisi_csv(raspored, mapa)
    return raspored, krsenja, ispis, csv_datoteke


@pytest.mark.parametrize("ime", DISPECERI)
def test_isti_seed_isti_rezultat(ime, tmp_path):
    """Dva neovisna prolaza od istog seeda daju isti raspored, ispis i CSV."""
    prvi = _cijeli_tok(ime, 42, 100, 5, tmp_path / "prvi")
    drugi = _cijeli_tok(ime, 42, 100, 5, tmp_path / "drugi")
    assert prvi[0] == drugi[0]
    assert prvi[2] == drugi[2]
    for a, b in zip(prvi[3], drugi[3]):
        assert a.read_bytes() == b.read_bytes()


@pytest.mark.parametrize("ime", DISPECERI)
def test_150_narudzbi_cijeli_tok_ispod_5_sekundi(ime, tmp_path):
    pocetak = time.perf_counter()
    _, krsenja, _, _ = _cijeli_tok(ime, 1, 150, 8, tmp_path)
    assert time.perf_counter() - pocetak < 5
    assert krsenja == []


@pytest.mark.parametrize("seed", SEEDOVI)
def test_kriterij_uspjeha(seed):
    naivna, pametna = usporedi(seed)
    assert zadovoljava_kriterij(naivna, pametna), (naivna, pametna)


@pytest.mark.parametrize("ime", DISPECERI)
@pytest.mark.parametrize("seed", [1, 42, 99])
def test_raspored_s_hladnjacama_nema_krsenja(ime, seed):
    scenarij = generiraj(seed, 100, 6, broj_hladnjaca=2)
    raspored = DISPECERI[ime].rasporedi(scenarij)
    assert provjeri(scenarij, raspored) == []


def test_pametni_hladnjaca_prvo_vozi_hladne():
    """Hladne narudžbe ne smiju ostati neisporučene zato što je hladnjača
    potrošila dan na obične."""
    scenarij = generiraj(42, 100, 6, broj_hladnjaca=2)
    raspored = pametni.rasporedi(scenarij)
    assert not any(n.hladnjaca for n in raspored.neisporucene)


def test_pametni_hladnjaca_bira_hladnu_prije_blize_obicne():
    obicna = narudzba("N1", 1, 0)  # bliža, pa bi bez prednosti bila prva
    hladna = narudzba("H1", 3, 4, hladnjaca=True)
    scenarij = Scenarij(vozila=(napravi_vozilo("V1", HLADNJACA),), narudzbe=(obicna, hladna))
    raspored = pametni.rasporedi(scenarij)
    dostave = [k.narudzba.id for k in raspored.rute[0].koraci if isinstance(k, Dostava)]
    assert dostave[0] == "H1"
    assert provjeri(scenarij, raspored) == []


def test_izmjeri_broji_sve_narudzbe():
    scenarij = generiraj(1, 100, 5)
    for dispecer in DISPECERI.values():
        m = izmjeri(dispecer.rasporedi(scenarij))
        assert m.isporucene + m.neisporucene == 100
