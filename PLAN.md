# Plan izvedbe

## Tehnologija
- Python 3, bez teških biblioteka. Samo `pytest` za testove.
- Razlog: lako se pokreće, lako se čita, brzo se testira.

## Struktura datoteka
```
dostava_sim/
  modeli.py        # Lokacija, Vozilo, Narudzba, Scenarij, Ruta i koraci rute, Raspored
  pravila.py       # brojevi iz pravila; kraj dana se izvodi iz 9 h
  generator.py     # lažni podaci, uvijek s istim seedom
  udaljenost.py    # km i minute između dviju točaka
  dispecer/
    naivni.py      # narudžbe redom, u prvo vozilo gdje stane
    pametni.py     # najbliža sljedeća po vremenu (vožnja + čekanje), prednost onima koje
                   # neće kasniti, uz kapacitet; zatim 2-opt poboljšanje rute
    ravnomjerni.py # sva vozila istodobno po vremenu (slabost 1); zatim 2-opt i
                   # umetanje preostalih narudžbi
  simulacija.py    # prolazi rutu kroz vrijeme, računa dolaske i kašnjenja
  usporedba.py     # tablica naivni / pametni / ravnomjerni na više seedova
  provjera.py      # provjerava sva pravila na gotovom rezultatu
  izvjestaj.py     # terminal + CSV
  dashboard.py     # jedna samostalna HTML datoteka iz rasporeda (izlaz/dashboard.html)
  cli.py           # pokretanje: py -m dostava_sim --seed 42 --narudzbe 100 --vozila 5 --dispecer pametni
                   #             [--hladnjace 0] [--dashboard]
tests/
  test_pravila.py, test_generator.py, test_dispecer.py, test_simulacija.py
```

## Podatkovni model (sažetak)
- **Lokacija**: x, y (km od depoa)
- **Vozilo**: id, tip (kombi, kamion, hladnjaca), nosivost_kg, volumen_m3
- **Narudzba**: id, lokacija, masa_kg, volumen_m3, prozor_od, prozor_do (minute od 00:00),
  hladnjaca (traži li hladnjaču, pravilo 9)
- **Ruta**: vozilo, polazak, koraci (poredani po vremenu). ukupno_km, kraj_dana i ture se izračunavaju.
- **Korak** je jedno od:
  - **Dostava**: narudzba, dolazak, pocetak, kraj, kasnjenje_min
  - **Povratak**: dolazak u depo (kraj ture)
  - **Utovar**: pocetak, kraj (20 min, u depou, između tura)
  - **Pauza**: pocetak, kraj (45 min, samo kamion)
- **Raspored**: rute, neisporucene narudžbe

Vrijeme se svugdje vodi u minutama od ponoći (08:00 = 480). Tako nema problema s formatima.

## Koraci (= razine vježbe)
> Napomena: razina 1 je planiranje (ZADATAK.md i PLAN.md), zato tablica počinje od razine 2.

| Razina | Što nastaje | Dokaz da je gotovo |
|---|---|---|
| 2 Temelji | modeli, generator, udaljenost, git | generator s istim seedom daje iste podatke |
| 3 Testovi | provjera.py + testovi za svih 8 pravila | testovi namjerno padaju na lošem rasporedu |
| 4 Algoritam | naivni i pametni dispečer, simulacija | tablica usporedbe km / kašnjenja na 10 seedova |
| 5 Greška | skrivena greška, lov iz simptoma | test koji je hvata + popravak |
| 6 Refaktor | novi tip vozila: hladnjača (samo neke narudžbe) | svi stari testovi prolaze |
| 7 Paralelno | dashboard, treći (ravnomjerni) dispečer, code review | tri rezultata spojena bez sukoba, referenca nepromijenjena |
| 8 Isporuka | objavljeni dashboard, dnevni zakazani izvještaj | link radi, izvještaj stiže |
