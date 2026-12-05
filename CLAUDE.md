# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Projekt
Simulator jednog radnog dana izmišljene dostavne firme. Uspoređuje naivnu i pametnu
strategiju raspodjele narudžbi po vozilima. Zahtjevi su u `ZADATAK.md`, a arhitektura i
razine vježbe u `PLAN.md`. Ta dva dokumenta su izvor istine: kad se kod i dokument
razilaze, pitaj korisnika prije promjene.

## Pravila projekta
- Python 3, samo standardna biblioteka. Jedina vanjska ovisnost je `pytest`.
- Vrijeme se svugdje vodi kao cijeli broj minuta od ponoći (08:00 = 480).
  Pretvorba u „HH:MM“ samo pri ispisu (izvještaj, CLI).
- Komentari i docstringovi na hrvatskom. Imena u kodu bez dijakritika
  (`Narudzba`, `kasnjenje_min`), kako je u PLAN.md.
- Sva slučajnost ide kroz jedan `random.Random(seed)` objekt koji se prosljeđuje.
  Nikad globalni `random` modul: isti seed mora dati isti rezultat.

## Naredbe
- Svi testovi: `python -m pytest`
- Jedna datoteka: `python -m pytest tests/test_generator.py`
- Jedan test: `python -m pytest tests/test_generator.py::ime_testa`
- Pokretanje (od razine 4): `python -m dostava_sim --seed 42 --narudzbe 100`

## Arhitektura
Tok podataka: `generator` → `dispecer` (naivni ili pametni) → `simulacija` → `provjera` → `izvjestaj`.
- `udaljenost.py` je jedino mjesto za izračun km i minuta
  (zračna linija × 1,3, 50 km/h). Ostali moduli ga ne smiju preračunavati sami.
- `provjera.py` provjerava sva pravila iz ZADATAK.md na gotovom rezultatu, neovisno o
  dispečeru. Svako pravilo ima svoj test.
- Dispečer narudžbu koju ne može rasporediti vraća kao neisporučenu, nikad je ne ispušta.

## Odluke iz razine 1 koje nisu očite
- Pauza 45 min nakon 4,5 h vožnje vrijedi samo za mali kamion i ne ulazi u radni dan od 9 h.
- Ponovni utovar u depou (20 min) ulazi u radni dan od 9 h.
- 4,5 h do pauze je čista vožnja: vrijeme na adresama i ponovni utovar se ne broje.

## Način rada (vježba po razinama)
- Prije kodiranja pokaži plan i čekaj odobrenje.
- Prije izmjene dokumenata pokaži što mijenjaš.
- Commit tek kad testovi prođu.
