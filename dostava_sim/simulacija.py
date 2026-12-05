"""Simulacija vožnje: jedino mjesto koje računa vremena rute.

Dispečer odlučuje koje narudžbe idu u koju turu i kojim redom. Simulacija iz toga
složi korake rute: računa dolaske iz udaljenosti, čeka početak prozora, između tura
dodaje utovar, a kamionu sama umeće pauzu prije vožnje koja bi prešla 4,5 h.

Postoje dva načina rada:
- simuliraj(vozilo, ture) složi cijelu rutu odjednom,
- Stanje + dodaj_narudzbu / vrati_u_depo / stane grade rutu korak po korak,
  pa dispečer brzo provjeri stane li još jedna narudžba.
"""

from dataclasses import dataclass, replace

from dostava_sim.modeli import (
    DEPO,
    HLADNJACA,
    KAMION,
    Dostava,
    Korak,
    Lokacija,
    Narudzba,
    Pauza,
    Povratak,
    Ruta,
    Utovar,
    Vozilo,
)
from dostava_sim.pravila import (
    PAUZA_MIN,
    POCETAK_DANA,
    RADNI_DAN_MIN,
    UTOVAR_MIN,
    VOZNJA_DO_PAUZE_MIN,
    ZADRZAVANJE_MIN,
)
from dostava_sim.udaljenost import minute


@dataclass(frozen=True)
class Stanje:
    """Vozilo usred dana: gdje je, koliko je sati i što je dosad napravilo."""

    vozilo: Vozilo
    polazak: int
    koraci: tuple[Korak, ...]
    lokacija: Lokacija
    vrijeme: int
    voznja_od_pauze: int  # minute čiste vožnje od zadnje pauze (pravilo 7)
    pauze_min: int  # ukupno trajanje pauza, ne ulazi u radni dan (pravilo 3)
    teret_kg: float  # teret trenutne ture
    teret_m3: float
    dostava_u_turi: int
    treba_utovar: bool  # vozilo je u depou nakon ture i mora utovariti prije nove

    @property
    def rad(self) -> int:
        """Radno vrijeme dosad, bez pauza."""
        return self.vrijeme - self.polazak - self.pauze_min


def pocni(vozilo: Vozilo, polazak: int = POCETAK_DANA) -> Stanje:
    """Vozilo u depou, utovareno, na početku dana."""
    return Stanje(
        vozilo=vozilo,
        polazak=polazak,
        koraci=(),
        lokacija=DEPO,
        vrijeme=polazak,
        voznja_od_pauze=0,
        pauze_min=0,
        teret_kg=0.0,
        teret_m3=0.0,
        dostava_u_turi=0,
        treba_utovar=False,
    )


def _vozi(stanje: Stanje, cilj: Lokacija) -> tuple[list[Korak], int, int, int]:
    """Vožnja do cilja. Kamion prije vožnje stane na pauzu ako bi prešao 4,5 h.

    Vraća (umetnuti koraci, vrijeme dolaska, vožnja od pauze, ukupno pauza).
    """
    trajanje = minute(stanje.lokacija, cilj)
    koraci: list[Korak] = []
    vrijeme = stanje.vrijeme
    voznja = stanje.voznja_od_pauze
    pauze = stanje.pauze_min
    if stanje.vozilo.tip == KAMION and voznja + trajanje > VOZNJA_DO_PAUZE_MIN:
        koraci.append(Pauza(vrijeme, vrijeme + PAUZA_MIN))
        vrijeme += PAUZA_MIN
        voznja = 0
        pauze += PAUZA_MIN
    return koraci, vrijeme + trajanje, voznja + trajanje, pauze


