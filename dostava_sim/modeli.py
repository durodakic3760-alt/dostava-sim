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


# Depo je ishodište koordinatnog sustava.
DEPO = Lokacija(0.0, 0.0)

# Tipovi vozila i njihov kapacitet: (nosivost u kg, volumen u m³).
KOMBI = "kombi"
KAMION = "kamion"
KAPACITET = {
    KOMBI: (1200.0, 10.0),
    KAMION: (3500.0, 20.0),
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


@dataclass(frozen=True)
class Stanica:
    """Jedno zaustavljanje vozila na adresi narudžbe."""

    narudzba: Narudzba
    dolazak: int  # minute od ponoći
    kasnjenje_min: int  # 0 ako je dolazak unutar prozora


@dataclass(frozen=True)
class Ruta:
    """Plan jednog vozila za cijeli dan."""

    vozilo: Vozilo
    stanice: tuple[Stanica, ...]
    ukupno_km: float
    kraj_dana: int  # minute od ponoći, povratak u depo
