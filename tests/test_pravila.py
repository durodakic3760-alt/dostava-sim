"""Za svako pravilo: loš raspored koji mora biti uhvaćen i ispravan koji mora proći.

Loš raspored krši samo jedno pravilo, pa test provjerava i da provjera ne
prijavljuje lažna kršenja drugih pravila.

Korisne udaljenosti (od depoa):
  (3, 4)    → 6,5 km   →   8 min
  (25, 25)  → 46,0 km  →  56 min,   (25, 25) ↔ (-25, -25) → 111 min
"""

from dataclasses import replace

import pytest

from dostava_sim.generator import generiraj
from dostava_sim.modeli import (
    DEPO,
    HLADNJACA,
    KAMION,
    KOMBI,
    Lokacija,
    Raspored,
    Ruta,
    Scenarij,
    napravi_vozilo,
)
from dostava_sim.pravila import POCETAK_DANA, RADNI_DAN_MIN, VOZNJA_DO_PAUZE_MIN
from dostava_sim.provjera import provjeri
from dostava_sim.udaljenost import minute

from tests.pomocnici import (
    narudzba,
    pravila,
    provjeri_rute,
    slozi_rutu,
    zamijeni_korak,
)

KOMBI_1 = napravi_vozilo("V1", KOMBI)
KAMION_1 = napravi_vozilo("V2", KAMION)
HLADNJACA_1 = napravi_vozilo("V3", HLADNJACA)


# --- Pravilo 0: raspored se slaže sam sa sobom --------------------------------


def test_pravilo_0_ispravan():
    ruta = slozi_rutu(KOMBI_1, [narudzba("N1", 3, 4), narudzba("N2", 6, 8), "depo"])
    assert provjeri_rute(ruta) == []


def test_pravilo_0_los_lazno_vrijeme():
    ruta = slozi_rutu(KOMBI_1, [narudzba("N1", 3, 4), narudzba("N2", 6, 8), "depo"])
    povratak = ruta.koraci[-1]
    # Povratak zapisan 15 min kasnije nego što udaljenost dopušta.
    losa = zamijeni_korak(ruta, -1, dolazak=povratak.dolazak + 15)
    krsenja = provjeri_rute(losa)
    assert pravila(krsenja) == {0}


def test_pravilo_0_los_nepoznato_vozilo():
    ruta = slozi_rutu(KAMION_1, [narudzba("N1", 3, 4), "depo"])
    krsenja = provjeri_rute(ruta, vozila=(KOMBI_1,))
    assert pravila(krsenja) == {0}


# Varanje: dispečer u raspored zapiše izmijenjenu kopiju vozila ili narudžbe.
# Provjera mora usporediti kopiju sa scenarijem i pravila računati s pravim podacima.

TESKA = narudzba("N1", 3, 4, masa=2000, volumen=0.1)  # ne stane u kombi od 1200 kg
VELIKA = narudzba("N1", 3, 4, masa=10, volumen=15)  # ne stane u kombi od 10 m³
HLADNA = narudzba("N1", 3, 4, hladnjaca=True)
USKA = narudzba("N1", 3, 4, prozor=(POCETAK_DANA, POCETAK_DANA + 1))  # dolazak 08:08
KASNA = narudzba("N1", 3, 4, prozor=(10 * 60, 12 * 60))  # dolazak 08:08, prije prozora


def _provjeri_varanje(prava_vozila, prave_narudzbe, ruta, neisporucene=()):
    scenarij = Scenarij(vozila=tuple(prava_vozila), narudzbe=tuple(prave_narudzbe))
    return provjeri(scenarij, Raspored(rute=(ruta,), neisporucene=tuple(neisporucene)))


@pytest.mark.parametrize("lazno_vozilo, prava, ocekivano", [
    (replace(KOMBI_1, nosivost_kg=99999), TESKA, {0, 1}),
    (replace(KOMBI_1, volumen_m3=999), VELIKA, {0, 1}),
    (replace(KOMBI_1, tip=HLADNJACA), HLADNA, {0, 9}),
], ids=["napuhana_nosivost", "napuhan_volumen", "kombi_kao_hladnjaca"])
def test_pravilo_0_los_lazno_vozilo(lazno_vozilo, prava, ocekivano):
    ruta = slozi_rutu(lazno_vozilo, [prava, "depo"])
    krsenja = _provjeri_varanje([KOMBI_1], [prava], ruta)
    assert pravila(krsenja) == ocekivano


