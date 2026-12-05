"""Usporedba naivnog i pametnog dispečera na više seedova.

Pokretanje: python -m dostava_sim.usporedba
"""

from dataclasses import dataclass

from dostava_sim.dispecer import naivni, pametni
from dostava_sim.generator import generiraj
from dostava_sim.izvjestaj import dnevni
from dostava_sim.modeli import Raspored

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
    radno_vrijeme_pct: float  # iskorištenost: prosjek radnog vremena od 9 h
    popunjenost_masa_pct: float  # iskorištenost: prosječna popunjenost tura po masi

    @property
    def km_po_narudzbi(self) -> float:
        """km po isporučenoj narudžbi. Bez ijedne dostave je beskonačno."""
        return self.km / self.isporucene if self.isporucene else float("inf")


def izmjeri(raspored: Raspored) -> Metrike:
    d = dnevni(raspored)
    return Metrike(
        km=d.ukupno_km,
        isporucene=d.isporucene,
        kasnjenja=d.kasnjenja,
        prosjek_kasnjenja_min=d.prosjek_kasnjenja_min,
        neisporucene=len(d.neisporucene),
        radno_vrijeme_pct=d.radno_vrijeme_pct,
        popunjenost_masa_pct=d.popunjenost_masa_pct or 0.0,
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
        f"Usporedba: {BROJ_NARUDZBI} narudžbi, {BROJ_VOZILA} vozila (N = naivni, P = pametni)",
        "",
        f"{'seed':>4} | {'km N/P':>15} | {'km/narudžba N/P':>15} | {'kašnjenja N/P':>13} "
        f"| {'neisporučene N/P':>16} | {'rad. vrijeme % N/P':>18} "
        f"| {'popunjenost % N/P':>17} | kriterij",
        "-" * 135,
    ]
    for seed in seedovi:
        n, p = usporedi(seed)
        kriterij = "DA" if zadovoljava_kriterij(n, p) else "NE"
        km = f"{n.km:.1f}/{p.km:.1f}"
        km_po = f"{n.km_po_narudzbi:.1f}/{p.km_po_narudzbi:.1f}"
        rad = f"{n.radno_vrijeme_pct:.1f}/{p.radno_vrijeme_pct:.1f}"
        pop = f"{n.popunjenost_masa_pct:.1f}/{p.popunjenost_masa_pct:.1f}"
        redovi.append(
            f"{seed:>4} | {km:>15} | {km_po:>15} | {f'{n.kasnjenja}/{p.kasnjenja}':>13} "
            f"| {f'{n.neisporucene}/{p.neisporucene}':>16} | {rad:>18} | {pop:>17} | {kriterij}"
        )
    return "\n".join(redovi)


if __name__ == "__main__":
    print(tablica())
