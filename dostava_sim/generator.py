"""Generator lažnih podataka za jedan radni dan.

Sva slučajnost ide kroz jedan random.Random(seed) objekt.
Zato isti seed uvijek daje iste podatke.
"""

import random
from dataclasses import dataclass

from dostava_sim.modeli import KAMION, KOMBI, Lokacija, Narudzba, Vozilo, napravi_vozilo

# Granice iz ZADATAK.md.
MIN_NARUDZBI, MAX_NARUDZBI = 30, 150
MIN_VOZILA, MAX_VOZILA = 3, 8

# Pretpostavke koje je korisnik odobrio na razini 2.
POLA_PODRUCJA_KM = 25.0  # kvadrat 50 × 50 km oko depoa
POCETAK_DANA = 8 * 60  # 08:00
KRAJ_DANA = 17 * 60  # 17:00
PROZORI = (
    (8 * 60, 12 * 60),  # 08–12
    (10 * 60, 14 * 60),  # 10–14
    (12 * 60, 16 * 60),  # 12–16
    (13 * 60, 17 * 60),  # 13–17
)
MASA_KG = (5.0, 200.0)
VOLUMEN_M3 = (0.02, 1.0)


@dataclass(frozen=True)
class Scenarij:
    """Ulazni podaci za jedan dan: vozni park i narudžbe."""

    vozila: tuple[Vozilo, ...]
    narudzbe: tuple[Narudzba, ...]


def generiraj(seed: int, broj_narudzbi: int, broj_vozila: int) -> Scenarij:
    """Napravi scenarij za zadani seed."""
    if not MIN_NARUDZBI <= broj_narudzbi <= MAX_NARUDZBI:
        raise ValueError(
            f"Broj narudžbi mora biti {MIN_NARUDZBI}–{MAX_NARUDZBI}, a zadano je {broj_narudzbi}."
        )
    if not MIN_VOZILA <= broj_vozila <= MAX_VOZILA:
        raise ValueError(
            f"Broj vozila mora biti {MIN_VOZILA}–{MAX_VOZILA}, a zadano je {broj_vozila}."
        )

    rng = random.Random(seed)
    vozila = _generiraj_vozila(rng, broj_vozila)
    narudzbe = tuple(_generiraj_narudzbu(rng, i) for i in range(1, broj_narudzbi + 1))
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
