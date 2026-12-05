"""Testovi izvještaja: teret, iskorištenost vozila, tekst i CSV."""

import csv

import pytest

from dostava_sim.izvjestaj import (
    CSV_KODIRANJE,
    STUPCI_DOSTAVE,
    STUPCI_VOZILA,
    dnevni,
    po_vozilu,
    stanice,
    tekst,
    zapisi_csv,
)
from dostava_sim.modeli import KAMION, KOMBI, Raspored, napravi_vozilo
from dostava_sim.pravila import PAUZA_MIN, POCETAK_DANA, RADNI_DAN_MIN

from tests.pomocnici import narudzba, slozi_rutu

KOMBI_1 = napravi_vozilo("V1", KOMBI)  # nosivost 1200 kg
KAMION_1 = napravi_vozilo("V2", KAMION)
KOMBI_PRAZAN = napravi_vozilo("V3", KOMBI)

N1 = narudzba("N1", 3, 4, masa=300, volumen=0.5)
N2 = narudzba("N2", 6, 8, masa=600, volumen=1.25)
N3 = narudzba("N3", 3, 4, masa=120, volumen=0.1)
# Prozor završava minutu nakon početka dana, a vožnja traje 78 min: kasni 77 min.
N_KASNI = narudzba("N4", 30, 40, prozor=(POCETAK_DANA, POCETAK_DANA + 1))
N_NEISPORUCENA = narudzba("N5", 1, 1, masa=55.5)


def _dvije_ture():
    """Kombi: tura N1, N2 (900 kg), utovar, tura N3 (120 kg)."""
    return slozi_rutu(KOMBI_1, [N1, N2, "depo", "utovar", N3, "depo"])


def _raspored():
    kamion = slozi_rutu(KAMION_1, [N_KASNI, "pauza", "depo"])
    prazan = slozi_rutu(KOMBI_PRAZAN, [])
    return Raspored(rute=(_dvije_ture(), kamion, prazan), neisporucene=(N_NEISPORUCENA,))


def test_teret_pri_dolasku_pada_i_puni_se_na_novoj_turi():
    s = stanice(_dvije_ture())
    assert [(x.dostava.narudzba.id, x.tura, x.redni_broj) for x in s] == [
        ("N1", 1, 1), ("N2", 1, 2), ("N3", 2, 1),
    ]
    assert [x.teret_kg for x in s] == [900, 600, 120]
    assert [x.teret_m3 for x in s] == pytest.approx([1.75, 1.25, 0.1])


def test_popunjenost_je_prosjek_tura_po_masi():
    v = po_vozilu(_dvije_ture())
    # (900 / 1200 + 120 / 1200) / 2 = (75 % + 10 %) / 2
    assert v.popunjenost_masa_pct == pytest.approx(42.5)
    assert v.ture == 2
    assert v.dostave == 3


def test_radno_vrijeme_u_postotku_od_9_sati():
    ruta = _dvije_ture()
    v = po_vozilu(ruta)
    assert v.radno_vrijeme_min == ruta.kraj_dana - ruta.polazak
    assert v.radno_vrijeme_pct == pytest.approx(v.radno_vrijeme_min / RADNI_DAN_MIN * 100)


def test_pauza_kamiona_ne_ulazi_u_radno_vrijeme():
    ruta = slozi_rutu(KAMION_1, [N1, "pauza", N2, "depo"])
    v = po_vozilu(ruta)
    assert v.radno_vrijeme_min == ruta.kraj_dana - ruta.polazak - PAUZA_MIN


def test_vozilo_bez_tura():
    v = po_vozilu(slozi_rutu(KOMBI_PRAZAN, []))
    assert v.radno_vrijeme_pct == 0
    assert v.popunjenost_masa_pct is None
    assert v.km == 0


def test_dnevni_izvjestaj():
    d = dnevni(_raspored())
    assert d.isporucene == 4
    assert d.kasnjenja == 1
    assert d.prosjek_kasnjenja_min == 77
    assert d.neisporucene == (N_NEISPORUCENA,)
    assert d.ukupno_km == pytest.approx(sum(r.ukupno_km for r in _raspored().rute))
    # Radno vrijeme: prosjek po vozilima. Popunjenost: prosjek po svim turama.
    assert d.radno_vrijeme_pct == pytest.approx(sum(v.radno_vrijeme_pct for v in d.vozila) / 3)
    kamion_pct = 10 / 3500 * 100  # N_KASNI ima zadanu masu 10 kg
    assert d.popunjenost_masa_pct == pytest.approx((75 + 10 + kamion_pct) / 3)


def test_tekst_sadrzi_rute_izvjestaj_i_neisporucene():
    ispis = tekst(_raspored(), "Naslov", krsenja=[])
    assert ispis.startswith("Naslov")
    for ocekivano in (
        "Ruta V1", "Ruta V2", "Ruta V3", "utovar 20 min", "pauza 45 min",
        "depo, kraj ture 2", "vozilo ostaje u depou",
        "Isporučeno:            4 od 5", "Kašnjenja:             1, prosjek 77,0 min",
        "Neisporučene:          1", "N5  prozor 08:00–17:00  55,5 kg",
        "popunjenost tura po masi", "Provjera pravila: nema kršenja",
    ):
        assert ocekivano in ispis


def _procitaj(putanja):
    with putanja.open(encoding=CSV_KODIRANJE, newline="") as datoteka:
        return list(csv.reader(datoteka, delimiter=";"))


def test_csv_redak_po_dostavi_i_po_vozilu(tmp_path):
    dostave, vozila = zapisi_csv(_raspored(), tmp_path / "izlaz")

    redovi = _procitaj(dostave)
    assert tuple(redovi[0]) == STUPCI_DOSTAVE
    assert redovi[1:4] == [
        ["V1", "1", "1", "N1", "08:08", "0", "900,0", "1,75"],
        ["V1", "1", "2", "N2", redovi[2][4], "0", "600,0", "1,25"],
        ["V1", "2", "1", "N3", redovi[3][4], "0", "120,0", "0,10"],
    ]
    assert redovi[4][3] == "N4" and redovi[4][5] == "77"
    assert len(redovi) == 1 + 4  # zaglavlje + 4 dostave

    redovi = _procitaj(vozila)
    assert tuple(redovi[0]) == STUPCI_VOZILA
    assert [r[0] for r in redovi[1:]] == ["V1", "V2", "V3"]
    assert redovi[1][7] == "42,5"
    assert redovi[3][7] == ""  # vozilo bez tura nema popunjenost


def test_csv_tocka_zarez_decimalni_zarez_i_bom(tmp_path):
    """CSV mora biti za hrvatski Excel: ; između stupaca, decimalni zarez, UTF-8 s BOM-om."""
    for putanja in zapisi_csv(_raspored(), tmp_path):
        sirovo = putanja.read_bytes()
        assert sirovo.startswith(b"\xef\xbb\xbf")
        retci = sirovo.decode("utf-8-sig").splitlines()
        broj_stupaca = retci[0].count(";") + 1
        assert broj_stupaca > 1
        for redak in retci:
            assert redak.count(";") + 1 == broj_stupaca
            assert "." not in redak  # nijedna decimalna točka
        assert any("," in redak for redak in retci[1:])  # decimalni zarez postoji
