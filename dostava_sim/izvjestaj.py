"""Izvještaj o gotovom rasporedu: ispis u terminalu i dvije CSV datoteke.

Izvještaj samo čita raspored i ništa ne računa na svoju ruku: km uzima iz
Ruta.ukupno_km, a radno vrijeme iz simulacija.radno_vrijeme.

Iskorištenost vozila (ZADATAK.md) su dva broja:
- radno vrijeme u % od 9 h, bez pauze kamiona,
- prosječna popunjenost tura po masi, u % od nosivosti.

CSV je za hrvatski Excel: separator točka-zarez, decimalni zarez, UTF-8 s BOM-om.
"""

import csv
from dataclasses import dataclass
from pathlib import Path

from dostava_sim.modeli import (
    Dostava,
    Narudzba,
    Pauza,
    Povratak,
    Raspored,
    Ruta,
    Utovar,
    Vozilo,
    hhmm,
)
from dostava_sim.pravila import RADNI_DAN_MIN
from dostava_sim.simulacija import broj_kasnjenja, radno_vrijeme

CSV_SEPARATOR = ";"
CSV_KODIRANJE = "utf-8-sig"  # BOM da Excel prepozna UTF-8
CSV_DOSTAVE = "dostave.csv"
CSV_VOZILA = "vozila.csv"

STUPCI_DOSTAVE = (
    "vozilo", "tura", "redni_broj", "narudzba", "dolazak", "kasnjenje_min",
    "teret_kg", "teret_m3",
)
STUPCI_VOZILA = (
    "vozilo", "tip", "ture", "dostave", "km", "kasnjenja",
    "radno_vrijeme_pct", "popunjenost_masa_pct",
)


def broj(vrijednost: float, decimale: int) -> str:
    """Broj s decimalnim zarezom, kako se piše u Hrvatskoj."""
    return f"{vrijednost:.{decimale}f}".replace(".", ",")


# --- Izračun -------------------------------------------------------------------


@dataclass(frozen=True)
class Stanica:
    """Jedna dostava s teretom koji je u vozilu kad stigne na adresu."""

    vozilo: str
    tura: int  # redni broj ture, od 1
    redni_broj: int  # redni broj dostave u turi, od 1
    dostava: Dostava
    teret_kg: float  # u vozilu pri dolasku, prije istovara
    teret_m3: float


def stanice(ruta: Ruta) -> list[Stanica]:
    """Dostave rute po redu, s teretom u vozilu pri dolasku na adresu."""
    rezultat = []
    for broj_ture, tura in enumerate(ruta.ture, start=1):
        for redni, dostava in enumerate(tura, start=1):
            preostale = tura[redni - 1 :]  # ova i sve iduće u turi su još u vozilu
            rezultat.append(Stanica(
                vozilo=ruta.vozilo.id,
                tura=broj_ture,
                redni_broj=redni,
                dostava=dostava,
                teret_kg=sum(d.narudzba.masa_kg for d in preostale),
                teret_m3=sum(d.narudzba.volumen_m3 for d in preostale),
            ))
    return rezultat


def popunjenosti(ruta: Ruta) -> list[float]:
    """Popunjenost svake ture po masi, u % od nosivosti vozila."""
    return [
        sum(d.narudzba.masa_kg for d in tura) / ruta.vozilo.nosivost_kg * 100
        for tura in ruta.ture
    ]


@dataclass(frozen=True)
class IzvjestajVozila:
    vozilo: Vozilo
    ture: int
    dostave: int
    km: float
    kasnjenja: int
    radno_vrijeme_min: int  # bez pauze kamiona (pravilo 3)
    radno_vrijeme_pct: float  # od 9 h
    popunjenost_masa_pct: float | None  # prosjek po turama; None ako vozilo nema tura


def po_vozilu(ruta: Ruta) -> IzvjestajVozila:
    rad = radno_vrijeme(ruta)
    po_turama = popunjenosti(ruta)
    return IzvjestajVozila(
        vozilo=ruta.vozilo,
        ture=len(ruta.ture),
        dostave=sum(len(t) for t in ruta.ture),
        km=ruta.ukupno_km,
        kasnjenja=broj_kasnjenja(ruta),
        radno_vrijeme_min=rad,
        radno_vrijeme_pct=rad / RADNI_DAN_MIN * 100,
        popunjenost_masa_pct=sum(po_turama) / len(po_turama) if po_turama else None,
    )


