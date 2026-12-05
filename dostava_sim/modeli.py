"""Podatkovni model simulatora.

Sve klase su nepromjenjive (frozen). Zato se podaci ne mogu slučajno promijeniti
i dva skupa podataka mogu se usporediti operatorom ==.

Vrijeme je svugdje cijeli broj minuta od ponoći (08:00 = 480).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Lokacija:
    """Točka na karti, u km od depoa."""

    x: float
    y: float


def hhmm(minuta: int) -> str:
    """Minute od ponoći u obliku „HH:MM“. Samo za ispis."""
    return f"{minuta // 60:02d}:{minuta % 60:02d}"


# Depo je ishodište koordinatnog sustava.
DEPO = Lokacija(0.0, 0.0)

# Tipovi vozila i njihov kapacitet: (nosivost u kg, volumen u m³).
KOMBI = "kombi"
KAMION = "kamion"
HLADNJACA = "hladnjaca"  # razina 6, pravilo 9
KAPACITET = {
    KOMBI: (1200.0, 10.0),
    KAMION: (3500.0, 20.0),
    HLADNJACA: (1000.0, 8.0),
}


@dataclass(frozen=True)
class Vozilo:
    id: str
    tip: str
    nosivost_kg: float
    volumen_m3: float


def napravi_vozilo(id: str, tip: str) -> Vozilo:
    """Napravi vozilo zadanog tipa s kapacitetom iz tablice KAPACITET."""
    nosivost_kg, volumen_m3 = KAPACITET[tip]
    return Vozilo(id=id, tip=tip, nosivost_kg=nosivost_kg, volumen_m3=volumen_m3)


@dataclass(frozen=True)
class Narudzba:
    id: str
    lokacija: Lokacija
    masa_kg: float
    volumen_m3: float
    prozor_od: int  # minute od ponoći
    prozor_do: int  # minute od ponoći
    hladnjaca: bool = False  # smije je voziti samo hladnjača (pravilo 9)


@dataclass(frozen=True)
class Scenarij:
    """Ulazni podaci za jedan dan: vozni park i narudžbe."""

    vozila: tuple[Vozilo, ...]
    narudzbe: tuple[Narudzba, ...]


# --- Koraci rute -----------------------------------------------------------
# Ruta je niz koraka poredanih po vremenu. Vožnja između koraka nije poseban
# korak: izračunava se iz lokacija (udaljenost.py).


@dataclass(frozen=True)
class Dostava:
    """Zaustavljanje na adresi narudžbe."""

    narudzba: Narudzba
    dolazak: int  # kad vozilo stigne na adresu
    pocetak: int  # kad dostava počne (kasnije od dolaska ako se čeka prozor)
    kraj: int  # kad vozilo krene dalje
    kasnjenje_min: int  # 0 ako je dolazak unutar prozora


@dataclass(frozen=True)
class Povratak:
    """Vozilo stiže u depo. Ovim korakom završava tura."""

    dolazak: int

    @property
    def kraj(self) -> int:
        return self.dolazak


@dataclass(frozen=True)
class Utovar:
    """Ponovni utovar u depou, između dviju tura."""

    pocetak: int
    kraj: int


@dataclass(frozen=True)
class Pauza:
    """Pauza vozača kamiona, na mjestu gdje se vozilo zateklo."""

    pocetak: int
    kraj: int


Korak = Dostava | Povratak | Utovar | Pauza


@dataclass(frozen=True)
class Ruta:
    """Plan jednog vozila za cijeli dan. Vozilo kreće iz depoa u vrijeme polazak."""

    vozilo: Vozilo
    polazak: int
    koraci: tuple[Korak, ...]

    @property
    def kraj_dana(self) -> int:
        """Kraj zadnjeg koraka. Za vozilo bez koraka to je vrijeme polaska."""
        if not self.koraci:
            return self.polazak
        return self.koraci[-1].kraj

    @property
    def ture(self) -> tuple[tuple[Dostava, ...], ...]:
        """Dostave podijeljene po turama. Tura završava povratkom u depo."""
        ture: list[tuple[Dostava, ...]] = []
        trenutna: list[Dostava] = []
        for korak in self.koraci:
            if isinstance(korak, Dostava):
                trenutna.append(korak)
            elif isinstance(korak, Povratak) and trenutna:
                ture.append(tuple(trenutna))
                trenutna = []
        if trenutna:  # tura bez povratka; pravilo 2 to prijavljuje
            ture.append(tuple(trenutna))
        return tuple(ture)

    @property
    def ukupno_km(self) -> float:
        """Ukupno prijeđeni km, izračunato iz lokacija koraka."""
        # Uvoz unutar funkcije jer udaljenost.py uvozi Lokacija iz ovog modula.
        from dostava_sim.udaljenost import km

        ukupno = 0.0
        trenutna = DEPO
        for korak in self.koraci:
            if isinstance(korak, Dostava):
                cilj = korak.narudzba.lokacija
            elif isinstance(korak, Povratak):
                cilj = DEPO
            else:  # utovar i pauza su na mjestu i ne pomiču vozilo
                continue
            ukupno += km(trenutna, cilj)
            trenutna = cilj
        return ukupno


@dataclass(frozen=True)
class Raspored:
    """Rezultat dispečera: rute svih vozila i narudžbe koje nisu raspoređene."""

    rute: tuple[Ruta, ...]
    neisporucene: tuple[Narudzba, ...]
