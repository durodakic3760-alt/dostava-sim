"""Za svako pravilo: loš raspored koji mora biti uhvaćen i ispravan koji mora proći.

Loš raspored krši samo jedno pravilo, pa test provjerava i da provjera ne
prijavljuje lažna kršenja drugih pravila.

Korisne udaljenosti (od depoa):
  (3, 4)    → 6,5 km   →   8 min
  (25, 25)  → 46,0 km  →  56 min,   (25, 25) ↔ (-25, -25) → 111 min
"""

from dostava_sim.modeli import KAMION, KOMBI, napravi_vozilo
from dostava_sim.pravila import POCETAK_DANA

from tests.pomocnici import (
    narudzba,
    pravila,
    provjeri_rute,
    slozi_rutu,
    zamijeni_korak,
)

KOMBI_1 = napravi_vozilo("V1", KOMBI)
KAMION_1 = napravi_vozilo("V2", KAMION)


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
    n3 = narudzba("N3", 20, 20)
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