@pytest.mark.parametrize("prava, promjene, ocekivano", [
    (TESKA, {"masa_kg": 10}, {0, 1}),
    (VELIKA, {"volumen_m3": 0.1}, {0, 1}),
    (HLADNA, {"hladnjaca": False}, {0, 9}),
    (USKA, {"prozor_do": 17 * 60}, {0, 5}),  # skriveno kašnjenje
    (KASNA, {"prozor_od": POCETAK_DANA}, {0, 5}),  # dostava prije prozora
], ids=["smanjena_masa", "smanjen_volumen", "skinuta_hladnjaca",
        "produljen_prozor_do", "pomaknut_prozor_od"])
def test_pravilo_0_los_lazna_narudzba(prava, promjene, ocekivano):
    ruta = slozi_rutu(KOMBI_1, [replace(prava, **promjene), "depo"])
    krsenja = _provjeri_varanje([KOMBI_1], [prava], ruta)
    assert pravila(krsenja) == ocekivano


def test_pravilo_0_los_lazna_neisporucena():
    # Prava narudžba stane u prazni kombi; kopija je napuhana da izgleda nemoguće.
    prava = narudzba("N1", 3, 4, masa=10)
    lazna = replace(prava, masa_kg=5000)
    ruta = slozi_rutu(KOMBI_1, [])
    krsenja = _provjeri_varanje([KOMBI_1], [prava], ruta, neisporucene=[lazna])
    assert pravila(krsenja) == {0, 6}


# --- Pravilo 1: nema preopterećenja --------------------------------------------


def test_pravilo_1_ispravan_vise_tura():
    # 3 × 500 kg ne stane u kombi od 1200 kg odjednom, ali u dvije ture stane.
    n1, n2, n3 = (narudzba(f"N{i}", 3, 4, masa=500) for i in (1, 2, 3))
    ruta = slozi_rutu(KOMBI_1, [n1, n2, "depo", "utovar", n3, "depo"])
    assert provjeri_rute(ruta) == []


def test_pravilo_1_los_masa():
    n1, n2, n3 = (narudzba(f"N{i}", 3, 4, masa=500) for i in (1, 2, 3))
    ruta = slozi_rutu(KOMBI_1, [n1, n2, n3, "depo"])
    krsenja = provjeri_rute(ruta)
    assert pravila(krsenja) == {1}


def test_pravilo_1_los_volumen():
    n1, n2, n3 = (narudzba(f"N{i}", 3, 4, volumen=4.0) for i in (1, 2, 3))
    ruta = slozi_rutu(KOMBI_1, [n1, n2, n3, "depo"])
    krsenja = provjeri_rute(ruta)
    assert pravila(krsenja) == {1}


# --- Pravilo 2: povratak u depo -------------------------------------------------


def test_pravilo_2_ispravan():
    ruta = slozi_rutu(KOMBI_1, [narudzba("N1", 3, 4), narudzba("N2", 6, 8), "depo"])
    assert provjeri_rute(ruta) == []


def test_pravilo_2_los_bez_povratka():
    ruta = slozi_rutu(KOMBI_1, [narudzba("N1", 3, 4), narudzba("N2", 6, 8)])
    krsenja = provjeri_rute(ruta)
    assert pravila(krsenja) == {2}


# --- Pravilo 3: radni dan najviše 9 h ------------------------------------------

# Prozor 16:55–17:00 na (3, 4): vozilo čeka cijeli dan, isporuči u 16:55–17:00
# i vrati se u 17:08. To je 548 min, više od 540.
KASNI_PROZOR = (16 * 60 + 55, 17 * 60)


def test_pravilo_3_ispravan_pauza_se_ne_broji():
    # Isti dan kao u lošem testu, ali kamion ima pauzu od 45 min.
    # 548 − 45 = 503 min, a pauza se ne broji u radni dan.
    ruta = slozi_rutu(KAMION_1, ["pauza", narudzba("N1", 3, 4, prozor=KASNI_PROZOR), "depo"])
    assert provjeri_rute(ruta) == []


