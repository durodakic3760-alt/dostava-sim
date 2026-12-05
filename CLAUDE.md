# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Projekt
Simulator jednog radnog dana izmišljene dostavne firme. Uspoređuje naivnu i pametnu
strategiju raspodjele narudžbi po vozilima. Zahtjevi su u `ZADATAK.md`, a arhitektura i
razine vježbe u `PLAN.md`. Ta dva dokumenta su izvor istine: kad se kod i dokument
razilaze, pitaj korisnika prije promjene.

## Pravila projekta
- Python 3, samo standardna biblioteka. Jedina vanjska ovisnost je `pytest`.
- Na ovom računalu Python se pokreće s "py", ne "python".
- Vrijeme se svugdje vodi kao cijeli broj minuta od ponoći (08:00 = 480).
  Pretvorba u „HH:MM“ samo pri ispisu (izvještaj, CLI).
- Komentari i docstringovi na hrvatskom. Imena u kodu bez dijakritika
  (`Narudzba`, `kasnjenje_min`), kako je u PLAN.md.
- Sva slučajnost ide kroz jedan `random.Random(seed)` objekt koji se prosljeđuje.
  Nikad globalni `random` modul: isti seed mora dati isti rezultat.

## Naredbe
- Svi testovi: `py -m pytest`
- Jedna datoteka: `py -m pytest tests/test_generator.py`
- Jedan test: `py -m pytest tests/test_generator.py::ime_testa`
- Usporedba dispečera na seedovima 1–10: `py -m dostava_sim.usporedba`
- Široka provjera svih dispečera (oko 2 min): `py -m tests.siroka_provjera`
- Pokretanje: `py -m dostava_sim --seed 42 --narudzbe 100 --vozila 5 --dispecer pametni --hladnjace 0`
- Ponovno snimanje reference (samo kad se izlaz namjerno mijenja): `py tests/referenca/napravi.py`

## Isporuka (razina 8)
- Javni repozitorij: github.com/durodakic3760-alt/dostava-sim, grana `main`.
- `.github/workflows/dashboard.yml`: testovi na Linuxu pri svakom pushu i u 06:00 po Zagrebu.
  Ako prođu, na `main` se radi dashboard (seed = današnji datum po Zagrebu, pametni, 100
  narudžbi, 5 vozila, 1 hladnjača) i objavljuje na GitHub Pages. Objavljuje se samo HTML.
- Cron radi u UTC-u: zakazana su dva runa (04 i 05 UTC), a posao `termin` pusti samo onaj
  koji tog dana pada u 06:00 po Zagrebu.
- Commiti idu s GitHub noreply adresom (lokalni `git config user.email`), ne s osobnom.

## Arhitektura
Tok podataka: `generator` → `dispecer` (naivni ili pametni) → `simulacija` → `provjera` → `izvjestaj`.
- `udaljenost.py` je jedino mjesto za izračun km i minuta
  (zračna linija × 1,3, 50 km/h). Ostali moduli ga ne smiju preračunavati sami.
- `pravila.py` drži sve brojeve iz pravila. `KRAJ_DANA` se izvodi iz početka dana i 9 h.
  Te brojeve ne piši nigdje drugdje.
- Ruta je niz koraka (Dostava, Povratak, Utovar, Pauza). Ture, km i kraj dana se izvode, ne zapisuju.
- `simulacija.py` je jedino mjesto koje računa vremena rute te umeće utovar i pauzu.
  Dispečeri samo biraju koje narudžbe idu u koju turu i kojim redom.
  Testni `tests/pomocnici.slozi_rutu` je namjerno neovisan od simulacije.
- `provjera.py` provjerava sva pravila iz ZADATAK.md na gotovom rasporedu, neovisno o
  dispečeru, i vraća popis `Krsenje(pravilo, vozilo, opis)`. Zapisanim vremenima ne vjeruje,
  nego ih ponovno računa. Pravilo 0 znači da se raspored ne slaže sam sa sobom.
- Dispečer narudžbu koju ne može rasporediti vraća kao neisporučenu, nikad je ne ispušta.

## Odluke iz razine 1 koje nisu očite
- Pauza 45 min nakon 4,5 h vožnje vrijedi samo za mali kamion i ne ulazi u radni dan od 9 h.
- Ponovni utovar u depou (20 min) ulazi u radni dan od 9 h.
- 4,5 h do pauze je čista vožnja: vrijeme na adresama i ponovni utovar se ne broje.
- Vozilo koje stigne prije prozora čeka do početka prozora. Dostava prije prozora krši pravilo 5.
- Pauza traje točno 45 min. Kombi i hladnjača nemaju pauzu.
- Prvi utovar prije prve ture se ne broji. Broji se samo ponovni utovar.
- Kašnjenje je dopušteno pri raspoređivanju i broji se. Neisporučena je samo narudžba
  koju nijedno vozilo ne može uzeti po pravilima 1–9.
- Sva vozila kreću iz depoa u 08:00.
- Provjera javlja pravilo 6 i kad neisporučena narudžba stane kao nova tura na kraj rute
  nekog vozila. Provjera uspoređuje vozila i narudžbe iz rasporeda s onima iz scenarija.

## Način rada (vježba po razinama)
- Prije kodiranja pokaži plan i čekaj odobrenje.
- Prije izmjene dokumenata pokaži što mijenjaš.
- Commit tek kad testovi prođu.
