"""Pomoćnici za ručno slaganje rasporeda u testovima.

slozi_rutu računa vremena iz udaljenosti, da ih ne moramo računati napamet.
Loš raspored nastaje tako da se ispravnom promijeni jedna stvar: parametrom
slozi_rutu ili funkcijom zamijeni_korak.
"""

from dataclasses import replace

from dostava_sim.modeli import (
    DEPO,
    Dostava,
    Lokacija,
    Narudzba,
    Pauza,
    Povratak,
    Raspored,
    Ruta,
    Scenarij,
    Utovar,
    Vozilo,
)
from dostava_sim.pravila import (
    KRAJ_DANA,
    PAUZA_MIN,
    POCETAK_DANA,
    UTOVAR_MIN,
    ZADRZAVANJE_MIN,
)
from dostava_sim.provjera import Krsenje, provjeri
from dostava_sim.udaljenost import minute


def narudzba(
    id: str,
    x: float,
    y: float,
    masa: float = 10.0,
    volumen: float = 0.1,
    prozor: tuple[int, int] = (POCETAK_DANA, KRAJ_DANA),
    hladnjaca: bool = False,
) -> Narudzba:
    return Narudzba(id, Lokacija(x, y), masa, volumen, prozor[0], prozor[1], hladnjaca)


def slozi_rutu(
    vozilo: Vozilo,
    plan: list,
    polazak: int = POCETAK_DANA,
    *,
    zadrzavanje: int = ZADRZAVANJE_MIN,
    utovar: int = UTOVAR_MIN,
    pauza: int = PAUZA_MIN,
    cekaj_prozor: bool = True,
) -> Ruta:
    """Složi rutu iz plana. Stavka plana je Narudzba, "depo", "utovar" ili "pauza"."""
    koraci = []
    lokacija = DEPO
    vrijeme = polazak
    for stavka in plan:
        if isinstance(stavka, Narudzba):
            dolazak = vrijeme + minute(lokacija, stavka.lokacija)
            pocetak = max(dolazak, stavka.prozor_od) if cekaj_prozor else dolazak
            kraj = pocetak + zadrzavanje
            kasnjenje = max(0, dolazak - stavka.prozor_do)
            koraci.append(Dostava(stavka, dolazak, pocetak, kraj, kasnjenje))
            lokacija, vrijeme = stavka.lokacija, kraj
        elif stavka == "depo":
            dolazak = vrijeme + minute(lokacija, DEPO)
            koraci.append(Povratak(dolazak))
            lokacija, vrijeme = DEPO, dolazak
        elif stavka == "utovar":
            koraci.append(Utovar(vrijeme, vrijeme + utovar))
            vrijeme += utovar
        elif stavka == "pauza":
            koraci.append(Pauza(vrijeme, vrijeme + pauza))
            vrijeme += pauza
        else:
            raise ValueError(f"Nepoznata stavka plana: {stavka!r}")
    return Ruta(vozilo, polazak, tuple(koraci))


def zamijeni_korak(ruta: Ruta, indeks: int, **promjene) -> Ruta:
    """Vrati kopiju rute u kojoj je jednom koraku promijenjeno neko polje."""
    koraci = list(ruta.koraci)
    koraci[indeks] = replace(koraci[indeks], **promjene)
    return replace(ruta, koraci=tuple(koraci))


def provjeri_rute(
    *rute: Ruta,
    neisporucene: tuple[Narudzba, ...] = (),
    dodatne: tuple[Narudzba, ...] = (),
    vozila: tuple[Vozilo, ...] | None = None,
) -> list[Krsenje]:
    """Složi scenarij iz ruta i provjeri raspored.

    Scenarij sadrži sve narudžbe iz ruta, neisporučene i dodatne (svaku jednom)
    te vozila iz ruta, osim ako su vozila zadana.
    """
    narudzbe: dict[str, Narudzba] = {}
    for ruta in rute:
        for k in ruta.koraci:
            if isinstance(k, Dostava):
                narudzbe.setdefault(k.narudzba.id, k.narudzba)
    for n in (*neisporucene, *dodatne):
        narudzbe.setdefault(n.id, n)
    if vozila is None:
        vozila = tuple({r.vozilo.id: r.vozilo for r in rute}.values())
    scenarij = Scenarij(vozila=vozila, narudzbe=tuple(narudzbe.values()))
    return provjeri(scenarij, Raspored(rute=rute, neisporucene=neisporucene))


def pravila(krsenja: list[Krsenje]) -> set[int]:
    """Brojevi prekršenih pravila."""
    return {k.pravilo for k in krsenja}
