"""Široka provjera: svi dispečeri na mreži veličina scenarija prolaze provjeru pravila.

Puna verzija (2.160 rasporeda, oko 2 min) je zasebna naredba:
    py -m tests.siroka_provjera
Izlazni kod je 1 ako ijedan raspored ima kršenje.

tests/test_siroka_provjera.py uzima manji dio iste mreže za svaki pytest.
"""

from dostava_sim.dispecer import naivni, pametni, ravnomjerni
from dostava_sim.generator import generiraj
from dostava_sim.provjera import Krsenje, provjeri

DISPECERI = {"naivni": naivni, "pametni": pametni, "ravnomjerni": ravnomjerni}
SEEDOVI = range(1, 31)
BROJEVI_NARUDZBI = (30, 100, 150)
BROJEVI_VOZILA = (3, 5, 8)


def kombinacije(seedovi=SEEDOVI) -> list[tuple[int, int, int, int]]:
    """(seed, narudžbe, vozila, hladnjače) za svaku točku mreže.

    Hladnjača ima 0, 1 i najviše dopušteno (vozila − 2), bez ponavljanja.
    """
    return [
        (seed, broj_narudzbi, broj_vozila, hladnjace)
        for seed in seedovi
        for broj_narudzbi in BROJEVI_NARUDZBI
        for broj_vozila in BROJEVI_VOZILA
        for hladnjace in sorted({0, 1, broj_vozila - 2})
    ]


def krsenja(seed: int, broj_narudzbi: int, broj_vozila: int, hladnjace: int) -> dict[str, list[Krsenje]]:
    """Kršenja svakog dispečera za jednu točku mreže; prazan popis znači ispravno."""
    scenarij = generiraj(seed, broj_narudzbi, broj_vozila, hladnjace)
    return {ime: provjeri(scenarij, d.rasporedi(scenarij)) for ime, d in DISPECERI.items()}


def main() -> int:
    tocke = kombinacije()
    lose = {ime: 0 for ime in DISPECERI}
    primjeri = []
    for tocka in tocke:
        for ime, k in krsenja(*tocka).items():
            if k:
                lose[ime] += 1
                primjeri.append(f"  {ime}, seed {tocka[0]}, {tocka[1]} narudžbi, "
                                f"{tocka[2]} vozila, {tocka[3]} hladnjača: "
                                f"pravilo {k[0].pravilo}, {k[0].opis}")
    print(f"Široka provjera: {len(tocke)} scenarija × {len(DISPECERI)} dispečera "
          f"= {len(tocke) * len(DISPECERI)} rasporeda")
    for ime, broj in lose.items():
        print(f"  {ime}: {broj} rasporeda s kršenjem od {len(tocke)}")
    if primjeri:
        print("Prvi primjeri:")
        print("\n".join(primjeri[:10]))
    return 1 if primjeri else 0


if __name__ == "__main__":
    import sys

    for tok in (sys.stdout, sys.stderr):
        if hasattr(tok, "reconfigure"):
            tok.reconfigure(encoding="utf-8")
    raise SystemExit(main())