@dataclass(frozen=True)
class DnevniIzvjestaj:
    vozila: tuple[IzvjestajVozila, ...]
    ukupno_km: float
    isporucene: int
    kasnjenja: int
    prosjek_kasnjenja_min: float  # prosjek među zakašnjelim dostavama, 0 ako ih nema
    radno_vrijeme_pct: float  # prosjek po vozilima
    popunjenost_masa_pct: float | None  # prosjek po svim turama voznog parka
    neisporucene: tuple[Narudzba, ...]


def dnevni(raspored: Raspored) -> DnevniIzvjestaj:
    vozila = tuple(po_vozilu(r) for r in raspored.rute)
    dostave = [k for r in raspored.rute for k in r.koraci if isinstance(k, Dostava)]
    kasne = [d.kasnjenje_min for d in dostave if d.kasnjenje_min > 0]
    sve_ture = [p for r in raspored.rute for p in popunjenosti(r)]
    return DnevniIzvjestaj(
        vozila=vozila,
        ukupno_km=sum(v.km for v in vozila),
        isporucene=len(dostave),
        kasnjenja=len(kasne),
        prosjek_kasnjenja_min=sum(kasne) / len(kasne) if kasne else 0.0,
        radno_vrijeme_pct=(
            sum(v.radno_vrijeme_pct for v in vozila) / len(vozila) if vozila else 0.0
        ),
        popunjenost_masa_pct=sum(sve_ture) / len(sve_ture) if sve_ture else None,
        neisporucene=raspored.neisporucene,
    )


# --- Terminal ------------------------------------------------------------------


def _postotak(vrijednost: float | None) -> str:
    return "—" if vrijednost is None else f"{broj(vrijednost, 1)} %"


def _oznaka(n: Narudzba) -> str:
    """Id narudžbe, s oznakom ako traži hladnjaču."""
    return f"{n.id} (hladno)" if n.hladnjaca else n.id


def _tekst_rute(ruta: Ruta) -> list[str]:
    v = ruta.vozilo
    redovi = [
        f"Ruta {v.id} ({v.tip}, {broj(v.nosivost_kg, 0)} kg, {broj(v.volumen_m3, 0)} m³)",
        f"  {'dolazak':<7}  {'stanica':<26}  {'prozor':<11}  {'početak':<7}  "
        f"{'kašnj.':>6}  {'teret kg':>8}  {'teret m³':>8}",
        f"  {hhmm(ruta.polazak):<7}  polazak iz depoa",
    ]
    po_redu = iter(stanice(ruta))  # stanice su istim redom kao dostave u koracima
    broj_ture = 1
    for korak in ruta.koraci:
        if isinstance(korak, Dostava):
            n = korak.narudzba
            s = next(po_redu)
            prozor = f"{hhmm(n.prozor_od)}–{hhmm(n.prozor_do)}"
            redovi.append(
                f"  {hhmm(korak.dolazak):<7}  {_oznaka(n):<26}  {prozor:<11}  "
                f"{hhmm(korak.pocetak):<7}  {korak.kasnjenje_min:>6}  "
                f"{broj(s.teret_kg, 1):>8}  {broj(s.teret_m3, 2):>8}"
            )
        elif isinstance(korak, Povratak):
            redovi.append(f"  {hhmm(korak.dolazak):<7}  depo, kraj ture {broj_ture}")
            broj_ture += 1
        elif isinstance(korak, Utovar):
            redovi.append(
                f"  {hhmm(korak.pocetak):<7}  utovar {korak.kraj - korak.pocetak} min "
                f"(do {hhmm(korak.kraj)})"
            )
        elif isinstance(korak, Pauza):
            redovi.append(
                f"  {hhmm(korak.pocetak):<7}  pauza {korak.kraj - korak.pocetak} min "
                f"(do {hhmm(korak.kraj)})"
            )
    if not ruta.koraci:
        redovi.append("  vozilo ostaje u depou")
    return redovi


def _tekst_po_vozilu(izvjestaj: DnevniIzvjestaj) -> list[str]:
    # Stupac tip je širok 6 znakova, osim ako je neki tip dulji (hladnjaca).
    t = max([6] + [len(v.vozilo.tip) for v in izvjestaj.vozila])
    redovi = [
        "Po vozilu",
        f"  {'vozilo':<6}  {'tip':<{t}}  {'ture':>4}  {'dostave':>7}  {'km':>7}  "
        f"{'kašnjenja':>9}  {'radno vrijeme':>13}  {'popunjenost (masa)':>18}",
    ]
    for v in izvjestaj.vozila:
        redovi.append(
            f"  {v.vozilo.id:<6}  {v.vozilo.tip:<{t}}  {v.ture:>4}  {v.dostave:>7}  "
            f"{broj(v.km, 1):>7}  {v.kasnjenja:>9}  {_postotak(v.radno_vrijeme_pct):>13}  "
            f"{_postotak(v.popunjenost_masa_pct):>18}"
        )
    return redovi