def dodaj_narudzbu(stanje: Stanje, narudzba: Narudzba) -> Stanje:
    """Odvezi i isporuči narudžbu. Ne provjerava kapacitet ni radni dan (vidi stane)."""
    novi: list[Korak] = []
    if stanje.treba_utovar:
        novi.append(Utovar(stanje.vrijeme, stanje.vrijeme + UTOVAR_MIN))
        stanje = replace(stanje, vrijeme=stanje.vrijeme + UTOVAR_MIN, treba_utovar=False)

    voznja_koraci, dolazak, voznja, pauze = _vozi(stanje, narudzba.lokacija)
    novi.extend(voznja_koraci)
    pocetak = max(dolazak, narudzba.prozor_od)  # rani dolazak čeka prozor
    kraj = pocetak + ZADRZAVANJE_MIN
    kasnjenje = max(0, dolazak - narudzba.prozor_do)
    novi.append(Dostava(narudzba, dolazak, pocetak, kraj, kasnjenje))

    return replace(
        stanje,
        koraci=stanje.koraci + tuple(novi),
        lokacija=narudzba.lokacija,
        vrijeme=kraj,
        voznja_od_pauze=voznja,
        pauze_min=pauze,
        teret_kg=stanje.teret_kg + narudzba.masa_kg,
        teret_m3=stanje.teret_m3 + narudzba.volumen_m3,
        dostava_u_turi=stanje.dostava_u_turi + 1,
    )


def vrati_u_depo(stanje: Stanje) -> Stanje:
    """Završi turu povratkom u depo. Iduća dostava počinje utovarom."""
    voznja_koraci, dolazak, voznja, pauze = _vozi(stanje, DEPO)
    return replace(
        stanje,
        koraci=stanje.koraci + tuple(voznja_koraci) + (Povratak(dolazak),),
        lokacija=DEPO,
        vrijeme=dolazak,
        voznja_od_pauze=voznja,
        pauze_min=pauze,
        teret_kg=0.0,
        teret_m3=0.0,
        dostava_u_turi=0,
        treba_utovar=True,
    )


def stane(stanje: Stanje, narudzba: Narudzba) -> Stanje | None:
    """Dodaj narudžbu u trenutnu turu ako to dopuštaju pravila, inače vrati None.

    Narudžba stane ako tura ne prelazi kapacitet (pravilo 1) i ako se vozilo
    nakon nje još stigne vratiti u depo unutar radnog dana (pravila 2 i 3).
    Narudžbu koja traži hladnjaču smije uzeti samo hladnjača (pravilo 9).
    Kašnjenje je dopušteno.
    """
    vozilo = stanje.vozilo
    if narudzba.hladnjaca and vozilo.tip != HLADNJACA:
        return None
    if stanje.teret_kg + narudzba.masa_kg > vozilo.nosivost_kg:
        return None
    if stanje.teret_m3 + narudzba.volumen_m3 > vozilo.volumen_m3:
        return None
    novo = dodaj_narudzbu(stanje, narudzba)
    if vrati_u_depo(novo).rad > RADNI_DAN_MIN:
        return None
    return novo


def zavrsi(stanje: Stanje) -> Ruta:
    """Gotova ruta. Ako je tura otvorena, vozilo se vraća u depo."""
    if stanje.dostava_u_turi > 0:
        stanje = vrati_u_depo(stanje)
    return Ruta(stanje.vozilo, stanje.polazak, stanje.koraci)


def simuliraj(
    vozilo: Vozilo, ture: list[list[Narudzba]], polazak: int = POCETAK_DANA
) -> Ruta:
    """Složi rutu iz tura. Svaka tura završava povratkom u depo."""
    stanje = pocni(vozilo, polazak)
    for tura in ture:
        if not tura:
            continue
        for narudzba in tura:
            stanje = dodaj_narudzbu(stanje, narudzba)
        stanje = vrati_u_depo(stanje)
    return Ruta(vozilo, polazak, stanje.koraci)


def radno_vrijeme(ruta: Ruta) -> int:
    """Radno vrijeme rute bez pauza kamiona (pravilo 3)."""
    pauze = 0
    if ruta.vozilo.tip == KAMION:
        pauze = sum(k.kraj - k.pocetak for k in ruta.koraci if isinstance(k, Pauza))
    return ruta.kraj_dana - ruta.polazak - pauze


def broj_kasnjenja(ruta: Ruta) -> int:
    return sum(1 for k in ruta.koraci if isinstance(k, Dostava) and k.kasnjenje_min > 0)