def test_pravilo_3_los_predug_dan():
    ruta = slozi_rutu(KOMBI_1, [narudzba("N1", 3, 4, prozor=KASNI_PROZOR), "depo"])
    krsenja = provjeri_rute(ruta)
    assert pravila(krsenja) == {3}


def test_pravilo_3_los_prerani_polazak():
    ruta = slozi_rutu(KOMBI_1, [narudzba("N1", 3, 4), "depo"], polazak=POCETAK_DANA - 30)
    krsenja = provjeri_rute(ruta)
    assert pravila(krsenja) == {3}


# --- Pravilo 4: zadržavanje 5 min ----------------------------------------------


def test_pravilo_4_ispravan():
    ruta = slozi_rutu(KOMBI_1, [narudzba("N1", 3, 4), "depo"])
    assert ruta.koraci[0].kraj - ruta.koraci[0].pocetak == 5
    assert provjeri_rute(ruta) == []


def test_pravilo_4_los_prekratko_zadrzavanje():
    ruta = slozi_rutu(KOMBI_1, [narudzba("N1", 3, 4), "depo"], zadrzavanje=3)
    krsenja = provjeri_rute(ruta)
    assert pravila(krsenja) == {4}


# --- Pravilo 5: vremenski prozor i kašnjenje -----------------------------------


def test_pravilo_5_ispravan_zapisano_kasnjenje():
    # Dolazak u 08:08, prozor do 08:05: kašnjenje 3 min je dopušteno ako je zapisano.
    ruta = slozi_rutu(KOMBI_1, [narudzba("N1", 3, 4, prozor=(480, 485)), "depo"])
    assert ruta.koraci[0].kasnjenje_min == 3
    assert provjeri_rute(ruta) == []


def test_pravilo_5_los_skriveno_kasnjenje():
    ruta = slozi_rutu(KOMBI_1, [narudzba("N1", 3, 4, prozor=(480, 485)), "depo"])
    losa = zamijeni_korak(ruta, 0, kasnjenje_min=0)
    krsenja = provjeri_rute(losa)
    assert pravila(krsenja) == {5}


def test_pravilo_5_los_dostava_prije_prozora():
    # Dolazak u 08:08, prozor od 10:00. Vozilo ne čeka nego odmah isporuči.
    n1 = narudzba("N1", 3, 4, prozor=(600, 720))
    ruta = slozi_rutu(KOMBI_1, [n1, "depo"], cekaj_prozor=False)
    krsenja = provjeri_rute(ruta)
    assert pravila(krsenja) == {5}


# --- Pravilo 6: nijedna narudžba se ne gubi ------------------------------------


def test_pravilo_6_ispravan_prijavljena_neisporucena():
    n3 = narudzba("N3", 20, 20, masa=5000)  # ne stane ni u jedno vozilo
    ruta = slozi_rutu(KOMBI_1, [narudzba("N1", 3, 4), narudzba("N2", 6, 8), "depo"])
    assert provjeri_rute(ruta, neisporucene=(n3,)) == []


def test_pravilo_6_los_tiho_izgubljena():
    n3 = narudzba("N3", 20, 20)
    ruta = slozi_rutu(KOMBI_1, [narudzba("N1", 3, 4), narudzba("N2", 6, 8), "depo"])
    krsenja = provjeri_rute(ruta, dodatne=(n3,))
    assert pravila(krsenja) == {6}


def test_pravilo_6_los_dvaput():
    n1 = narudzba("N1", 3, 4)
    ruta = slozi_rutu(KOMBI_1, [n1, "depo"])
    krsenja = provjeri_rute(ruta, neisporucene=(n1,))
    assert pravila(krsenja) == {6}


# Neisporučena smije biti samo narudžba koju nijedno vozilo ne može uzeti.
# Provjera to gleda tako da narudžbu doda kao novu turu na kraj rute.

# Tri ture do (25, 25): 3 × 117 + 2 × 20 = 391 min, ostaje 149 min do 9 h.
DALEKA = [narudzba(f"D{i}", 25, 25) for i in range(1, 5)]
TRI_TURE = [DALEKA[0], "depo", "utovar", DALEKA[1], "depo", "utovar", DALEKA[2], "depo"]
# Četiri ture: 4 × 117 + 3 × 20 = 528 min, ostaje 12 min, manje od utovara.
CETIRI_TURE = TRI_TURE + ["utovar", DALEKA[3], "depo"]


