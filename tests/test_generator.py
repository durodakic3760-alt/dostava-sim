"""Testovi generatora: ponovljivost i granice podataka."""

import pytest

from dostava_sim.generator import POLA_PODRUCJA_KM, generiraj
from dostava_sim.modeli import KAMION, KOMBI
from dostava_sim.pravila import KRAJ_DANA, POCETAK_DANA


def test_isti_seed_isti_podaci():
    prvi = generiraj(seed=42, broj_narudzbi=100, broj_vozila=5)
    drugi = generiraj(seed=42, broj_narudzbi=100, broj_vozila=5)
    assert prvi == drugi


def test_razlicit_seed_razliciti_podaci():
    prvi = generiraj(seed=42, broj_narudzbi=100, broj_vozila=5)
    drugi = generiraj(seed=43, broj_narudzbi=100, broj_vozila=5)
    assert prvi.narudzbe != drugi.narudzbe


def test_granice_generatora():
    scenarij = generiraj(seed=7, broj_narudzbi=150, broj_vozila=8)

    assert len(scenarij.narudzbe) == 150
    assert len(scenarij.vozila) == 8

    tipovi = {v.tip for v in scenarij.vozila}
    assert tipovi == {KOMBI, KAMION}

    for n in scenarij.narudzbe:
        assert abs(n.lokacija.x) <= POLA_PODRUCJA_KM
        assert abs(n.lokacija.y) <= POLA_PODRUCJA_KM
        assert POCETAK_DANA <= n.prozor_od < n.prozor_do <= KRAJ_DANA
        assert n.masa_kg > 0 and n.volumen_m3 > 0

    # Svaki id je jedinstven, inače bi se narudžbe mogle zamijeniti.
    assert len({n.id for n in scenarij.narudzbe}) == 150
    assert len({v.id for v in scenarij.vozila}) == 8


@pytest.mark.parametrize("narudzbe, vozila", [(29, 5), (151, 5), (100, 2), (100, 9)])
def test_odbija_vrijednosti_izvan_granica(narudzbe, vozila):
    with pytest.raises(ValueError):
        generiraj(seed=1, broj_narudzbi=narudzbe, broj_vozila=vozila)
