"""Usporedba naivnog i pametnog dispečera na više seedova.

Pokretanje: python -m dostava_sim.usporedba
"""

from dataclasses import dataclass

from dostava_sim.dispecer import naivni, pametni
from dostava_sim.generator import generiraj
from dostava_sim.modeli import Dostava, Raspored

SEEDOVI = range(1, 11)
BROJ_NARUDZBI = 100
BROJ_VOZILA = 5


@dataclass(frozen=True)
class Metrike:
    km: float
    isporucene: int
    kasnjenja: int
    prosjek_kasnjenja_min: float  # prosjek među zakašnjelim dostavama
    neisporucene: int

    @property
    def km_po_narudzbi(self) -> float:
        """km po isporučenoj narudžbi. Bez ijedne dostave je beskonačno."""
        return self.km / self.isporucene if self.isporucene else float("inf")


def izmjeri(raspored: Raspored) -> Metrike:
    dostave = [k for r in raspored.rute for k in r.koraci if isinstance(k, Dostava)]
    kasne = [d.kasnjenje_min for d in dostave if d.kasnjenje_min > 0]
    return Metrike(
        km=sum(r.ukupno_km for r in raspored.rute),
        isporucene=len(dostave),
        kasnjenja=len(kasne),
        prosjek_kasnjenja_min=sum(kasne) / len(kasne) if kasne else 0.0,
        neisporucene=len(raspored.neisporucene),
    )


def zadovoljava_kriterij(naivna: Metrike, pametna: Metrike) -> bool:
    """Kriterij iz ZADATAK.md: manje km po isporučenoj narudžbi,
    a kašnjenja i neisporučene ne rastu."""
    return (
        pametna.km_po_narudzbi < naivna.km_po_narudzbi
        and pametna.kasnjenja <= naivna.kasnjenja
        and pametna.neisporucene <= naivna.neisporucene
    )


def usporedi(seed: int, broj_narudzbi: int = BROJ_NARUDZBI, broj_vozila: int = BROJ_VOZILA):
    """Vrati (metrike naivnog, metrike pametnog) za jedan seed."""
    scenarij = generiraj(seed, broj_narudzbi, broj_vozila)
    return izmjeri(naivni.rasporedi(scenarij)), izmjeri(pametni.rasporedi(scenarij))


def tablica(seedovi=SEEDOVI) -> str:
    redovi = [
        f"Usporedba: {BROJ_NARUDZBI} narudžbi, {BROJ_VOZILA} vozila",
        "",
        f"{'seed':>4} | {'km N/P':>15} | {'km/narudžba N/P':>15} | {'kašnjenja N/P':>13} "
        f"| {'neisporučene N/P':>16} | kriterij",
        "-" * 93,
    ]
    for seed in seedovi:
        n, p = usporedi(seed)
        kriterij = "DA" if zadovoljava_kriterij(n, p) else "NE"
        km = f"{n.km:.1f}/{p.km:.1f}"
        km_po = f"{n.km_po_narudzbi:.1f}/{p.km_po_narudzbi:.1f}"
        redovi.append(
            f"{seed:>4} | {km:>15} | {km_po:>15} | {f'{n.kasnjenja}/{p.kasnjenja}':>13} "
            f"| {f'{n.neisporucene}/{p.neisporucene}':>16} | {kriterij}"
        )
    return "\n".join(redovi)


if __name__ == "__main__":
    print(tablica())
