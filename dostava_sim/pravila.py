"""Brojevi iz pravila u ZADATAK.md.

Ovo je jedino mjesto gdje su zapisani. Svi ostali moduli ih uvoze odavde.
Vrijeme je u minutama od ponoći.
"""

POCETAK_DANA = 8 * 60  # 08:00, najraniji polazak iz depoa
RADNI_DAN_MIN = 9 * 60  # pravilo 3
KRAJ_DANA = POCETAK_DANA + RADNI_DAN_MIN  # 17:00, izvedeno iz pravila 3

ZADRZAVANJE_MIN = 5  # pravilo 4, na svakoj adresi
UTOVAR_MIN = 20  # pravilo 8, ponovni utovar u depou
PAUZA_MIN = 45  # pravilo 7, samo kamion
VOZNJA_DO_PAUZE_MIN = 4 * 60 + 30  # pravilo 7, 4,5 h čiste vožnje