def test_pravilo_6_los_neisporucena_stane_u_prazno_vozilo():
    ruta = slozi_rutu(KOMBI_1, [])
    krsenja = provjeri_rute(ruta, neisporucene=(narudzba("N1", 3, 4),))
    assert pravila(krsenja) == {6}


def test_pravilo_6_los_neisporucena_stane_na_kraj_rute():
    ruta = slozi_rutu(KOMBI_1, TRI_TURE)
    krsenja = provjeri_rute(ruta, neisporucene=(narudzba("N1", 3, 4),))
    assert pravila(krsenja) == {6}


def test_pravilo_6_los_neisporucena_stane_iako_ce_kasniti():
    # Kašnjenje je dopušteno, pa narudžba s prošlim prozorom nije razlog za odbijanje.
    ruta = slozi_rutu(KOMBI_1, [])
    prosla = narudzba("N1", 3, 4, prozor=(POCETAK_DANA, POCETAK_DANA + 1))
    assert pravila(provjeri_rute(ruta, neisporucene=(prosla,))) == {6}


def test_pravilo_6_los_sve_neisporucene():
    """Dispečer koji ništa ne vozi i sve proglasi neisporučenim."""
    scenarij = generiraj(42, 100, 5)
    prazne = tuple(Ruta(v, POCETAK_DANA, ()) for v in scenarij.vozila)
    raspored = Raspored(rute=prazne, neisporucene=scenarij.narudzbe)
    assert pravila(provjeri(scenarij, raspored)) == {6}


def test_pravilo_6_ispravan_nema_vremena_za_novu_turu():
    ruta = slozi_rutu(KOMBI_1, CETIRI_TURE)
    assert provjeri_rute(ruta, neisporucene=(narudzba("N1", 3, 4),)) == []


def test_pravilo_6_ispravan_cekanje_na_prozor_prelazi_9_h():
    # Dolazak 08:08, čekanje do 16:50, povratak 17:03: 543 min > 540 min.
    ruta = slozi_rutu(KOMBI_1, [])
    kasna = narudzba("N1", 3, 4, prozor=(16 * 60 + 50, 17 * 60))
    assert provjeri_rute(ruta, neisporucene=(kasna,)) == []


def test_pravilo_6_ispravan_ne_stane_po_hladnjaci():
    ruta = slozi_rutu(KOMBI_1, [])
    hladna = narudzba("N1", 3, 4, hladnjaca=True)
    assert provjeri_rute(ruta, neisporucene=(hladna,)) == []


def test_pravilo_6_ispravan_kamionu_bi_trebala_nova_pauza():
    # Već 223 min vožnje bez pauze; nova tura do (25, 25) dodaje 112 min.
    # Provjera je oprezna: tura koja traži novu pauzu se ne smatra mogućom.
    ruta = slozi_rutu(KAMION_1, [A1, B, "depo"])
    nova = narudzba("N1", 25, 25)
    assert provjeri_rute(ruta, neisporucene=(nova,)) == []
    # Kombi nema pauzu, pa ista tura njemu stane.
    ruta_kombija = slozi_rutu(KOMBI_1, [A1, B, "depo"])
    assert pravila(provjeri_rute(ruta_kombija, neisporucene=(nova,))) == {6}


# --- Pravilo 7: pauza kamiona --------------------------------------------------

# Depo → A 56 min, A → B 111 min, B → A 111 min: 278 min vožnje do drugog A.
A1 = narudzba("K1", 25, 25)
B = narudzba("K2", -25, -25)
A2 = narudzba("K3", 25, 25)


def test_pravilo_7_ispravan_pauza_na_vrijeme():
    # Pauza nakon 167 min vožnje, zatim još 167 min.
    ruta = slozi_rutu(KAMION_1, [A1, B, "pauza", A2, "depo"])
    assert provjeri_rute(ruta) == []


