"""Generator lažnih podataka za jedan radni dan.

Sva slučajnost ide kroz jedan random.Random(seed) objekt.
Zato isti seed uvijek daje iste podatke.
"""

import random
from dataclasses import replace

from dostava_sim.modeli import (
    HLADNJACA,
    KAMION,
    KOMBI,
    Lokacija,
    Narudzba,
    Scenarij,
    Vozilo,
    napravi_vozilo,
)
from dostava_sim.pravila import KRAJ_DANA, POCETAK_DANA

# Granice iz ZADATAK.md.
MIN_NARUDZBI, MAX_NARUDZBI = 30, 150
MIN_VOZILA, MAX_VOZILA = 3, 8

# Pretpostavke koje je korisnik odobrio na razini 2.
POLA_PODRUCJA_KM = 25.0  # kvadrat 50 × 50 km oko depoa
# Prozori traju do kraja dana. Kasni prozori su namjerno takvi da se neke
# narudžbe ne mogu isporučiti, kao i u stvarnosti.
PROZORI = (
    (POCETAK_DANA, 12 * 60),  # 08–12
    (10 * 60, 14 * 60),  # 10–14
    (12 * 60, 16 * 60),  # 12–16
    (13 * 60, KRAJ_DANA),  # 13–17
)
MASA_KG = (5.0, 200.0)
# Razina 6: udio narudžbi koje traže hladnjaču, kad u voznom parku ima hladnjača.
UDIO_HLADNIH = 0.2
VOLUMEN_M3 = (0.02, 1.0)


def generiraj(
    seed: int, broj_narudzbi: int, broj_vozila: int, broj_hladnjaca: int = 0
) -> Scenarij:
    """Napravi scenarij za zadani seed.

    Hladnjače su dio broja vozila. Ostala vozila nastaju kao prije razine 6,
    a hladnjače i oznake hladnih narudžbi izvlače se tek nakon svega ostalog.
    Zato bez hladnjača generator troši točno iste slučajne brojeve kao prije
    i daje iste podatke.
    """
    if not MIN_NARUDZBI <= broj_narudzbi <= MAX_NARUDZBI:
        raise ValueError(
            f"Broj narudžbi mora biti {MIN_NARUDZBI}–{MAX_NARUDZBI}, a zadano je {broj_narudzbi}."
        )
    if not MIN_VOZILA <= broj_vozila <= MAX_VOZILA:
        raise ValueError(
            f"Broj vozila mora biti {MIN_VOZILA}–{MAX_VOZILA}, a zadano je {broj_vozila}."
        )
    najvise_hladnjaca = broj_vozila - 2  # uvijek barem jedan kombi i jedan kamion
    if not 0 <= broj_hladnjaca <= najvise_hladnjaca:
        raise ValueError(
            f"Broj hladnjača mora biti 0–{najvise_hladnjaca} za {broj_vozila} vozila, "
            f"a zadano je {broj_hladnjaca}."
        )

    rng = random.Random(seed)
    obicna = broj_vozila - broj_hladnjaca
    vozila = _generiraj_vozila(rng, obicna)
    narudzbe = tuple(_generiraj_narudzbu(rng, i) for i in range(1, broj_narudzbi + 1))
    if broj_hladnjaca:
        vozila += tuple(
            napravi_vozilo(f"V{i}", HLADNJACA) for i in range(obicna + 1, broj_vozila + 1)
        )
        narudzbe = tuple(
            replace(n, hladnjaca=True) if rng.random() < UDIO_HLADNIH else n for n in narudzbe
        )
    return Scenarij(vozila=vozila, narudzbe=narudzbe)


def _generiraj_vozila(rng: random.Random, broj: int) -> tuple[Vozilo, ...]:
    """Slučajna mješavina, ali uvijek barem jedan kombi i barem jedan kamion."""
    tipovi = [KOMBI, KAMION] + [rng.choice((KOMBI, KAMION)) for _ in range(broj - 2)]
    rng.shuffle(tipovi)
    return tuple(napravi_vozilo(f"V{i}", tip) for i, tip in enumerate(tipovi, start=1))


def _generiraj_narudzbu(rng: random.Random, redni_broj: int) -> Narudzba:
    lokacija = Lokacija(
        x=round(rng.uniform(-POLA_PODRUCJA_KM, POLA_PODRUCJA_KM), 1),
        y=round(rng.uniform(-POLA_PODRUCJA_KM, POLA_PODRUCJA_KM), 1),
    )
    prozor_od, prozor_do = rng.choice(PROZORI)
    return Narudzba(
        id=f"N{redni_broj:03d}",
        lokacija=lokacija,
        masa_kg=round(rng.uniform(*MASA_KG), 1),
        volumen_m3=round(rng.uniform(*VOLUMEN_M3), 2),
        prozor_od=prozor_od,
        prozor_do=prozor_do,
    )