def _tekst_dnevni(izvjestaj: DnevniIzvjestaj) -> list[str]:
    ukupno = izvjestaj.isporucene + len(izvjestaj.neisporucene)
    kasnjenja = f"{izvjestaj.kasnjenja}"
    if izvjestaj.kasnjenja:
        kasnjenja += f", prosjek {broj(izvjestaj.prosjek_kasnjenja_min, 1)} min"
    redovi = [
        "Dnevni izvještaj",
        f"  Ukupno km:             {broj(izvjestaj.ukupno_km, 1)}",
        f"  Isporučeno:            {izvjestaj.isporucene} od {ukupno}",
        f"  Kašnjenja:             {kasnjenja}",
        f"  Iskorištenost vozila:  radno vrijeme {_postotak(izvjestaj.radno_vrijeme_pct)} "
        f"od 9 h, popunjenost tura po masi {_postotak(izvjestaj.popunjenost_masa_pct)}",
        f"  Neisporučene:          {len(izvjestaj.neisporucene) or 'nema'}",
    ]
    for n in izvjestaj.neisporucene:
        redovi.append(
            f"    {_oznaka(n)}  prozor {hhmm(n.prozor_od)}–{hhmm(n.prozor_do)}  "
            f"{broj(n.masa_kg, 1)} kg  {broj(n.volumen_m3, 2)} m³"
        )
    return redovi


def tekst(raspored: Raspored, naslov: str, krsenja: list | None = None) -> str:
    """Cijeli izvještaj za terminal: rute, tablica po vozilu, dnevni sažetak, provjera."""
    izvjestaj = dnevni(raspored)
    redovi = [naslov, ""]
    for ruta in raspored.rute:
        redovi.extend(_tekst_rute(ruta))
        redovi.append("")
    redovi.extend(_tekst_po_vozilu(izvjestaj))
    redovi.append("")
    redovi.extend(_tekst_dnevni(izvjestaj))
    if krsenja is not None:
        redovi.append("")
        if krsenja:
            redovi.append(f"Provjera pravila: {len(krsenja)} kršenja")
            for k in krsenja:
                redovi.append(f"  pravilo {k.pravilo}, {k.vozilo or '-'}: {k.opis}")
        else:
            redovi.append("Provjera pravila: nema kršenja")
    return "\n".join(redovi)


# --- CSV -----------------------------------------------------------------------


def _pisi_csv(putanja: Path, stupci: tuple[str, ...], redovi: list[list]) -> None:
    with putanja.open("w", encoding=CSV_KODIRANJE, newline="") as datoteka:
        pisac = csv.writer(datoteka, delimiter=CSV_SEPARATOR)
        pisac.writerow(stupci)
        pisac.writerows(redovi)


def zapisi_csv(raspored: Raspored, mapa: Path) -> tuple[Path, Path]:
    """Zapiši dostave.csv (redak po dostavi) i vozila.csv (redak po vozilu)."""
    mapa = Path(mapa)
    mapa.mkdir(parents=True, exist_ok=True)

    dostave = [
        [
            s.vozilo, s.tura, s.redni_broj, s.dostava.narudzba.id,
            hhmm(s.dostava.dolazak), s.dostava.kasnjenje_min,
            broj(s.teret_kg, 1), broj(s.teret_m3, 2),
        ]
        for ruta in raspored.rute
        for s in stanice(ruta)
    ]
    vozila = [
        [
            v.vozilo.id, v.vozilo.tip, v.ture, v.dostave, broj(v.km, 1), v.kasnjenja,
            broj(v.radno_vrijeme_pct, 1),
            "" if v.popunjenost_masa_pct is None else broj(v.popunjenost_masa_pct, 1),
        ]
        for v in dnevni(raspored).vozila
    ]

    putanja_dostave = mapa / CSV_DOSTAVE
    putanja_vozila = mapa / CSV_VOZILA
    _pisi_csv(putanja_dostave, STUPCI_DOSTAVE, dostave)
    _pisi_csv(putanja_vozila, STUPCI_VOZILA, vozila)
    return putanja_dostave, putanja_vozila