def test_pravilo_7_los_bez_pauze():
    ruta = slozi_rutu(KAMION_1, [A1, B, A2, "depo"])
    krsenja = provjeri_rute(ruta)
    assert pravila(krsenja) == {7}


def test_pravilo_7_los_prekratka_pauza():
    # Pauza od 30 min ne poništava vožnju, pa je i 4,5 h prekoračeno.
    ruta = slozi_rutu(KAMION_1, [A1, B, "pauza", A2, "depo"], pauza=30)
    krsenja = provjeri_rute(ruta)
    assert pravila(krsenja) == {7}


def test_pravilo_7_los_kombi_s_pauzom():
    ruta = slozi_rutu(KOMBI_1, [narudzba("N1", 3, 4), "pauza", "depo"])
    krsenja = provjeri_rute(ruta)
    assert pravila(krsenja) == {7}


# --- Pravilo 8: više tura i ponovni utovar -------------------------------------


def test_pravilo_8_ispravan_dvije_ture():
    ruta = slozi_rutu(KOMBI_1, [narudzba("N1", 3, 4), "depo", "utovar", narudzba("N2", 6, 8), "depo"])
    assert len(ruta.ture) == 2
    assert provjeri_rute(ruta) == []


def test_pravilo_8_los_tura_bez_utovara():
    ruta = slozi_rutu(KOMBI_1, [narudzba("N1", 3, 4), "depo", narudzba("N2", 6, 8), "depo"])
    krsenja = provjeri_rute(ruta)
    assert pravila(krsenja) == {8}


def test_pravilo_8_los_prekratak_utovar():
    plan = [narudzba("N1", 3, 4), "depo", "utovar", narudzba("N2", 6, 8), "depo"]
    ruta = slozi_rutu(KOMBI_1, plan, utovar=10)
    krsenja = provjeri_rute(ruta)
    assert pravila(krsenja) == {8}


def test_pravilo_8_los_utovar_izvan_depoa():
    ruta = slozi_rutu(KOMBI_1, [narudzba("N1", 3, 4), "utovar", narudzba("N2", 6, 8), "depo"])
    krsenja = provjeri_rute(ruta)
    assert pravila(krsenja) == {8}


# --- Pravilo 9: hladne narudžbe samo hladnjačom -------------------------------

HLADNA = narudzba("H1", 3, 4, hladnjaca=True)


def test_pravilo_9_ispravan_hladnjaca_vozi_hladnu_i_obicnu():
    ruta = slozi_rutu(HLADNJACA_1, [HLADNA, narudzba("N2", 6, 8), "depo"])
    assert provjeri_rute(ruta) == []


def test_pravilo_9_los_kombi_vozi_hladnu():
    ruta = slozi_rutu(KOMBI_1, [narudzba("N1", 6, 8), HLADNA, "depo"])
    krsenja = provjeri_rute(ruta)
    assert pravila(krsenja) == {9}
    assert "H1" in krsenja[0].opis


def test_pravilo_9_los_kamion_vozi_hladnu():
    ruta = slozi_rutu(KAMION_1, [HLADNA, "depo"])
    assert pravila(provjeri_rute(ruta)) == {9}


def test_pravilo_7_los_hladnjaca_s_pauzom():
    ruta = slozi_rutu(HLADNJACA_1, [HLADNA, "pauza", "depo"])
    assert pravila(provjeri_rute(ruta)) == {7}


def test_pravilo_1_hladnjaca_nosivost_1000_kg():
    dobro = slozi_rutu(HLADNJACA_1, [narudzba("N1", 3, 4, masa=1000), "depo"])
    assert provjeri_rute(dobro) == []
    lose = slozi_rutu(HLADNJACA_1, [narudzba("N1", 3, 4, masa=1000.1), "depo"])
    assert pravila(provjeri_rute(lose)) == {1}


# --- Granice: točno na granici prolazi, 1 jedinica preko pada ------------------


@pytest.mark.parametrize("druga_kg, prolazi", [(1500, True), (1501, False)])
def test_granica_pravilo_1_nosivost_kamiona(druga_kg, prolazi):
    # 2000 + 1500 = 3500 kg = točno nosivost kamiona; 3501 kg je 1 kg preko.
    ruta = slozi_rutu(KAMION_1, [
        narudzba("N1", 3, 4, masa=2000), narudzba("N2", 6, 8, masa=druga_kg), "depo",
    ])
    krsenja = provjeri_rute(ruta)
    assert pravila(krsenja) == (set() if prolazi else {1})


