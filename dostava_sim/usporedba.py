"""Usporedba naivnog, pametnog i ravnomjernog dispečera na više seedova.

Svaki stupac metrika prikazuje N/P/R (naivni/pametni/ravnomjerni). Kriterijski
stupci primjenjuju kriterij iz ZADATAK.md (zadovoljava_kriterij) na par
dispečera: „kriterij“ je P prema N, „kriterij R/N“ je R prema N, a
„kriterij R/P“ je R prema P. Ispod tablice je zbroj DA po kriterijskom stupcu.

Pokretanje: py -m dostava_sim.usporedba
"""

from dataclasses import dataclass

from dostava_sim.dispecer import naivni, pametni, ravnomjerni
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


def usporedi_sve(seed: int, broj_narudzbi: int = BROJ_NARUDZBI, broj_vozila: int = BROJ_VOZILA):
    """Vrati (metrike naivnog, pametnog, ravnomjernog) za jedan seed."""
    scenarij = generiraj(seed, broj_narudzbi, broj_vozila)
    return (
        izmjeri(naivni.rasporedi(scenarij)),
        izmjeri(pametni.rasporedi(scenarij)),
        izmjeri(ravnomjerni.rasporedi(scenarij)),
    )


def kriteriji(n: Metrike, p: Metrike, r: Metrike) -> tuple[bool, bool, bool]:
    """Kriterijski stupci tablice: (P prema N, R prema N, R prema P)."""
    return zadovoljava_kriterij(n, p), zadovoljava_kriterij(n, r), zadovoljava_kriterij(p, r)


def _npr(vrijednosti, oblik: str = "") -> str:
    return "/".join(format(v, oblik) for v in vrijednosti)


def tablica(seedovi=SEEDOVI) -> str:
    zaglavlje = (
        f"{'seed':>4} | {'km N/P/R':>20} | {'km/narudžba N/P/R':>17} | {'kašnjenja N/P/R':>15} "
        f"| {'neisporučene N/P/R':>18} | {'rad. vrijeme % N/P/R':>20} "
        f"| {'popunjenost % N/P/R':>19} | kriterij | kriterij R/N | kriterij R/P"
    )
    redovi = [
        f"Usporedba: {BROJ_NARUDZBI} narudžbi, {BROJ_VOZILA} vozila "
        "(N = naivni, P = pametni, R = ravnomjerni)",
        "",
        zaglavlje,
        "-" * len(zaglavlje),
    ]
    zbroj_da = [0, 0, 0]
    for seed in seedovi:
        m = usporedi_sve(seed)
        oznake = []
        for i, da in enumerate(kriteriji(*m)):
            zbroj_da[i] += da
            oznake.append("DA" if da else "NE")
        redovi.append(
            f"{seed:>4} | {_npr((x.km for x in m), '.1f'):>20} "
            f"| {_npr((x.km_po_narudzbi for x in m), '.1f'):>17} "
            f"| {_npr(x.kasnjenja for x in m):>15} "
            f"| {_npr(x.neisporucene for x in m):>18} "
            f"| {_npr((x.radno_vrijeme_pct for x in m), '.1f'):>20} "
            f"| {_npr((x.popunjenost_masa_pct for x in m), '.1f'):>19} "
            f"| {oznake[0]:>8} | {oznake[1]:>12} | {oznake[2]:>12}"
        )
    broj = len(seedovi)
    redovi.append("-" * len(zaglavlje))
    redovi.append(
        f"Zbroj DA: kriterij {zbroj_da[0]}/{broj}, "
        f"kriterij R/N {zbroj_da[1]}/{broj}, kriterij R/P {zbroj_da[2]}/{broj}"
    )
    return "\n".join(redovi)


if __name__ == "__main__":
    print(tablica())
