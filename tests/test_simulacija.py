"""Testovi simulacije. Uspoređuje se s ručno složenim rutama iz pomocnici.slozi_rutu,
koji vremena računa neovisno o simulaciji."""

from dostava_sim.modeli import HLADNJACA, KAMION, KOMBI, Pauza, napravi_vozilo
from dostava_sim.pravila import RADNI_DAN_MIN
from dostava_sim.simulacija import pocni, radno_vrijeme, simuliraj, stane, zavrsi

from tests.pomocnici import narudzba, provjeri_rute, slozi_rutu

KOMBI_1 = napravi_vozilo("V1", KOMBI)
KAMION_1 = napravi_vozilo("V2", KAMION)


def test_dvije_ture_s_utovarom_i_cekanjem_prozora():
    n1 = narudzba("N1", 3, 4)
    n2 = narudzba("N2", 6, 8, prozor=(600, 720))  # vozilo stiže rano i čeka
    n3 = narudzba("N3", -5, 2)
    ruta = simuliraj(KOMBI_1, [[n1, n2], [n3]])
    assert ruta == slozi_rutu(KOMBI_1, [n1, n2, "depo", "utovar", n3, "depo"])
    assert provjeri_rute(ruta) == []


def test_kamion_sam_dobije_pauzu_prije_prekoracenja():
    # Depo → A 56 min, A → B 111 min, B → A 111 min: bez pauze bilo bi 278 min.
    a1, b, a2 = narudzba("K1", 25, 25), narudzba("K2", -25, -25), narudzba("K3", 25, 25)
    ruta = simuliraj(KAMION_1, [[a1, b, a2]])
    assert ruta == slozi_rutu(KAMION_1, [a1, b, "pauza", a2, "depo"])
    assert provjeri_rute(ruta) == []


def test_kombi_nikad_ne_dobije_pauzu():
    a1, b, a2 = narudzba("K1", 25, 25), narudzba("K2", -25, -25), narudzba("K3", 25, 25)
    ruta = simuliraj(KOMBI_1, [[a1, b, a2]])
    assert not any(isinstance(k, Pauza) for k in ruta.koraci)


def test_stane_odbija_preopterecenje():
    stanje = stane(pocni(KOMBI_1), narudzba("N1", 3, 4, masa=1000))
    assert stanje is not None
    assert stane(stanje, narudzba("N2", 3, 4, masa=201)) is None
    assert stane(stanje, narudzba("N2", 3, 4, masa=200)) is not None


def test_stane_odbija_ako_se_vozilo_ne_stigne_vratiti():
    # Prozor od 16:48 na (3, 4): povratak bi bio u 17:01, 541 min rada.
    assert stane(pocni(KOMBI_1), narudzba("N1", 3, 4, prozor=(1008, 1020))) is None
    stanje = stane(pocni(KOMBI_1), narudzba("N1", 3, 4, prozor=(1007, 1020)))
    assert radno_vrijeme(zavrsi(stanje)) == RADNI_DAN_MIN


def test_zavrsi_zatvara_otvorenu_turu():
    stanje = stane(pocni(KOMBI_1), narudzba("N1", 3, 4))
    ruta = zavrsi(stanje)
    assert provjeri_rute(ruta) == []


def test_stane_hladnu_narudzbu_daje_samo_hladnjaci():
    hladna = narudzba("H1", 3, 4, hladnjaca=True)
    assert stane(pocni(KOMBI_1), hladna) is None
    assert stane(pocni(KAMION_1), hladna) is None
    hladnjaca = napravi_vozilo("V3", HLADNJACA)
    assert stane(pocni(hladnjaca), hladna) is not None
    assert stane(pocni(hladnjaca), narudzba("N1", 3, 4)) is not None


def test_hladnjaca_nikad_ne_dobije_pauzu():
    a1, b, a2 = narudzba("K1", 25, 25), narudzba("K2", -25, -25), narudzba("K3", 25, 25)
    ruta = simuliraj(napravi_vozilo("V3", HLADNJACA), [[a1, b, a2]])
    assert not any(isinstance(k, Pauza) for k in ruta.koraci)