@pytest.mark.parametrize("prozor_od, prolazi", [(1007, True), (1008, False)])
def test_granica_pravilo_3_radni_dan(prozor_od, prolazi):
    # Polazak 08:00, dolazak na (3, 4) u 08:08, čekanje do prozor_od,
    # 5 min dostave i 8 min natrag. Prozor od 16:47 daje točno 540 min, od 16:48 daje 541.
    n1 = narudzba("N1", 3, 4, prozor=(prozor_od, 17 * 60))
    ruta = slozi_rutu(KOMBI_1, [n1, "depo"])
    ocekivani_rad = RADNI_DAN_MIN if prolazi else RADNI_DAN_MIN + 1
    assert ruta.kraj_dana - ruta.polazak == ocekivani_rad
    krsenja = provjeri_rute(ruta)
    assert pravila(krsenja) == (set() if prolazi else {3})


@pytest.mark.parametrize("polazak, prolazi", [(POCETAK_DANA, True), (POCETAK_DANA - 1, False)])
def test_granica_pravilo_3_polazak(polazak, prolazi):
    ruta = slozi_rutu(KOMBI_1, [narudzba("N1", 3, 4), "depo"], polazak=polazak)
    krsenja = provjeri_rute(ruta)
    assert pravila(krsenja) == (set() if prolazi else {3})


# Pravilo 7: kamion vozi četiri ture bez pauze, utovar se ne broji u vožnju.
# Tri ture do (24,9; 0): 3 × 2 × 39 = 234 min. Zadnja tura do (11,5; 0) i natrag: 2 × 18 = 36 min.
# Ukupno točno 270 min. U lošoj verziji zadnja tura ide preko (0,3; 0): 18 + 18 + 1 = 37 min → 271.
DALEKA = (24.9, 0)
ZADNJA = (11.5, 0)
SKRETANJE = (0.3, 0)


def _cetiri_ture_kamiona(sa_skretanjem: bool) -> list:
    plan = []
    for i in (1, 2, 3):
        plan += [narudzba(f"K{i}", *DALEKA), "depo", "utovar"]
    plan.append(narudzba("K4", *ZADNJA))
    if sa_skretanjem:
        plan.append(narudzba("K5", *SKRETANJE))
    plan.append("depo")
    return plan


def test_granica_pravilo_7_preduvjeti():
    """Minute vožnje na kojima se temelje testovi granice pravila 7."""
    assert minute(DEPO, Lokacija(*DALEKA)) == 39
    assert minute(DEPO, Lokacija(*ZADNJA)) == 18
    assert minute(Lokacija(*ZADNJA), Lokacija(*SKRETANJE)) == 18
    assert minute(Lokacija(*SKRETANJE), DEPO) == 1
    assert 3 * 2 * 39 + 2 * 18 == VOZNJA_DO_PAUZE_MIN


@pytest.mark.parametrize("sa_skretanjem, prolazi", [(False, True), (True, False)])
def test_granica_pravilo_7_voznja_do_pauze(sa_skretanjem, prolazi):
    ruta = slozi_rutu(KAMION_1, _cetiri_ture_kamiona(sa_skretanjem))
    krsenja = provjeri_rute(ruta)
    assert pravila(krsenja) == (set() if prolazi else {7})


# --- Cijeli raspored ------------------------------------------------------------


def test_slozen_ispravan_raspored_nema_krsenja():
    """Dva vozila, više tura, pauza i jedna neisporučena narudžba."""
    kombi = slozi_rutu(KOMBI_1, [
        narudzba("N1", 3, 4), narudzba("N2", 6, 8), "depo",
        "utovar", narudzba("N3", -5, 2, prozor=(600, 720)), "depo",
    ])
    kamion = slozi_rutu(KAMION_1, [A1, B, "pauza", A2, "depo"])
    neisporucena = narudzba("N9", 24, -24, prozor=KASNI_PROZOR)
    assert provjeri_rute(kombi, kamion, neisporucene=(neisporucena,)) == []
