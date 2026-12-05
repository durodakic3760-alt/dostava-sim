"""Testovi dashboarda: dijelovi, samostalnost, determinizam, escape i CLI."""

import re

from dostava_sim.cli import main
from dostava_sim.dashboard import (
    HTML_DATOTEKA,
    PORUKA_NEMA_KASNJENJA,
    PORUKA_NEMA_NEISPORUCENIH,
    napravi_html,
    zapisi_html,
)
from dostava_sim.izvjestaj import broj, dnevni
from dostava_sim.modeli import KAMION, KOMBI, Raspored, napravi_vozilo
from dostava_sim.pravila import POCETAK_DANA

from tests.pomocnici import narudzba, slozi_rutu

KOMBI_1 = napravi_vozilo("V1", KOMBI)
KAMION_1 = napravi_vozilo("V2", KAMION)
KOMBI_PRAZAN = napravi_vozilo("V3", KOMBI)

N1 = narudzba("N1", 3, 4, masa=300, volumen=0.5)
N2 = narudzba("N2", 6, 8, masa=600, volumen=1.25)
# Prozor završava minutu nakon početka dana, a vožnja traje 78 min: kasni 77 min.
N_KASNI = narudzba("N4", 30, 40, prozor=(POCETAK_DANA, POCETAK_DANA + 1))
N_NEISPORUCENA = narudzba("N5", 1, 1, masa=55.5)


def _raspored():
    kombi = slozi_rutu(KOMBI_1, [N1, N2, "depo"])
    kamion = slozi_rutu(KAMION_1, [N_KASNI, "pauza", "depo"])
    prazan = slozi_rutu(KOMBI_PRAZAN, [])
    return Raspored(rute=(kombi, kamion, prazan), neisporucene=(N_NEISPORUCENA,))


def _bez_problema():
    kombi = slozi_rutu(KOMBI_1, [N1, N2, "depo"])
    return Raspored(rute=(kombi,), neisporucene=())


def test_svi_dijelovi_prisutni():
    raspored = _raspored()
    html = napravi_html(raspored, "Naslov dana")
    izv = dnevni(raspored)
    assert html.startswith("<!DOCTYPE html>")
    assert "<h1>Naslov dana</h1>" in html
    for naslov in ("Sažetak", "Km po vozilu", "Iskorištenost po vozilu", "Kašnjenja",
                   "Neisporučene narudžbe"):
        assert f"<h2>{naslov}</h2>" in html
    assert html.count("<svg") == 2  # graf km i graf iskorištenosti
    # Brojke iz izvještaja, u istom zapisu kao u terminalu.
    assert broj(izv.ukupno_km, 1) in html
    for v in izv.vozila:
        assert f"{broj(v.km, 1)} km" in html
        assert f"{broj(v.radno_vrijeme_pct, 1)} %" in html
    # Kašnjenje: vozilo, tura, narudžba, dolazak HH:MM, minute.
    dolazak = raspored.rute[1].koraci[0]
    assert "<td>N4</td>" in html
    assert f"<td class=\"broj\">{dolazak.dolazak // 60:02d}:{dolazak.dolazak % 60:02d}</td>" in html
    assert f'<span class="kasni">{dolazak.kasnjenje_min}</span>' in html
    # Neisporučena narudžba.
    assert "<td>N5</td>" in html
    assert "55,5" in html
    assert PORUKA_NEMA_KASNJENJA not in html
    assert PORUKA_NEMA_NEISPORUCENIH not in html


def test_nema_vanjskih_url_ova():
    html = napravi_html(_raspored(), "Naslov")
    assert "http://" not in html
    assert "https://" not in html
    assert "//" not in re.sub(r"<style>.*?</style>", "", html, flags=re.S)
    assert not re.search(r"\b(src|href)\s*=", html)
    assert "<script" not in html
    assert "@import" not in html and "url(" not in html


def test_deterministicno(tmp_path):
    assert napravi_html(_raspored(), "N") == napravi_html(_raspored(), "N")
    prva = zapisi_html(_raspored(), tmp_path / "a", "N").read_bytes()
    druga = zapisi_html(_raspored(), tmp_path / "b", "N").read_bytes()
    assert prva == druga
    assert b"\r\n" not in prva


def test_prazni_popisi_daju_poruku():
    html = napravi_html(_bez_problema(), "Naslov")
    assert PORUKA_NEMA_KASNJENJA in html
    assert PORUKA_NEMA_NEISPORUCENIH in html


def test_prazan_raspored_ne_puca():
    html = napravi_html(Raspored(rute=(), neisporucene=()), "Prazno")
    assert PORUKA_NEMA_KASNJENJA in html


def test_tekst_je_escapan():
    html = napravi_html(_raspored(), '<script>alert("x")</script> & co')
    assert "<script>" not in html
    assert "&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt; &amp; co" in html


def test_zapisi_html_napravi_mapu_i_utf8(tmp_path):
    mapa = tmp_path / "nova" / "mapa"
    putanja = zapisi_html(_raspored(), mapa, "Šđčćž")
    assert putanja == mapa / HTML_DATOTEKA
    assert "Šđčćž" in putanja.read_text(encoding="utf-8")


def test_cli_s_dashboardom_napravi_datoteku(tmp_path, capsys):
    kod = main(["--seed", "42", "--narudzbe", "30", "--izlaz", str(tmp_path), "--dashboard"])
    ispis = capsys.readouterr().out
    putanja = tmp_path / HTML_DATOTEKA
    assert kod == 0
    assert putanja.exists()
    assert f"Dashboard: {putanja}" in ispis
    html = putanja.read_text(encoding="utf-8")
    assert "<h1>Simulacija dostave: seed 42, 30 narudžbi, 5 vozila, dispečer pametni</h1>" in html


def test_cli_bez_zastavice_ne_napravi_dashboard(tmp_path, capsys):
    kod = main(["--seed", "42", "--narudzbe", "30", "--izlaz", str(tmp_path)])
    assert kod == 0
    assert not (tmp_path / HTML_DATOTEKA).exists()
    assert "Dashboard" not in capsys.readouterr().out
