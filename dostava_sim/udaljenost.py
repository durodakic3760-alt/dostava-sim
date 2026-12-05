"""Udaljenost i vrijeme vožnje između dviju točaka.

Ovo je jedino mjesto u projektu gdje se računaju km i minute vožnje.
"""

import math

from dostava_sim.modeli import Lokacija

# Cesta je u prosjeku 30 % dulja od zračne linije.
FAKTOR_CESTE = 1.3
BRZINA_KMH = 50.0


def km(a: Lokacija, b: Lokacija) -> float:
    """Cestovna udaljenost u km: zračna linija × 1,3."""
    return math.hypot(b.x - a.x, b.y - a.y) * FAKTOR_CESTE


def minute(a: Lokacija, b: Lokacija) -> int:
    """Vrijeme vožnje u minutama, zaokruženo naviše.

    Zaokruživanje naviše znači da dolazak nikad ne procijenimo prerano.
    """
    tocno = km(a, b) / BRZINA_KMH * 60
    # round() uklanja grešku pomičnog zareza (npr. 7.0000000001 ne smije postati 8).
    return math.ceil(round(tocno, 6))
