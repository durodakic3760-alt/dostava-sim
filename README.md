# dostava-sim

Simulator jednog radnog dana izmišljene dostavne firme. Uspoređuje naivnu i pametnu
strategiju raspodjele narudžbi po vozilima i na gotovom rasporedu provjerava sva pravila.

**Današnji dashboard:** https://durodakic3760-alt.github.io/dostava-sim/
(pametni dispečer, 100 narudžbi, 5 vozila od kojih 1 hladnjača, seed je današnji datum, npr. 20261205).

Zahtjevi su u [ZADATAK.md](ZADATAK.md), a arhitektura u [PLAN.md](PLAN.md).

## Pokretanje

Python 3.12, samo standardna biblioteka. Za testove treba `pytest`.

```
python -m pytest
python -m dostava_sim --seed 42 --narudzbe 100 --vozila 5 --hladnjace 1 --dispecer pametni --dashboard
python -m dostava_sim.usporedba
```

Rezultati (CSV i `dashboard.html`) idu u mapu `izlaz/`.

## Automatska objava

Workflow [.github/workflows/dashboard.yml](.github/workflows/dashboard.yml) pokreće testove na
Linuxu pri svakom pushu i svaki dan u 06:00 po zagrebačkom vremenu. Ako testovi prođu i
provjera ne nađe kršenje pravila, dashboard za taj dan objavljuje se na GitHub Pages.
